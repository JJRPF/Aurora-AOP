#!/usr/bin/env python3
"""Per-channel level of a 16-bit WAV (stands in for `sox stat`, not installed here).
Usage: analyse.py file.wav   Prints min, max, mean (DC), RMS and dBFS per channel, and RMS per 0.5 s."""
import sys, wave, array, math
w = wave.open(sys.argv[1]); ch = w.getnchannels(); r = w.getframerate(); n = w.getnframes()
a = array.array('h', w.readframes(n))
print(f"{sys.argv[1]}: {n} frames, {n / r:.2f} s, {r} Hz, {ch} ch, {8 * w.getsampwidth()} bit")
for c in range(ch):
    x = a[c::ch]; m = sum(x) / len(x)
    rms = math.sqrt(sum((v - m) ** 2 for v in x) / len(x)); h = r // 2
    win = [round(math.sqrt(sum((v - m) ** 2 for v in x[i:i + h]) / h), 1) for i in range(0, len(x) - h + 1, h)]
    print(f"ch{c}: min {min(x)} max {max(x)} mean {m:.1f} rms {rms:.1f} ({20 * math.log10(max(rms, 1e-9) / 32768):.1f} dBFS)")
    print(f"     rms per 0.5 s: {win}")
