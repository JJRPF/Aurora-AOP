#!/usr/bin/env python3
"""Synthetic clips with Kokoro-82M (Apache-2.0 weights; its card: permissive or public-domain training audio).

  gen_kokoro.py OUT PHRASE --pos N --neg N [--workers 4] [--seed S] [--confusable X ...]

Writes OUT/w<k>/ with index.jsonl + 16 kHz int16 .npy clips, the format aopww's synth writes, so a project can
link the directories (`aopww link NAME tts OUT/w*`). The texts come from aopww.synth (phrase variants, near
misses, other wake words, word salad, sentences). Voices: Kokoro's 28 English voices, plus random two-voice blends
of the same accent for more speakers. Run with the kokoro venv and PYTHONPATH pointing at aop-wakeword.
"""
import argparse
import json
import multiprocessing as mp
import os
import random

import numpy as np

US = "af_heart af_alloy af_aoede af_bella af_jessica af_kore af_nicole af_nova af_river af_sarah af_sky " \
     "am_adam am_echo am_eric am_fenrir am_liam am_michael am_onyx am_puck am_santa".split()
GB = "bf_alice bf_emma bf_isabella bf_lily bm_daniel bm_fable bm_george bm_lewis".split()


def pick_voice(rnd):
    lang, pool = ("a", US) if rnd.random() < 0.7 else ("b", GB)
    if rnd.random() < 0.4:
        a, b = rnd.sample(pool, 2)
        return lang, f"{a},{b}"
    return lang, rnd.choice(pool)


def work(args):
    out, seed, jobs = args
    import torch
    from kokoro import KPipeline
    from scipy.signal import resample_poly
    torch.set_num_threads(2)
    os.makedirs(out, exist_ok=True)
    pipes = {"a": KPipeline(lang_code="a", repo_id="hexgrad/Kokoro-82M"),
             "b": KPipeline(lang_code="b", repo_id="hexgrad/Kokoro-82M")}
    rnd = random.Random(seed)
    idx = open(os.path.join(out, "index.jsonl"), "a")
    n = 0
    for i, (kind, text) in enumerate(jobs):
        lang, voice = pick_voice(rnd)
        speed = rnd.uniform(0.8, 1.25)
        try:
            parts = [r.audio.numpy() for r in pipes[lang](text, voice=voice, speed=speed) if r.audio is not None]
        except Exception as e:  # a text the phonemizer cannot handle: skip it
            print("skip", repr(text), e, flush=True)
            continue
        if not parts:
            continue
        y = resample_poly(np.concatenate(parts), 2, 3) * 32767.0      # 24 kHz -> 16 kHz
        fn = f"{kind}-{i:05d}.npy"
        np.save(os.path.join(out, fn), np.clip(y, -32768, 32767).astype(np.int16))
        idx.write(json.dumps({"file": fn, "kind": kind, "text": text, "voice": "kokoro-" + voice,
                              "speaker": None, "speed": round(speed, 3)}) + "\n")
        idx.flush()
        n += 1
    return n


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("out")
    ap.add_argument("phrase")
    ap.add_argument("--pos", type=int, default=3000)
    ap.add_argument("--neg", type=int, default=3000)
    ap.add_argument("--workers", type=int, default=4)
    ap.add_argument("--seed", type=int, default=11)
    ap.add_argument("--confusable", action="append", default=[])
    a = ap.parse_args()
    from aopww import synth
    rnd = random.Random(a.seed)
    keys = [w.lower() for w in a.phrase.split() if w.lower() not in ("hey", "hi", "ok", "okay")]
    lex = []
    lp = os.path.join(synth.HOME, "cache", "lexicon.json")
    if os.path.exists(lp):
        lex = [w for w in json.load(open(lp)) if len(w) > 2]
    pos = synth.variants(a.phrase)
    jobs = [("pos", rnd.choice(pos)) for _ in range(a.pos)]
    for _ in range(a.neg):
        r = rnd.random()
        if r < 0.45 and a.confusable:
            jobs.append(("neg", rnd.choice(a.confusable)))
        elif r < 0.6:
            jobs.append(("neg", rnd.choice(synth.OTHER_WAKE)))
        elif r < 0.8 and lex:
            jobs.append(("neg", synth.word_salad(rnd, lex, keys)))
        else:
            jobs.append(("neg", rnd.choice(synth.SENTENCES)))
    rnd.shuffle(jobs)
    chunks = [(os.path.join(a.out, f"w{k}"), rnd.randrange(1 << 30), jobs[k::a.workers]) for k in range(a.workers)]
    with mp.get_context("spawn").Pool(a.workers) as pool:
        print("generated", sum(pool.map(work, chunks)), "clips", flush=True)


if __name__ == "__main__":
    main()
