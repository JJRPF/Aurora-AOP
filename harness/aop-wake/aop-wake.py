#!/usr/bin/env python3
"""aop-wake (T3): wake word on the AOP's low-power mic (lpai) -> "heard" notification and the wake-word hook.

Reads the AOP `lpai` capture PCM (ALSA hw:0,1: S16_LE, 3 ch, 16 kHz, the only format the driver offers)
with arecord, applies a fixed gain (lpai has no gain stage: about 27 dB quieter than PipeWire's mic),
scores each 80 ms frame with an openWakeWord model on the main CPU, and on a detection runs the action
command (default: aop-wake-action: a notification, then `omarchy-hook wake-word`, which any assistant can hook
into). A main-CPU stand-in until the AOP's own `aop-voicetrigger` service does the listening, as Siri's does. Settings come from the environment (see aop-wake.env).
"""
import os, sys, time, signal, subprocess, shlex
import numpy as np
import onnxruntime as ort

# One inference thread with no spin-waiting: the model needs about 2 ms per 80 ms frame, and onnxruntime's
# default pool (one spinning thread per core) costs more CPU than the inference itself.
_Session = ort.InferenceSession
def _one_thread_session(path, sess_options=None, providers=None, **kw):
    o = sess_options or ort.SessionOptions()
    o.intra_op_num_threads = 1; o.inter_op_num_threads = 1
    o.add_session_config_entry("session.intra_op.allow_spinning", "0")
    return _Session(path, sess_options=o, providers=["CPUExecutionProvider"], **kw)
ort.InferenceSession = _one_thread_session

import openwakeword
from openwakeword.model import Model

E = os.environ.get
DEVICE = E("AOP_WAKE_DEVICE", "hw:0,1")
CHANNEL = int(E("AOP_WAKE_CHANNEL", "0"))           # 0 and 2 carry audio; 1 has a +224 offset (meaning unknown)
GAIN_DB = float(E("AOP_WAKE_GAIN_DB", "24"))
MODEL = E("AOP_WAKE_MODEL", "hey_jarvis")           # alexa, hey_jarvis, hey_marvin, hey_mycroft, or a .onnx path
THRESHOLD = float(E("AOP_WAKE_THRESHOLD", "0.5"))
COOLDOWN = float(E("AOP_WAKE_COOLDOWN", "3"))
LOG_ABOVE = float(E("AOP_WAKE_LOG_ABOVE", "0.2"))   # log near misses, for tuning
ACTION = E("AOP_WAKE_ACTION", os.path.join(os.path.dirname(os.path.abspath(__file__)), "aop-wake-action"))
CH, FRAME = 3, 1280                                  # 80 ms at 16 kHz

def log(msg):
    print(time.strftime("%F %T"), msg, flush=True)

def model_path(name):
    if name.endswith(".onnx"):
        return name
    d = os.path.join(os.path.dirname(openwakeword.__file__), "resources", "models")
    hits = [f for f in os.listdir(d) if f.startswith(name + "_v") and f.endswith(".onnx")]
    if not hits:
        sys.exit(f"no openWakeWord model named {name} in {d}")
    return os.path.join(d, sorted(hits)[-1])

def main():
    path = model_path(MODEL)
    m = Model(wakeword_model_paths=[path])
    gain = 10 ** (GAIN_DB / 20)
    cmd = ["arecord", "-q", "-D", DEVICE, "-f", "S16_LE", "-c", str(CH), "-r", "16000", "-t", "raw"]
    rec = subprocess.Popen(cmd, stdout=subprocess.PIPE)
    signal.signal(signal.SIGTERM, lambda *_: (rec.terminate(), sys.exit(0)))
    log(f"listening on {DEVICE} ch{CHANNEL}, gain {GAIN_DB:+.0f} dB, model {os.path.basename(path)}, "
        f"threshold {THRESHOLD}, action {ACTION}")
    nbytes = FRAME * CH * 2
    last = 0.0
    while True:
        buf = rec.stdout.read(nbytes)
        if len(buf) < nbytes:
            log(f"arecord ended (exit {rec.poll()}); exiting so systemd restarts us")
            return 1
        x = np.frombuffer(buf, dtype=np.int16).reshape(-1, CH)[:, CHANNEL].astype(np.float32)
        x = np.clip((x - x.mean()) * gain, -32768, 32767).astype(np.int16)
        score = max(m.predict(x).values())
        now = time.monotonic()
        if score >= LOG_ABOVE:
            log(f"score {score:.3f}")
        if score >= THRESHOLD and now - last > COOLDOWN:
            last = now
            log(f"WAKE (score {score:.3f}): running {ACTION}")
            subprocess.Popen(shlex.split(ACTION) + [f"{score:.2f}", MODEL])
            m.reset()

if __name__ == "__main__":
    sys.exit(main())
