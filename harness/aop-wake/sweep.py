#!/usr/bin/env python3
"""Offline check of the wake-word chain at lpai levels (no microphone, no speaker).
Usage: sweep.py NOISE.wav (an lpai capture, 3 ch) PHRASE.wav... (any rate, mono)
Each phrase is resampled to 16 kHz, scaled to a speech level on lpai, placed 0.5 s into 4 s of real lpai room noise
(channel 0), multiplied by the gain, and scored with hey_jarvis; prints the max score per level x gain x phrase.
Run with ~/.local/share/aop-wake/venv/bin/python."""
import sys, wave, os, numpy as np, openwakeword
from openwakeword.model import Model
P = os.path.join(os.path.dirname(openwakeword.__file__), "resources", "models")
m = Model(wakeword_model_paths=[os.path.join(P, os.environ.get("MODEL", "hey_jarvis_v0.1.onnx"))])
w = wave.open(sys.argv[1])
noise = np.frombuffer(w.readframes(w.getnframes()), dtype=np.int16).reshape(-1, 3)[:, 0].astype(np.float32)
noise -= noise.mean()
def load(p):
    w = wave.open(p); r = w.getframerate()
    x = np.frombuffer(w.readframes(w.getnframes()), dtype=np.int16).astype(np.float32)
    return np.interp(np.arange(0, len(x) / r, 1 / 16000), np.arange(len(x)) / r, x)
def rms_db(x): return 20 * np.log10(np.sqrt(np.mean(x ** 2)) / 32768)
def score(x):
    m.reset(); x = np.clip(x, -32768, 32767).astype(np.int16); s = 0.0
    for i in range(0, len(x) - 1280, 1280): s = max(s, float(max(m.predict(x[i:i + 1280]).values())))
    return s
names = [os.path.basename(f)[:-4].replace("-medium", "") for f in sys.argv[2:]]
print("speech dBFS on lpai | gain dB | " + " | ".join(names))
for lvl in (-45, -55, -65, -75):
    for g in (0, 12, 24, 36):
        row = []
        for f in sys.argv[2:]:
            s = load(f); s *= 10 ** ((lvl - rms_db(s)) / 20)
            x = np.zeros(16000 * 4, dtype=np.float32); x[8000:8000 + len(s)] += s[:len(x) - 8000]
            x += np.resize(noise, len(x)); row.append(f"{score(x * 10 ** (g / 20)):.2f}")
        print(f"{lvl} | {g} | " + " | ".join(row))
