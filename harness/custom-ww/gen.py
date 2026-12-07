"""Synthetic speech for the "Hey Aurora" model: positives, near-miss negatives, plain sentences.
Writes 16 kHz mono int16 .npy clips plus a JSONL index with the phonemes and their sample spans (Piper alignments).
Usage: gen.py OUTDIR N_POS N_NEG [--seed S] [--text PHRASE]  (--text: N_POS clips of PHRASE only, kind 'probe')"""
import argparse, json, os, random, glob
import numpy as np
from scipy.signal import resample_poly
from piper_tts import PiperVoice, SynthesisConfig

ap = argparse.ArgumentParser(); ap.add_argument('out'); ap.add_argument('npos', type=int); ap.add_argument('nneg', type=int)
ap.add_argument('--seed', type=int, default=1); ap.add_argument('--text'); ap.add_argument('--voices', default=os.path.expanduser('~/Work/tools/piper-voices'))
a = ap.parse_args(); rnd = random.Random(a.seed); os.makedirs(a.out, exist_ok=True)

POS = ["Hey Aurora", "Hey, Aurora", "Hey Aurora!", "Hey Aurora.", "hey aurora", "Hey Aurora?"]
NEAR = ["Hey Laura", "Hey Dora", "Hey Nora", "Hey Rory", "Hey Siri", "Hey Cora", "Aurora", "Hey Ora", "Hey Andrea",
        "Hey Laurel", "Hurrah", "Hey Florida", "Hey Horror", "Hey Sarah", "Hey Alexa", "Hey Google", "Hey there",
        "Hey you", "Hey", "Aurora borealis", "Okay Aurora", "Hi Laura", "Hey Laurie", "a roar", "Hey, are you there?"]
SENT = ["The weather is nice today.", "Can you turn the lights off?", "I'll be there in ten minutes.",
        "Please open the terminal.", "What time is the meeting tomorrow?", "Let's grab some coffee later.",
        "The aurora was beautiful last night.", "Remember to buy milk and bread.", "How are you doing today?",
        "This laptop runs Linux now.", "Set a timer for five minutes.", "She said hello and walked away.",
        "Our flight leaves early in the morning.", "Do you want to watch a movie?", "The project is almost finished.",
        "He played the guitar all evening.", "Turn up the volume a little bit.", "We need more time for testing."]

voices = []
for f in sorted(glob.glob(os.path.join(a.voices, '*.onnx'))):
    v = PiperVoice.load(f); n = v.config.num_speakers; voices.append((os.path.basename(f)[:-5], v, n))

def synth(text):
    name, v, nspk = rnd.choice(voices)
    cfg = SynthesisConfig(speaker_id=rnd.randrange(nspk) if nspk > 1 else None,
                          length_scale=rnd.uniform(0.75, 1.35), noise_scale=rnd.uniform(0.4, 0.9),
                          noise_w_scale=rnd.uniform(0.5, 1.0))
    audio, phones = [], []; off = 0; sr = v.config.sample_rate
    for ch in v.synthesize(text, syn_config=cfg, include_alignments=True):
        x = ch.audio_int16_array.astype(np.float32); audio.append(x)
        if ch.phoneme_alignments:
            t = off
            for al in ch.phoneme_alignments:
                phones.append((al.phoneme, t, t + al.num_samples)); t += al.num_samples
        off += len(x)
    x = np.concatenate(audio); g = 16000 / sr
    y = resample_poly(x, 16000, sr) if sr != 16000 else x
    phones = [(p, int(s * g), int(e * g)) for p, s, e in phones]
    return name, cfg.speaker_id, cfg.length_scale, y.astype(np.int16), phones

idx = open(os.path.join(a.out, 'index.jsonl'), 'a')
jobs = [('probe', a.text) for _ in range(a.npos)] if a.text else \
       [('pos', rnd.choice(POS)) for _ in range(a.npos)] + \
       [('neg', rnd.choice(NEAR) if rnd.random() < 0.6 else rnd.choice(SENT)) for _ in range(a.nneg)]
for i, (kind, text) in enumerate(jobs):
    name, spk, ls, y, phones = synth(text)
    fn = f'{kind}-{a.seed}-{i:05d}.npy'; np.save(os.path.join(a.out, fn), y)
    idx.write(json.dumps({'file': fn, 'kind': kind, 'text': text, 'voice': name, 'speaker': spk, 'speed': round(ls, 3),
                          'phones': phones}) + '\n')
    if i % 200 == 0: print(i, kind, text, name, spk, len(y), flush=True)
