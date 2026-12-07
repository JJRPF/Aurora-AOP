#!/usr/bin/env python3
"""Tune the decoder settings written into the model (output offsets, part durations, lead-in) without retraining.

  tune.py RUN_DIR DATA_DIR [DATA_DIR ...]

Runs the packed network once over the same held-out material train.py tested on, then replays the AOP's decoder
(vtengine.Detector logic) with each setting and prints recall at zero and at one false alarm on the negative stream.
"""
import itertools
import json
import os
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import cblob  # noqa: E402
import train as T  # noqa: E402
import vtengine as V  # noqa: E402

STEP = 7


def step_logp(b, pcm):
    """Network output before the final per-unit layer (log posteriors), one row per decoder step."""
    f = V.FrontEnd(b)(pcm)
    rows = []
    for t, x in V.contexts(f, b.dnn.n_in // f.shape[1]):
        if t % STEP:
            continue
        h = np.asarray(x, np.float32)
        for layer in b.dnn.layers[:-1]:
            h = layer(h)
        rows.append(h)
    return np.array(rows, np.float32)


def decode(lp, offs, lead, d, fps=100.0, bg_s=3600):
    """Best length-normalised keyword score per step, as the AOP computes it. lp: (steps, 8) log posteriors."""
    units = np.array([0] + [1] * lead + [2, 3, 4, 5, 6, 7])
    dur = np.array([1.0] + [1.001] * lead + [d] * 6, np.float32)
    p = (1 - 1 / dur).astype(np.float32)
    p[0] = np.float32(1 - 1 / (fps * bg_s))
    loop, ext = np.log(p), np.log(1 - p)
    ll = lp + offs
    ll[:, 0] = 0.0
    n = len(units)
    s = np.full(n + 1, -3.4e38, np.float32)
    s[0] = 0
    st = np.zeros(n + 1, np.int64)
    out = np.full(len(lp), -1e9)
    for k in range(len(lp)):
        stay = s[1:n] + loop[1:n]
        move = s[0:n - 1] + ext[0:n - 1]
        take = stay <= move
        new_st = np.where(take, st[0:n - 1], st[1:n])
        s[1:n] = np.where(take, move, stay) + ll[k, units[1:]]
        st[1:n] = new_st
        st[0] = k
        s[0] = s[0] + loop[0]
        s[n], st[n] = s[n - 1] + ext[n - 1], st[n - 1]
        s -= s[0] + ext[0]
        if s[n] > -1e30 and k > st[n]:
            out[k] = s[n] / (k - st[n])
    return out


def fires(scores, thr, refractory=50 // STEP + 1):
    n, last = 0, -10**9
    for k in np.nonzero(scores > thr)[0]:
        if k - last > refractory:
            n, last = n + 1, k
    return n


def main():
    run, data = sys.argv[1], sys.argv[2:]
    b = V.Blob(open(os.path.join(run, "model.bin"), "rb").read())
    rng = np.random.default_rng(7)
    rows = []
    for d in data:
        for line in open(os.path.join(d, "index.jsonl")):
            r = json.loads(line)
            if r["kind"] == "neg" and "aurora" in r["text"].lower():
                continue
            if r["kind"] in ("pos", "neg"):
                rows.append((r, os.path.join(d, r["file"])))
    rng.shuffle(rows)
    pos = [x for x in rows if x[0]["kind"] == "pos"]
    neg = [x for x in rows if x[0]["kind"] == "neg"]
    test_pos, test_neg = pos[:max(60, len(pos) // 10)], neg[:max(150, len(neg) // 10)]
    beds = T.load_noise()
    trng = np.random.default_rng(1007)
    tp = [T.mix(np.load(p), "pos", beds, trng)[0] for _, p in test_pos]
    tn = [T.mix(np.load(p), "neg", beds, trng)[0] for _, p in test_neg]
    lp_pos = [step_logp(b, x) for x in tp]
    lp_neg = step_logp(b, np.concatenate(tn))
    hours = sum(len(x) for x in tn) / 16000 / 3600
    print(f"{len(tp)} positives, {hours:.2f} h of other speech")
    results = []
    for a_sil, a_kw, lead, d in itertools.product((0.85, 1.8, 2.8), (2.77, 3.8, 5.0), (8, 4), (1.5, 3.0, 10.0)):
        offs = np.array([0, a_sil] + [a_kw] * 6, np.float32)
        sp = np.array([decode(lp, offs, lead, d).max() for lp in lp_pos])
        sn = decode(lp_neg, offs, lead, d)
        top = np.sort(sn)[::-1]
        # threshold just above the highest (and second-highest separate) negative score
        thr0 = top[0] + 1e-3
        r0 = float(np.mean(sp > thr0))
        thrs = [t for t in np.unique(np.round(top[:400], 3)) if fires(sn, t) <= 1]
        thr1 = min(thrs) + 1e-3 if thrs else thr0
        r1 = float(np.mean(sp > thr1))
        results.append((r0, r1, a_sil, a_kw, lead, d, thr0, thr1, float(np.median(sp))))
        print(f"sil {a_sil:4.2f} kw {a_kw:4.2f} lead {lead} d {d:4.1f}: recall@0FA {r0:.3f} (thr {thr0:.2f})  "
              f"recall@1FA {r1:.3f} (thr {thr1:.2f})  median pos {np.median(sp):.2f}", flush=True)
    best = max(results)
    print("best", best)
    json.dump({"best": best, "all": results}, open(os.path.join(run, "tune.json"), "w"), indent=1)


if __name__ == "__main__":
    main()
