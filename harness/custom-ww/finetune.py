# SPDX-License-Identifier: MIT
"""Post-train an aopww model on the owner's takes: start from a run's net.pt, train briefly with the owner's takes
weighted heavily and a sample of the synthetic clips kept in, so it learns the owner's way of saying the phrase
(e.g. with no pause after "Hey") without forgetting what it rejects. Tests on the same held-out stream as the run.

  AOPWW_HOME=... PYTHONPATH=<aop-wakeword> python finetune.py hey-omarchy --from-run 5 [--owner-copies 300]
  [--all-owner]   train on every owner take (no held-out owner check): for the model that ships to the owner

Writes <project>/runs/<n>/ like `aopww train` (model.bin, report.json, net.pt), with "finetuned_from" in the report.
"""
import argparse
import json
import os
import time

import numpy as np
import torch

from aopww import blob as cblob
from aopww import engine as V
from aopww import train as T
from aopww.audio import PARTS, lead_in, load_noise, mix
from aopww.common import Project


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("name")
    ap.add_argument("--from-run", type=int, required=True)
    ap.add_argument("--owner-copies", type=int, default=300)
    ap.add_argument("--synth-pos", type=int, default=3000, help="synthetic positives kept in (forgetting guard)")
    ap.add_argument("--synth-neg", type=int, default=6000)
    ap.add_argument("--steps", type=int, default=4000)
    ap.add_argument("--hmm-d", type=float, default=2.5)
    ap.add_argument("--kw-frac", type=float, default=0.10)
    ap.add_argument("--max-fa-per-hour", type=float, default=30.0)
    ap.add_argument("--all-owner", action="store_true")
    ap.add_argument("--seed", type=int, default=7)
    ap.add_argument("--threads", type=int, default=6)
    a = ap.parse_args()

    p = Project(a.name)
    torch.set_num_threads(a.threads)
    keys = [k.lower() for k in p.cfg["keys"]]
    # the same split as `aopww train` with the same seed and data, so the test stream is the run's own
    rng = np.random.default_rng(a.seed)
    rows = T.read_rows(p.data_dirs("tts"), keys)
    rng.shuffle(rows)
    pos = [x for x in rows if x[0]["kind"] == "pos"]
    neg = [x for x in rows if x[0]["kind"] == "neg"]
    n_tp, n_tn = max(60, len(pos) // 10), max(150, len(neg) // 10)
    test_pos, train_pos, test_neg, train_neg = pos[:n_tp], pos[n_tp:], neg[:n_tn], neg[n_tn:]
    voice_dirs = p.data_dirs("voice")
    owner = T.read_rows(voice_dirs, keys)
    if a.all_owner:
        owner_train, owner_test = owner, []
    else:
        owner_train = [x for i, x in enumerate(owner) if i % 4 != 3]
        owner_test = [x for i, x in enumerate(owner) if i % 4 == 3]

    src = torch.load(p.path("runs", str(a.from_run), "net.pt"), weights_only=False)
    net = T.Net(src["lo"], src["hi"])
    net.load_state_dict(src["state"])
    log_prior = src["log_prior"]              # the base model's calibration: the owner-heavy mix would skew it

    frng = np.random.default_rng(a.seed + 7)
    sp = [train_pos[i] for i in frng.choice(len(train_pos), min(a.synth_pos, len(train_pos)), replace=False)]
    sn = [train_neg[i] for i in frng.choice(len(train_neg), min(a.synth_neg, len(train_neg)), replace=False)]
    beds = load_noise(voice_dirs)
    fe = V.FrontEnd(cblob.frontend_params())
    t0 = time.time()
    u = T.Utterances()
    T.add_clips(u, sp + sn, beds, fe, frng, {"pos": 1, "neg": 1}, speed=True)
    T.add_clips(u, owner_train, beds, fe, frng, {"pos": a.owner_copies, "neg": max(1, a.owner_copies // 3)}, speed=False)
    u.build()
    print(f"owner takes: train {len(owner_train)}, held out {len(owner_test)}; synthetic {len(sp)} pos {len(sn)} neg; "
          f"frames {len(u.F)} by unit {np.bincount(u.Y).tolist()} ({time.time() - t0:.0f}s)", flush=True)
    print("realigned frames", T.realign(net, u), flush=True)     # the owner's parts placed by the base model
    T.fit(net, u, a.steps, frng, 3e-4, a.kw_frac, quant=False)
    print("realigned frames", T.realign(net, u), flush=True)
    T.fit(net, u, a.steps // 2, frng, 1e-4, a.kw_frac, quant=True)

    layers = [(l.weight.detach().numpy().astype(np.float64), l.bias.detach().numpy().astype(np.float64))
              for l in net.lin]
    net_bytes = cblob.network(src["lo"], src["hi"], layers, log_prior)
    hmm_bytes = cblob.hmm([(1, 1.001)] * 8 + [(q + 2, a.hmm_d) for q in range(PARTS)])
    probe = cblob.pack(net_bytes, hmm_bytes, threshold=0.0)

    trng = np.random.default_rng(a.seed + 1000)
    pieces = [("pos", f) for _, f in test_pos] + [("neg", f) for _, f in test_neg]
    stream, spans, at = [], [], 0
    for i in trng.permutation(len(pieces)):
        kind, f = pieces[i]
        pcm, _, (s0, s1) = mix(np.load(f), kind, beds, trng)
        if kind == "pos":
            spans.append((at + s0, at + s1))
        stream.append(pcm)
        at += len(pcm)
    stream = np.concatenate(stream)
    hours = len(stream) / 16000 / 3600
    scores = T.stream_step_scores(probe, stream)
    sweep = []
    for thr in np.arange(0.4, 4.0, 0.05):
        hit, fa = T.evaluate(scores, spans, thr)
        sweep.append([round(float(thr), 2), round(hit / len(spans), 3), fa, round(fa / hours, 1)])
    ok = [s for s in sweep if s[3] <= a.max_fa_per_hour]
    thr = ok[0][0] if ok else sweep[-1][0]
    chosen = next(s for s in sweep if s[0] == thr)
    zero = next((s for s in sweep if s[2] == 0), sweep[-1])
    print(f"threshold {thr:.2f}: recall {chosen[1]:.3f}, {chosen[3]:.1f} FA/h; zero FA from {zero[0]:.2f} "
          f"(recall {zero[1]:.3f})", flush=True)

    bb = V.Blob(probe)
    owner_scores = []
    for r, f in owner_test:
        sc = float(V.run(bb, lead_in(np.load(f)))[0])
        owner_scores.append({"kind": r["kind"], "text": r["text"], "style": r.get("style", ""), "score": round(sc, 3)})
        print(f"owner held-out {r['kind']} {r['text']!r} ({r.get('style', '')}): {sc:.2f}", flush=True)
    op = [s["score"] for s in owner_scores if s["kind"] == "pos"]
    on = [s["score"] for s in owner_scores if s["kind"] == "neg"]

    n = 1 + max(int(r) for r in p.runs())
    out = p.path("runs", str(n))
    os.makedirs(out)
    open(os.path.join(out, "model.bin"), "wb").write(cblob.pack(net_bytes, hmm_bytes, threshold=thr))
    open(os.path.join(out, "probe.bin"), "wb").write(probe)
    torch.save({"state": net.state_dict(), "lo": src["lo"], "hi": src["hi"], "log_prior": log_prior},
               os.path.join(out, "net.pt"))
    report = {"phrase": p.phrase, "run": n, "finetuned_from": a.from_run, "steps": a.steps + a.steps // 2,
              "hmm_d": a.hmm_d, "kw_frac": a.kw_frac,
              "owner_copies": a.owner_copies, "all_owner": a.all_owner,
              "clips": {"synth_pos": len(sp), "synth_neg": len(sn), "test_pos": len(test_pos),
                        "test_neg": len(test_neg), "owner_train": len(owner_train), "owner_test": len(owner_test)},
              "test_hours": round(hours, 3), "threshold": thr, "recall": chosen[1],
              "false_alarms_per_hour": chosen[3], "zero_fa": {"threshold": zero[0], "recall": zero[1]},
              "owner_held_out": owner_scores,
              "owner_recall": round(float(np.mean([s > thr for s in op])), 3) if op else None,
              "owner_neg_fires": int(np.sum([s > thr for s in on])) if on else None,
              "sweep": sweep, "seconds": round(time.time() - t0)}
    json.dump(report, open(os.path.join(out, "report.json"), "w"), indent=1)
    print("run_dir:", out, flush=True)


if __name__ == "__main__":
    main()
