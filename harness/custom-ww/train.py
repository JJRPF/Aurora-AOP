#!/usr/bin/env python3
"""Train the "Hey Aurora" first-pass model for the AOP (same shape as the AOP expects) and pack it.

  train.py OUT_DIR DATA_DIR [DATA_DIR ...] [--steps N] [--seed S]

DATA_DIRs hold gen.py output (index.jsonl + .npy). Room noise comes from the lpai captures in data/lpai-capture.
Writes OUT_DIR/model.bin (CBLOB, 0xa000 bytes), net.pt and report.json.
Units: 0 = other speech (reference), 1 = silence, 2..7 = six equal-time parts of the phrase (realigned after the
first pass).
"""
import argparse
import glob
import json
import os
import sys
import time

import numpy as np
import soundfile as sf
import torch
from scipy.signal import fftconvolve
import torch.nn as nn
import torch.nn.functional as F

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import cblob  # noqa: E402
import vtengine as V  # noqa: E402

FRAMES, COEFFS, N_UNITS, PARTS = 19, 13, 8, 6
HALF = FRAMES // 2
HOP, WIN = 160, 400
REPO = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))


# ---------------------------------------------------------------- audio
def load_noise():
    beds = []
    for f in sorted(glob.glob(os.path.join(REPO, "data/lpai-capture/*/lpai-*.wav"))):
        x = sf.read(f, dtype="int16")[0].reshape(-1, 3).astype(np.float32)
        for ch in (0, 2):
            y = x[:, ch] - x[:, ch].mean()
            if y.std() > 0.3:
                beds.append(y)
    if not beds:
        raise SystemExit("no lpai captures found under data/lpai-capture")
    return beds


def coloured(n, rng):
    kind = rng.integers(3)
    w = rng.standard_normal(n).astype(np.float32)
    if kind == 0:
        return w
    spec = np.fft.rfft(w)
    f = np.arange(len(spec), dtype=np.float32)
    f[0] = 1
    spec /= f ** (0.5 if kind == 1 else 1.0)
    y = np.fft.irfft(spec, n).astype(np.float32)
    return y / (y.std() + 1e-9)


def reverb(x, rng):
    rt60 = rng.uniform(0.15, 0.6)
    n = int(rt60 * 16000)
    t = np.arange(n) / 16000
    ir = (rng.standard_normal(n) * np.exp(-6.9 * t / rt60)).astype(np.float32)
    ir[0] = 1.0 / rng.uniform(0.2, 1.0)            # direct path vs room
    y = fftconvolve(x, ir)[: len(x) + n // 2]
    return y * (np.abs(x).max() / (np.abs(y).max() + 1e-9))


def speech_span(x):
    """First and last sample of the utterance in a clip: frames at least 12 dB over the clip's noise floor and within
    30 dB of its loudest frame; the stretch around the loudest frame, bridging pauses of up to 0.5 s."""
    n = max(1, (len(x) - WIN) // HOP + 1)
    e = np.array([10 * np.log10(np.mean(x[i * HOP:i * HOP + WIN].astype(np.float64) ** 2) + 1) for i in range(n)])
    thr = max(e.max() - 30, np.percentile(e, 20) + 12)
    on = e > thr
    peak = int(np.argmax(e))
    lo = hi = peak
    gap = 0
    for i in range(peak - 1, -1, -1):
        gap = 0 if on[i] else gap + 1
        if gap > 50:
            break
        if on[i]:
            lo = i
    gap = 0
    for i in range(peak + 1, n):
        gap = 0 if on[i] else gap + 1
        if gap > 50:
            break
        if on[i]:
            hi = i
    return lo * HOP, hi * HOP + WIN


def mix(clip, kind, beds, rng):
    """One noisy utterance and its per-frame labels."""
    x = clip.astype(np.float32)
    s0, s1 = speech_span(x)
    pre = int(rng.uniform(0.75, 1.6) * 16000) if kind == "pos" else int(rng.uniform(0.1, 1.2) * 16000)
    post = int(rng.uniform(0.2, 0.8) * 16000)
    peak = np.exp(rng.uniform(np.log(100), np.log(25000)))
    x = x * (peak / (np.abs(x).max() + 1e-9))
    if rng.random() < 0.5:
        x = reverb(x, rng)
    n = pre + len(x) + post
    bed = beds[rng.integers(len(beds))]
    reps = int(np.ceil((n + 1) / len(bed))) + 1
    o = rng.integers(len(bed))
    y = np.tile(bed, reps)[o:o + n] * np.exp(rng.uniform(np.log(0.7), np.log(25)))
    if rng.random() < 0.6:
        y += coloured(n, rng) * np.exp(rng.uniform(np.log(0.5), np.log(peak / 3)))
    y[pre:pre + len(x)] += x
    pcm = np.clip(y, -32768, 32767).astype(np.int16)
    n_frames = max(0, (len(pcm) - WIN - 1) // HOP + 1)
    centre = np.arange(n_frames) * HOP + WIN // 2
    lab = np.ones(n_frames, np.int64)
    a, b = pre + s0, pre + s1
    inside = (centre >= a) & (centre < b)
    if kind == "pos":
        lab[inside] = 2 + np.minimum(((centre[inside] - a) * PARTS) // max(b - a, 1), PARTS - 1)
    else:
        lab[inside] = 0
    return pcm, lab, (a, b)


# ---------------------------------------------------------------- data set
class Utterances:
    def __init__(self):
        self.feats, self.labels, self.kinds, self.spans = [], [], [], []

    def add(self, f, lab, kind, span):
        self.feats.append(f)
        self.labels.append(lab)
        self.kinds.append(kind)
        self.spans.append(span)

    def build(self):
        self.offsets = np.cumsum([0] + [len(f) for f in self.feats])
        self.F = np.concatenate(self.feats).astype(np.float32)
        self.Y = np.concatenate(self.labels)
        starts = np.repeat(self.offsets[:-1], [len(f) for f in self.feats])
        ends = np.repeat(self.offsets[1:] - 1, [len(f) for f in self.feats])
        self.win_idx = np.clip(np.arange(len(self.F))[:, None] + np.arange(-HALF, HALF + 1)[None, :],
                               starts[:, None], ends[:, None])
        # the AOP pads with the first frame at the start; at the end it simply waits for frames, so clipping
        # to the last frame only affects the final 9 frames of an utterance, which are post-speech noise.

    def windows(self, idx):
        return self.F[self.win_idx[idx]].reshape(len(idx), -1)


def build_set(rows, beds, fe, rng, copies):
    u = Utterances()
    for r, path in rows:
        clip = np.load(path)
        if r["kind"] == "pos":
            a, b = speech_span(clip)
            if b - a < 0.3 * 16000:                      # broken synthesis: no real phrase in it
                continue
        for _ in range(copies[r["kind"]]):
            pcm, lab, span = mix(clip, r["kind"], beds, rng)
            f = fe(pcm)
            n = min(len(f), len(lab))
            u.add(f[:n], lab[:n], r["kind"], span)
    u.build()
    return u


# ---------------------------------------------------------------- network
def fq_act(x):
    return x + (torch.round(x * 255) / 255 - x).detach()


def fq_w(w, per_row):
    s = (w.abs().amax(1, keepdim=True) if per_row else w.abs().max()).clamp_min(1e-8) / 127
    return w + (torch.round(w / s).clamp(-127, 127) * s - w).detach()


class Net(nn.Module):
    def __init__(self, lo, hi):
        super().__init__()
        self.register_buffer("lo", torch.tensor(np.tile(lo, FRAMES), dtype=torch.float32))
        self.register_buffer("hi", torch.tensor(np.tile(hi, FRAMES), dtype=torch.float32))
        self.lin = nn.ModuleList([nn.Linear(FRAMES * COEFFS, 32)] + [nn.Linear(32, 32) for _ in range(4)]
                                 + [nn.Linear(32, N_UNITS)])
        self.quant = False

    def forward(self, x):
        h = ((x - self.lo) / (self.hi - self.lo)).clamp(0, 1)
        for i, l in enumerate(self.lin):
            if self.quant:
                h = F.linear(fq_act(h), fq_w(l.weight, per_row=(i == 0)), l.bias)
            else:
                h = l(h)
            if i < len(self.lin) - 1:
                h = torch.sigmoid(h)
        return F.log_softmax(h, -1)


def train(net, u, steps, rng, lr=2e-3, quant=False, log=print, kw_frac=0.1, batch=1024):
    net.quant = quant
    opt = torch.optim.Adam(net.parameters(), lr=lr)
    sched = torch.optim.lr_scheduler.CosineAnnealingLR(opt, steps)
    kw = np.nonzero(u.Y >= 2)[0]
    rest = np.nonzero(u.Y < 2)[0]
    for step in range(steps):
        n_kw = int(round(batch * kw_frac))
        idx = np.concatenate([rng.choice(kw, n_kw), rng.choice(rest, batch - n_kw)])
        x = torch.from_numpy(u.windows(idx))
        y = torch.from_numpy(u.Y[idx])
        loss = F.nll_loss(net(x), y)
        opt.zero_grad()
        loss.backward()
        opt.step()
        sched.step()
        if step % 1000 == 0 or step == steps - 1:
            log(f"step {step} loss {loss.item():.3f}")
    # class frequencies in the training draws: kw_frac phrase frames spread over the parts, the rest by count
    pk = kw_frac / PARTS
    counts = np.bincount(u.Y[rest], minlength=2)[:2].astype(np.float64)
    prior = np.full(N_UNITS, pk)
    prior[:2] = (1 - kw_frac) * counts / counts.sum()
    return np.log(prior)


@torch.no_grad()
def realign(net, u):
    """Re-split each positive's phrase frames into the six parts by best monotonic path (each part >= 1 frame)."""
    net.quant = False
    changed = 0
    for k, kind in enumerate(u.kinds):
        if kind != "pos":
            continue
        a, b = u.offsets[k], u.offsets[k + 1]
        lab = u.Y[a:b]
        fr = np.nonzero(lab >= 2)[0]
        if len(fr) < PARTS:
            continue
        lp = net(torch.from_numpy(u.windows(np.arange(a, b)[fr]))).numpy()[:, 2:2 + PARTS]
        T = len(fr)
        m = max(1, T // (PARTS * 3))                 # each part keeps at least a third of an even share
        S = PARTS * m                                # expanded left-to-right states, m per part
        lps = np.repeat(lp, m, axis=1)               # (T, S)
        D = np.full((T, S), -np.inf)
        B = np.zeros((T, S), np.int64)
        D[0, 0] = lps[0, 0]
        loops = (np.arange(S) % m) == m - 1          # only a part's last state may repeat
        for t in range(1, T):
            stay = np.where(loops, D[t - 1], -np.inf)
            move = np.concatenate([[-np.inf], D[t - 1, :-1]])
            B[t] = (move > stay).astype(np.int64)
            D[t] = np.maximum(stay, move) + lps[t]
        q = S - 1
        if not np.isfinite(D[T - 1, q]):
            continue
        new = np.zeros(T, np.int64)
        for t in range(T - 1, -1, -1):
            new[t] = q // m + 2
            q -= B[t, q]
        changed += int((new != lab[fr]).sum())
        lab[fr] = new
    return changed


# ---------------------------------------------------------------- evaluation with the AOP's own decoder
def decode_scores(blob, pcms):
    b = V.Blob(blob)
    return np.array([V.run(b, p)[0] for p in pcms])


def stream_step_scores(blob, pcm):
    """(frame, score) of every decoder step on a long recording."""
    b = V.Blob(blob)
    feats = V.FrontEnd(b)(pcm)
    det = V.Detector(b)
    out = []
    for t, x in V.contexts(feats, b.dnn.n_in // feats.shape[1]):
        if t % (b.step_skip + 1):
            continue
        sc = det.step(b.dnn(x))
        if sc is not None:
            out.append((t, sc))
    return out


def evaluate(steps, spans, thr, refractory_frames=50):
    """Fires on a stream: a fire within a phrase (from its start to 1 s after its end) is a hit, any other a false
    alarm. Returns (phrases hit, false alarms)."""
    hit, fa, last = set(), 0, -10**9
    frames = [((a // HOP), (b + 16000) // HOP) for a, b in spans]
    for t, sc in steps:
        if sc > thr and t - last > refractory_frames:
            last = t
            k = next((i for i, (a, b) in enumerate(frames) if a <= t <= b), None)
            if k is None:
                fa += 1
            else:
                hit.add(k)
    return len(hit), fa


def count_fires(steps, thr, refractory_frames=50):
    n, last = 0, -10**9
    for t, sc in steps:
        if sc > thr and t - last > refractory_frames:
            n, last = n + 1, t
    return n


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("out")
    ap.add_argument("data", nargs="+")
    ap.add_argument("--steps", type=int, default=20000)
    ap.add_argument("--seed", type=int, default=7)
    ap.add_argument("--d", type=float, default=10.0, help="HMM mean duration per phrase state, in steps")
    ap.add_argument("--owner", action="append", default=[],
                    help="directory of the owner's own takes (record-voice.sh); every 4th take is held out")
    ap.add_argument("--owner-copies", type=int, default=30, help="noisy copies of each owner take in training")
    ap.add_argument("--kw-frac", type=float, default=0.1, help="share of phrase frames in each training batch")
    ap.add_argument("--drop-neg", default="aurora",
                    help="leave out negatives whose text contains this (they hold the phrase's own sounds, so their "
                         "frames would be labelled both ways)")
    a = ap.parse_args()
    os.makedirs(a.out, exist_ok=True)
    logf = open(os.path.join(a.out, "train.log"), "a")

    def log(*m):
        s = " ".join(str(x) for x in m)
        print(s, flush=True)
        logf.write(s + "\n")
        logf.flush()

    rng = np.random.default_rng(a.seed)
    torch.manual_seed(a.seed)
    torch.set_num_threads(10)
    rows = []
    for d in a.data:
        for line in open(os.path.join(d, "index.jsonl")):
            r = json.loads(line)
            if r["kind"] == "neg" and a.drop_neg and a.drop_neg.lower() in r["text"].lower():
                continue
            if r["kind"] in ("pos", "neg") and os.path.exists(os.path.join(d, r["file"])):
                rows.append((r, os.path.join(d, r["file"])))
    rng.shuffle(rows)
    pos = [x for x in rows if x[0]["kind"] == "pos"]
    neg = [x for x in rows if x[0]["kind"] == "neg"]
    n_tp, n_tn = max(60, len(pos) // 10), max(150, len(neg) // 10)
    test_pos, train_pos = pos[:n_tp], pos[n_tp:]
    test_neg, train_neg = neg[:n_tn], neg[n_tn:]
    log(f"clips: train {len(train_pos)} pos {len(train_neg)} neg, test {len(test_pos)} pos {len(test_neg)} neg")
    owner_train, owner_test = [], []
    for d in a.owner:
        for line in open(os.path.join(d, "index.jsonl")):
            r = json.loads(line)
            take = int(r["file"].split("-")[1].split(".")[0])
            (owner_test if take % 4 == 0 else owner_train).append((r, os.path.join(d, r["file"])))
    if a.owner:
        log(f"owner takes: train {len(owner_train)}, held out {len(owner_test)}")

    beds = load_noise()
    fe = V.FrontEnd(cblob.frontend_params())
    t0 = time.time()
    u = build_set(train_pos + train_neg, beds, fe, rng, {"pos": 3, "neg": 1})
    if owner_train:
        uo = build_set(owner_train, beds, fe, rng, {"pos": a.owner_copies, "neg": a.owner_copies // 3})
        for k in range(len(uo.kinds)):
            u.add(uo.feats[k], uo.labels[k], uo.kinds[k], uo.spans[k])
        u.build()
    log(f"train frames {len(u.F)} (built in {time.time() - t0:.0f}s), by unit {np.bincount(u.Y).tolist()}")
    lo = np.floor(np.percentile(u.F, 0.5, 0))
    hi = np.ceil(np.percentile(u.F, 99.5, 0))
    log("feature range lo", lo.tolist(), "hi", hi.tolist())

    net = Net(lo, hi)
    kf = a.kw_frac
    train(net, u, a.steps, rng, log=log, kw_frac=max(kf, 0.2))       # first pass: enough phrase frames to learn the parts
    log("realigned frames", realign(net, u))
    train(net, u, a.steps // 2, rng, lr=1e-3, log=log, kw_frac=kf)
    log("realigned frames", realign(net, u))
    log_prior = train(net, u, a.steps // 4, rng, lr=3e-4, quant=True, log=log, kw_frac=kf)

    # durations of the parts in steps, from the final alignment
    pos_k = [k for k in range(len(u.kinds)) if u.kinds[k] == "pos"]
    part_frames = [np.mean([np.sum(u.Y[u.offsets[k]:u.offsets[k + 1]] == p + 2) for k in pos_k]) for p in range(PARTS)]
    log("mean frames per part", np.round(part_frames, 1).tolist())

    layers = [(l.weight.detach().numpy().astype(np.float64), l.bias.detach().numpy().astype(np.float64))
              for l in net.lin]
    net_bytes = cblob.network(lo, hi, layers, log_prior)
    states = [(1, 1.001)] * 8 + [(p + 2, a.d) for p in range(PARTS)]
    hmm_bytes = cblob.hmm(states)

    # test material: held-out positives placed among held-out negatives in one continuous recording, decoded as the
    # AOP decodes it (a long-lived path in other speech can swallow a later phrase, so clips alone are not enough)
    trng = np.random.default_rng(a.seed + 1000)
    pieces = [("pos", p) for _, p in test_pos] + [("neg", p) for _, p in test_neg]
    order = trng.permutation(len(pieces))
    stream, spans, at = [], [], 0
    for i in order:
        kind, p = pieces[i]
        pcm, _, (s0, s1) = mix(np.load(p), kind, beds, trng)
        if kind == "pos":
            spans.append((at + s0, at + s1))
        stream.append(pcm)
        at += len(pcm)
    stream = np.concatenate(stream)
    hours = len(stream) / 16000 / 3600
    probe = cblob.pack(net_bytes, hmm_bytes, threshold=0.0)
    steps = stream_step_scores(probe, stream)
    report = {"stream_hours": hours, "positives": len(spans)}
    best = None
    for thr in np.arange(0.4, 4.0, 0.05):
        hit, fa = evaluate(steps, spans, thr)
        rec = hit / len(spans)
        report.setdefault("sweep", []).append([round(float(thr), 2), rec, fa])
        log(f"thr {thr:.2f}: recall {rec:.3f} ({hit}/{len(spans)}), false alarms {fa} in {hours:.2f} h")
        if fa == 0 and best is None:
            best = float(thr)
    thr = (best if best is not None else 3.0) + 0.1
    blob = cblob.pack(net_bytes, hmm_bytes, threshold=thr)
    report["threshold"] = thr
    report["recall_at_threshold"] = evaluate(steps, spans, thr)[0] / len(spans)
    open(os.path.join(a.out, "model.bin"), "wb").write(blob)
    torch.save({"state": net.state_dict(), "lo": lo, "hi": hi, "log_prior": log_prior}, os.path.join(a.out, "net.pt"))
    json.dump(report, open(os.path.join(a.out, "report.json"), "w"), indent=1)
    log(f"wrote {a.out}/model.bin: threshold {thr:.2f}, test recall {report['recall_at_threshold']:.3f}")
    if owner_test:
        bb = V.Blob(probe)
        for r, p in owner_test:
            x = np.load(p)
            pad = np.concatenate([np.tile(x[:6400], 3), x])          # the take's own quiet start as the lead-in pause
            log(f"owner held-out {r['kind']} {r['text']!r} ({r.get('style', '')}): score {V.run(bb, pad)[0]:.2f}")


if __name__ == "__main__":
    main()
