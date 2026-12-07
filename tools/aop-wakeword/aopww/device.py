"""The machine side: install a model on the AOP (live and at boot), watch detections, test through the speakers.

Installed models live in /var/lib/aurora-aop: wakewords/<slug>.bin, and active.bin + active.json for the one the AOP
runs (aop-vt-arm arms active.bin at boot, else Apple's vt-model.bin). Writing there needs root: sudo -n is tried,
and when it would ask for a password the command to run is returned instead.
"""
import json
import os
import random
import subprocess
import tempfile
import time

import numpy as np

from .common import DEVICE_DIR, TOOL, now

ARM = "/usr/local/bin/aop-vt-arm"


def _sudo(args, input=None):
    return subprocess.run(["sudo", "-n"] + args, input=input, capture_output=True, text=True)


def can_sudo():
    return _sudo(["true"]).returncode == 0


def active():
    try:
        return json.load(open(os.path.join(DEVICE_DIR, "active.json")))
    except (OSError, ValueError):
        return None


def install(project, boot=True):
    """Copy the project's model to the device directory and swap it onto the AOP now (reset, configure, start)."""
    model = project.path("model.bin")
    if not os.path.exists(model):
        raise SystemExit(f"{project.slug} has no model yet: run `aopww train {project.slug}`")
    meta = json.load(open(project.path("model.json")))
    meta = dict(meta, installed=now())
    script = f"""set -e
install -d -m755 {DEVICE_DIR}/wakewords
install -m644 {model} {DEVICE_DIR}/wakewords/{project.slug}.bin
cat > {DEVICE_DIR}/wakewords/{project.slug}.json <<'EOF'
{json.dumps(meta, indent=1)}
EOF
""" + (f"""install -m644 {model} {DEVICE_DIR}/active.bin.new && mv {DEVICE_DIR}/active.bin.new {DEVICE_DIR}/active.bin
cp {DEVICE_DIR}/wakewords/{project.slug}.json {DEVICE_DIR}/active.json
AOP_VT_MODEL={DEVICE_DIR}/active.bin {ARM} --reload
""" if boot else f"""AOP_VT_MODEL={DEVICE_DIR}/wakewords/{project.slug}.bin {ARM} --reload
""")
    if not can_sudo():
        return {"installed": False, "needs_root": True,
                "ask_the_owner_to_run": f"sudo bash -c {json.dumps(script)}"}
    r = _sudo(["bash", "-c", script])
    ok = r.returncode == 0 and "after start: runn" in r.stdout + r.stderr
    _restart_listener()
    return {"installed": ok, "phrase": project.phrase, "threshold": meta.get("threshold"), "boot_default": boot,
            "arm_log": [l for l in (r.stdout + r.stderr).splitlines() if l.strip()]}


def restore_siri():
    """Back to Apple's own "Hey Siri" model (vt-model.bin), now and at boot."""
    script = f"rm -f {DEVICE_DIR}/active.bin {DEVICE_DIR}/active.json; AOP_VT_MODEL={DEVICE_DIR}/vt-model.bin {ARM} --reload"
    if not can_sudo():
        return {"done": False, "ask_the_owner_to_run": f"sudo bash -c {json.dumps(script)}"}
    r = _sudo(["bash", "-c", script])
    _restart_listener()
    return {"done": "after start: runn" in r.stdout + r.stderr, "arm_log": (r.stdout + r.stderr).splitlines()}


def _restart_listener():
    subprocess.run(["systemctl", "--user", "restart", "aop-vt-listen"], stderr=subprocess.DEVNULL)


def aop_state():
    if not can_sudo():
        return None
    r = _sudo([ARM, "--state"])
    return r.stdout.strip().split()[-1] if r.returncode == 0 and r.stdout.strip() else None


def status():
    def unit(args):
        return subprocess.run(["systemctl"] + args, capture_output=True, text=True).stdout.strip()
    return {
        "active_wake_word": active() or {"phrase": "Hey Siri (Apple's model)", "slug": None},
        "aop_state": aop_state(),
        "arm_service": unit(["is-active", "aop-vt-arm"]),
        "listener": unit(["--user", "is-active", "aop-vt-listen"]),
        "recent_detections": detections(since="-1h")[-5:],
    }


def detections(since="-10min", until=None):
    """New-detection reports from the kernel log: [{time, score}]."""
    cmd = ["journalctl", "-k", "-o", "short-unix", "--since", since] + (["--until", until] if until else [])
    out = subprocess.run(cmd, capture_output=True, text=True).stdout
    res = []
    for line in out.splitlines():
        if "aop-voicetrigger report" not in line or "[" not in line:
            continue
        x = bytes(int(v, 16) for v in line.split("[", 1)[1].rstrip("]").split(", "))
        score = float(np.frombuffer(x[40:44], "<f4")[0])
        if int.from_bytes(x[16:24], "little") < 32000 and score > 0:      # <= 0: left over from a model swap
            res.append({"time": float(line.split()[0]),
                        "score": round(float(np.frombuffer(x[40:44], "<f4")[0]), 3)})
    return res


def listen(seconds):
    """Wait and return the detections the AOP makes in that time."""
    t0 = time.time()
    time.sleep(seconds)
    return {"seconds": seconds, "detections": detections(since=f"@{t0:.3f}")}


def _sink_volume(v=None):
    if v is None:
        out = subprocess.run(["wpctl", "get-volume", "@DEFAULT_AUDIO_SINK@"], capture_output=True, text=True).stdout
        try:
            return float(out.split()[1])
        except (IndexError, ValueError):
            return None
    subprocess.run(["wpctl", "set-volume", "@DEFAULT_AUDIO_SINK@", f"{v:.2f}"], stderr=subprocess.DEVNULL)


def selftest(project, n=8, gap=4.0, seed=None, volume=None, sink_volume=0.6, log=print):
    """Plays unseen synthetic takes of the phrase, and as many near misses, through the speakers, and counts what the
    AOP detects. Audible in the room. The wake-word hook is paused meanwhile."""
    from . import synth
    from scipy.signal import resample_poly
    import soundfile as sf
    rnd = random.Random(seed if seed is not None else int(time.time()))
    conf = project.cfg.get("confusables") or synth.OTHER_WAKE
    items = [("pos", rnd.choice(synth.variants(project.phrase))) for _ in range(n)] + \
            [("neg", rnd.choice(conf[:10] + synth.OTHER_WAKE[:3])) for _ in range(n)]
    rnd.shuffle(items)
    synth._init()
    tmp = tempfile.mkdtemp(prefix="aopww-selftest-")
    subprocess.run(["systemctl", "--user", "stop", "aop-vt-listen"], stderr=subprocess.DEVNULL)
    results = []
    old_volume = _sink_volume()
    try:
        if sink_volume and old_volume is not None:
            _sink_volume(sink_volume)          # the laptop's mic must hear its own speakers: raised for the test only
        time.sleep(1.5)
        for i, (kind, text) in enumerate(items):
            name, spk, ls, y = synth._synth(rnd, text)
            y = np.concatenate([np.zeros(8000, np.int16), y, np.zeros(8000, np.int16)])
            y48 = resample_poly(y.astype(np.float32), 3, 1)
            y48 = np.clip(y48 * (0.6 * 32767 / (np.abs(y48).max() + 1)), -32768, 32767).astype(np.int16)
            f = os.path.join(tmp, f"{i}.wav")
            sf.write(f, y48, 48000)
            t0 = time.time()
            cmd = ["pw-play"] + (["--volume", str(volume)] if volume else []) + [f]
            subprocess.run(cmd, stderr=subprocess.DEVNULL)
            time.sleep(gap)
            hits = [d["score"] for d in detections(since=f"@{t0 - 0.2:.3f}")]
            results.append({"kind": kind, "text": text, "voice": name, "fired": hits})
            log(f"{kind} {text!r} ({name}): {'FIRED ' + str(hits) if hits else '-'}")
    finally:
        if sink_volume and old_volume is not None:
            _sink_volume(old_volume)
        _restart_listener()
    pos = [r for r in results if r["kind"] == "pos"]
    neg = [r for r in results if r["kind"] == "neg"]
    return {"tested": project.slug, "boot_default": (active() or {}).get("slug"),
            "wake_word_fired": f"{sum(1 for r in pos if r['fired'])}/{len(pos)}",
            "near_misses_fired": f"{sum(1 for r in neg if r['fired'])}/{len(neg)}",
            "note": "synthetic voices through the laptop speakers into its own mic: a rough check, harder than a "
                    "person in the room", "results": results}


def system_files():
    return os.path.join(TOOL, "system")
