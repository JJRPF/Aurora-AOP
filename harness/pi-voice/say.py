#!/usr/bin/env python3
"""Say a phrase through the JLab headphones (on the Mac's mic) with Piper, logging the Pi's wall-clock time.
  say.py "Hey Siri" [--voice en_US-lessac-medium] [--repeat 5] [--gap 8] [--tag run1]
Clips are cached in ~/aop-voice/clips/. Each play is logged to ~/aop-voice/said.log as
"<ISO time> <tag> <voice> <phrase>", the same clock as the hypervisor console (hv-run.sh stamps lines on the Pi)."""
import argparse, os, subprocess, time, wave, datetime
from piper import PiperVoice
D = os.path.expanduser("~/aop-voice")
ap = argparse.ArgumentParser()
ap.add_argument("phrase"); ap.add_argument("--voice", default="en_US-lessac-medium")
ap.add_argument("--repeat", type=int, default=1); ap.add_argument("--gap", type=float, default=8)
ap.add_argument("--tag", default="-"); ap.add_argument("--volume", type=float, default=1.0)
a = ap.parse_args()
mac = os.environ.get("JLAB_MAC", "58:75:12:05:92:25"); sink = f"bluez_output.{mac.replace(':', '_')}.1"
os.makedirs(f"{D}/clips", exist_ok=True)
clip = f"{D}/clips/{a.voice}-{''.join(c for c in a.phrase if c.isalnum())}.wav"
if not os.path.exists(clip):
    v = PiperVoice.load(f"{D}/{a.voice}.onnx")
    with wave.open(clip, "wb") as w:
        v.synthesize_wav(a.phrase, w) if hasattr(v, "synthesize_wav") else v.synthesize(a.phrase, w)
    # normalise to a -1 dBFS peak: the headphones lie on the Mac's mic and need all the level they can get
    import array
    with wave.open(clip) as r:
        p, x = r.getparams(), array.array("h", r.readframes(r.getnframes()))
    g = 32767 * 10 ** (-1 / 20) / max(1, max(abs(v) for v in x))
    x = array.array("h", (max(-32768, min(32767, int(v * g))) for v in x))
    with wave.open(clip, "wb") as w:
        w.setparams(p); w.writeframes(x.tobytes())
for i in range(a.repeat):
    t = datetime.datetime.now().isoformat(timespec="milliseconds")
    subprocess.run(["pw-play", "--target", sink, "--volume", str(a.volume), clip], check=True)
    with open(f"{D}/said.log", "a") as f:
        f.write(f"{t} {a.tag} {a.voice} {a.phrase}\n")
    print(t, a.phrase, flush=True)
    if i + 1 < a.repeat:
        time.sleep(a.gap)
