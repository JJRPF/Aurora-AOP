# SPDX-License-Identifier: MIT
"""The machine side: install a model on the AOP (live and at boot), watch detections, test through the speakers.

Two ways to reach the AOP's voice trigger:

- /dev/aop-voicetrigger (the kernel's aop_voicetrigger driver): the session service aop-wakeword
  (system/aop-wakeword-listen) holds it open with the model in ~/.local/share/aopww/active.bin, or for a live-only
  install $XDG_RUNTIME_DIR/aopww/active.bin, and logs one "detection score=..." line per detection. No root.
- The research kernel's debugfs (patches/): root's aop-vt-arm arms /var/lib/aurora-aop/active.bin at boot, else
  Apple's vt-model.bin, and the reports are read from the kernel log. Writing there needs root: sudo -n is tried, and
  when it would ask for a password the command to run is returned instead.
"""
import glob
import json
import os
import random
import shutil
import subprocess
import tempfile
import time

import numpy as np

from .common import DEVICE_DIR, TOOL, now

ARM = "/usr/local/bin/aop-vt-arm"
DEV = "/dev/aop-voicetrigger"
USER_DIR = os.path.join(os.environ.get("XDG_DATA_HOME") or os.path.expanduser("~/.local/share"), "aopww")
RUN_DIR = os.path.join(os.environ.get("XDG_RUNTIME_DIR") or f"/run/user/{os.getuid()}", "aopww")
NEW_MAX_AGE = 32000          # a report's samples since the trigger: under this it is a new detection


def kernel_interface():
    """True when the kernel offers /dev/aop-voicetrigger (else the research kernel's debugfs)."""
    return os.path.exists(DEV)


def listener_unit():
    return "aop-wakeword" if kernel_interface() else "aop-vt-listen"


def _sudo(args, input=None):
    return subprocess.run(["sudo", "-n"] + args, input=input, capture_output=True, text=True)


def can_sudo():
    return _sudo(["true"]).returncode == 0


def _model_dir():
    """Where the model the AOP runs lives: the live-only one first, then the installed one."""
    if not kernel_interface():
        return DEVICE_DIR
    return RUN_DIR if os.path.exists(os.path.join(RUN_DIR, "active.bin")) else USER_DIR


def active_model():
    """Path of the model file the AOP runs, or None. On the debugfs kernel, Apple's model when none is installed."""
    path = os.path.join(_model_dir(), "active.bin")
    if os.path.exists(path):
        return path
    apple = os.path.join(DEVICE_DIR, "vt-model.bin")
    return apple if not kernel_interface() and os.path.exists(apple) else None


def active():
    try:
        return json.load(open(os.path.join(_model_dir(), "active.json")))
    except (OSError, ValueError):
        return None


def quiet(on):
    """While on, detections still show but the listener runs no action ("Heard", the hook)."""
    f = os.path.join(RUN_DIR, "quiet")
    if on:
        os.makedirs(RUN_DIR, exist_ok=True)
        open(f, "w").close()
    elif os.path.exists(f):
        os.unlink(f)


def is_quiet():
    return os.path.exists(os.path.join(RUN_DIR, "quiet"))


def hold_action():
    """Context for selftest and record: the wake word keeps listening, but fires no action meanwhile."""
    class _Hold:
        def __enter__(self):
            if kernel_interface():
                quiet(True)
            else:
                subprocess.run(["systemctl", "--user", "stop", "aop-vt-listen"], stderr=subprocess.DEVNULL)

        def __exit__(self, *exc):
            if kernel_interface():
                quiet(False)
            else:
                subprocess.run(["systemctl", "--user", "start", "aop-vt-listen"], stderr=subprocess.DEVNULL)
    return _Hold()


def _journal_cmd():
    if kernel_interface():
        return ["journalctl", "--user", "-u", "aop-wakeword", "-o", "short-unix"]
    return ["journalctl", "-k", "-o", "short-unix"]


def parse_detection(line):
    """One journal line (short-unix) -> {time, score, start} for a new detection, else None."""
    try:
        t = float(line.split()[0])
    except (IndexError, ValueError):
        return None
    if " detection score=" in line:
        f = dict(kv.split("=", 1) for kv in line.split(" detection ", 1)[1].split() if "=" in kv)
        try:
            return {"time": t, "score": round(float(f["score"]), 3), "start": int(f["start"])}
        except (KeyError, ValueError):
            return None
    if "aop-voicetrigger report" not in line or "[" not in line:
        return None
    try:
        x = bytes(int(v, 16) for v in line.split("[", 1)[1].strip().rstrip("]").split(", "))
    except ValueError:
        return None
    score = float(np.frombuffer(x[40:44], "<f4")[0])
    if int.from_bytes(x[16:24], "little") < NEW_MAX_AGE and score > 0:      # <= 0: left over from a model swap
        return {"time": t, "score": round(score, 3), "start": int.from_bytes(x[8:16], "little")}
    return None


def follow(callback, stop):
    """Calls callback({time, score, start}) for each new detection, as it happens, until stop is set."""
    p = subprocess.Popen(_journal_cmd() + ["-f", "-n", "0"], stdout=subprocess.PIPE, stderr=subprocess.DEVNULL,
                         text=True)
    try:
        for line in p.stdout:
            if stop.is_set():
                break
            d = parse_detection(line)
            if d:
                callback(d)
    finally:
        p.terminate()


def detections(since="-10min", until=None):
    """New detections between two journal times: [{time, score, start}]."""
    cmd = _journal_cmd() + ["--since", since] + (["--until", until] if until else [])
    try:
        out = subprocess.run(cmd, capture_output=True, text=True, timeout=20).stdout
    except (OSError, subprocess.SubprocessError):
        return []
    return [d for d in map(parse_detection, out.splitlines()) if d]


def _listener_says(since, words, timeout=6.0):
    """Waits for the aop-wakeword service to log one of words after since; returns that line or None."""
    end = time.time() + timeout
    while time.time() < end:
        out = subprocess.run(["journalctl", "--user", "-u", "aop-wakeword", "-o", "cat", "--since", f"@{since:.3f}"],
                             capture_output=True, text=True).stdout
        for line in out.splitlines():
            if any(w in line for w in words):
                return line
        time.sleep(0.3)
    return None


def _swap_user(model, meta, boot):
    """The /dev interface: put the model where the listener reads it and have it load it."""
    d = USER_DIR if boot else RUN_DIR
    os.makedirs(d, exist_ok=True)
    if boot:
        for f in ("active.bin", "active.json"):          # an installed model replaces a live-only one
            if os.path.exists(os.path.join(RUN_DIR, f)):
                os.unlink(os.path.join(RUN_DIR, f))
    shutil.copyfile(model, os.path.join(d, "active.bin.new"))
    os.replace(os.path.join(d, "active.bin.new"), os.path.join(d, "active.bin"))
    with open(os.path.join(d, "active.json"), "w") as f:
        json.dump(meta, f, indent=1)
    t0 = time.time()
    running = subprocess.run(["systemctl", "--user", "is-active", "-q", "aop-wakeword"]).returncode == 0
    subprocess.run(["systemctl", "--user", "reload" if running else "start", "aop-wakeword"],
                   stderr=subprocess.DEVNULL)
    line = _listener_says(t0, ("listening for", "not taken", "no model"))
    return {"ok": bool(line and "listening for" in line), "log": [line or "aop-wakeword said nothing"]}


def install(project, boot=True):
    """Copy the project's model to the device directory and swap it onto the AOP now (reset, configure, start)."""
    model = project.path("model.bin")
    if not os.path.exists(model):
        raise SystemExit(f"{project.slug} has no model yet: run `aopww train {project.slug}`")
    meta = json.load(open(project.path("model.json")))
    meta = dict(meta, installed=now())
    if kernel_interface():
        r = _swap_user(model, meta, boot)
        return {"installed": r["ok"], "phrase": project.phrase, "threshold": meta.get("threshold"),
                "boot_default": boot, "arm_log": r["log"]}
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
    """Back to Apple's own "Hey Siri" model (vt-model.bin, copied from macOS by hand), now and at boot."""
    apple = os.path.join(DEVICE_DIR, "vt-model.bin")
    if kernel_interface():
        if not os.path.exists(apple):
            return {"done": False, "error": f"no Apple model at {apple}"}
        r = _swap_user(apple, {"phrase": "Hey Siri", "slug": None, "note": "Apple's model", "installed": now()},
                       True)
        return {"done": r["ok"], "arm_log": r["log"]}
    script = f"rm -f {DEVICE_DIR}/active.bin {DEVICE_DIR}/active.json; AOP_VT_MODEL={apple} {ARM} --reload"
    if not can_sudo():
        return {"done": False, "ask_the_owner_to_run": f"sudo bash -c {json.dumps(script)}"}
    r = _sudo(["bash", "-c", script])
    _restart_listener()
    return {"done": "after start: runn" in r.stdout + r.stderr, "arm_log": (r.stdout + r.stderr).splitlines()}


def _restart_listener():
    subprocess.run(["systemctl", "--user", "restart", listener_unit()], stderr=subprocess.DEVNULL)


def aop_state():
    """runn/cnfg/redy on the debugfs kernel (one EPIC call, root); on /dev, whether the listener has a model loaded."""
    if kernel_interface():
        if subprocess.run(["systemctl", "--user", "is-active", "-q", "aop-wakeword"]).returncode != 0:
            return "off"
        out = subprocess.run(["journalctl", "--user", "-u", "aop-wakeword", "-o", "cat", "-n", "50"],
                             capture_output=True, text=True).stdout.splitlines()
        last = [l for l in out if l.startswith(("listening for", "no model", "model "))]
        return "listening" if last and last[-1].startswith("listening for") else "no model"
    if not can_sudo():
        return None
    r = _sudo([ARM, "--state"])
    return r.stdout.strip().split()[-1] if r.returncode == 0 and r.stdout.strip() else None


def status():
    def unit(args):
        return subprocess.run(["systemctl"] + args, capture_output=True, text=True).stdout.strip()
    res = {
        "interface": DEV if kernel_interface() else "debugfs (research kernel)",
        "active_wake_word": active() or ({"phrase": None, "slug": None} if kernel_interface()
                                         else {"phrase": "Hey Siri (Apple's model)", "slug": None}),
        "aop_state": aop_state(),
        "listener": unit(["--user", "is-active", listener_unit()]),
        "recent_detections": detections(since="-1h")[-5:],
    }
    if kernel_interface():
        res["wakes_from_sleep"] = sleep_wake()
    else:
        res["arm_service"] = unit(["is-active", "aop-vt-arm"])
    return res


def _wakeup_file():
    f = glob.glob("/sys/bus/platform/devices/aop_voicetrigger*/power/wakeup")
    return f[0] if f else None


def sleep_wake(on=None):
    """Whether a detection wakes the system from sleep (the device's power/wakeup); with on, sets it (root)."""
    f = _wakeup_file()
    if f is None:
        return None
    if on is not None:
        val = "enabled" if on else "disabled"
        try:
            with open(f, "w") as fh:
                fh.write(val)
        except PermissionError:
            r = _sudo(["tee", f], input=val)
            if r.returncode != 0:
                return {"done": False, "ask_the_owner_to_run": f"echo {val} | sudo tee {f}"}
    with open(f) as fh:
        return fh.read().strip() == "enabled"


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
    results = []
    old_volume = _sink_volume()
    hold = hold_action()
    hold.__enter__()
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
        hold.__exit__(None, None, None)
        shutil.rmtree(tmp, ignore_errors=True)
    pos = [r for r in results if r["kind"] == "pos"]
    neg = [r for r in results if r["kind"] == "neg"]
    return {"tested": project.slug, "boot_default": (active() or {}).get("slug"),
            "wake_word_fired": f"{sum(1 for r in pos if r['fired'])}/{len(pos)}",
            "near_misses_fired": f"{sum(1 for r in neg if r['fired'])}/{len(neg)}",
            "note": "synthetic voices through the laptop speakers into its own mic: a rough check, harder than a "
                    "person in the room", "results": results}


def system_files():
    return os.path.join(TOOL, "system")
