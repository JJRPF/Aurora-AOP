#!/usr/bin/env python3
"""Which held-out clips a trained model fires on: rebuilds train.py's test stream (same seeds and split) and lists
false alarms by the text of the clip they fall in. Usage: fa_report.py RUN_DIR THRESHOLD DATA_DIR [...]"""
import collections, json, os, sys
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import train as T  # noqa: E402

run, thr, data = sys.argv[1], float(sys.argv[2]), sys.argv[3:]
rng = np.random.default_rng(7)
rows = []
for d in data:
    for line in open(os.path.join(d, "index.jsonl")):
        r = json.loads(line)
        if r["kind"] == "neg" and "aurora" in r["text"].lower():
            continue
        if r["kind"] in ("pos", "neg") and os.path.exists(os.path.join(d, r["file"])):
            rows.append((r, os.path.join(d, r["file"])))
rng.shuffle(rows)
pos = [x for x in rows if x[0]["kind"] == "pos"]
neg = [x for x in rows if x[0]["kind"] == "neg"]
test_pos, test_neg = pos[:max(60, len(pos) // 10)], neg[:max(150, len(neg) // 10)]
beds = T.load_noise()
trng = np.random.default_rng(7 + 1000)
pieces = [("pos", r, p) for r, p in test_pos] + [("neg", r, p) for r, p in test_neg]
order = trng.permutation(len(pieces))
stream, where, at = [], [], 0
for i in order:
    kind, r, p = pieces[i]
    pcm, _, _ = T.mix(np.load(p), kind, beds, trng)
    where.append((at // T.HOP, (at + len(pcm)) // T.HOP, kind, r["text"]))
    stream.append(pcm)
    at += len(pcm)
steps = T.stream_step_scores(open(os.path.join(run, "model.bin"), "rb").read(), np.concatenate(stream))
fa, last = collections.Counter(), -10**9
for t, sc in steps:
    if sc > thr and t - last > 50:
        last = t
        w = next((x for x in where if x[0] <= t < x[1] + 100), None)
        if w and w[2] == "neg":
            fa[w[3]] += 1
        elif w is None:
            fa["?"] += 1
neg_texts = collections.Counter(r["text"] for _, r, _ in pieces if _ == "neg")
print(f"false alarms at {thr}: {sum(fa.values())}")
for text, n in fa.most_common():
    print(f"  {n:3d}  {text}   (of {neg_texts.get(text, 0)} clips)")
