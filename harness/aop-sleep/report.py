#!/usr/bin/env python3
"""Match the AOP's reports in a sleep-test run to the Pi's plays.  report.py data/aop-sleep/<stamp>
A report: u64 trigger time (us, AOP clock) @0, u64 start sample @8, u64 samples from trigger to report @16, f32 score
@40. New detections have a lag under 32000 samples; a report with an earlier start sample closes that detection.
The AOP's sample clock (16 kHz) is aligned to the Pi's clock on the first detection."""
import struct, sys, os
d = sys.argv[1]
plays = [(float(a), b) for a, b in (l.split() for l in open(os.path.join(d, "pi-plays.log"))) if b != "end"]
reps = []
for l in open(os.path.join(d, "kernel.log")):
    if "aop-voicetrigger report" in l:
        x = bytes(int(v, 16) for v in l.split("[", 1)[1].strip().rstrip("]").split(", "))
        ts, st, lag = struct.unpack_from("<3Q", x, 0)
        reps.append((float(l.split()[0]), ts, st, lag, struct.unpack_from("<f", x, 40)[0]))
new = [r for r in reps if r[3] < 32000]
lines = [f"{len(reps)} reports, {len(new)} new detections; plays: {len(plays)}"]
if new:
    t0 = new[0][1] / 1e6                                     # AOP microsecond clock of the first detection
    # align: the first detection belongs to the nearest play before it, about 1 s after that play started
    for (logged, ts, st, lag, sc) in new:
        rel = ts / 1e6 - t0
        lines.append(f"detection: AOP time +{rel:6.2f} s from the first, score {sc:.3f}, delivered "
                     f"{logged - plays[0][0]:+.1f} s after the first play")
    gaps_aop = [round((b[1] - a[1]) / 1e6, 2) for a, b in zip(new, new[1:])]
    gaps_pi = [round(b[0] - a[0], 2) for a, b in zip(plays, plays[1:])]
    lines.append(f"gaps between detections (AOP clock): {gaps_aop}")
    lines.append(f"gaps between plays (Pi clock):        {gaps_pi}  ({' '.join(c for _, c in plays)})")
# when the sleep ended, against the first play: a wake on detection ends it about 1-2 s after a play
for l in open(os.path.join(d, "kernel.log")):
    if "PM: suspend exit" in l and plays:
        lines.append(f"suspend exit {float(l.split()[0]) - plays[0][0]:+.1f} s after the first play")
    if "wake source:" in l or "detection during a sleep" in l or "left running for the sleep" in l or "SLP_DDR requested" in l:
        lines.append(l.split("kernel: ", 1)[-1].strip())
print("\n".join(lines))
open(os.path.join(d, "analysis.txt"), "w").write("\n".join(lines) + "\n")
