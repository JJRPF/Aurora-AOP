# Custom wake word on the AOP ("Hey Aurora") — chunk 3

Owner, 2026-12-06: "Hey Aurora" for now (no reply yet from DHH on Omarchy's official wake word).

## What the AOP runs (established)
- The AOP's first pass (AppleAOPVoiceTriggerEngineCorealis, "NDE") takes one model blob from the host at configure
  (EPIC COMMAND 0x22, buffer 0xa000). Apple's is `rtblob_1_0.bin` (CBLOBv1, 16176 B, en-US asset
  VoiceTriggerAssetsMac-en-US). Local only, never committed.
- **No signature or hash check on the AOP:** a blob with one weight byte flipped arms (`runn`); one with 4 KB of DNN
  weights zeroed arms and detects 0/3 TTS "Hey Siri", the original 4/3 (2026-12-06 18:30). The model can be swapped
  live: reset 0x24 (`runn` -> `cnfg`), configure, start 0x23 -> `runn`. No reboot needed.

## The model format and what the AOP computes (decoded 2026-12-06)
Worked out from the AOP firmware (Ghidra, local only) and checked offline: `harness/custom-ww/vtengine.py` is a
clean-room model written from this description, not from the decompiled code. With Apple's model it fires on 30/30
Piper "Hey Siri" clips (median score 2.51, threshold 0.977) and 1/30 "Hey Aurora" clips (median -0.09).

**Header** (u32 words after `CBLOBv1\n`): 2, then section offsets: decoder block (0x30), front-end block (0x60),
optional cepstral-mean block (0xb0, empty here: start == next start), network offset 0xb0 and size, HMM offset and
size, work-area offset and size (the engine zeroes it and allocates from it: so the blob is padded to 0xa000),
then 0x3e80 and 0 (unused for a header this short; a longer one carries an `Aldr` tag and a CRC).

**Decoder block** (12 u32/f32): sample rate 16000 · keyword model index 0 · filler model index 1 · background time
constant 3600 s · 0 · **step skip 6** · early state 12 · **threshold 0.977** · early threshold 1.096 ·
refractory 0.5 s · flags (0 = score is length-normalised).

**Front end** (0x44 bytes): hop 100000 and window 250000 in 100 ns units (160 and 400 samples) · pre-emphasis 0.97 ·
flag bytes (remove frame mean, Hamming, DCT on, power spectrum) · 13 mel filters · 0 to 8000 Hz · 1.0 · 0 ·
12 cepstra + c0 · lifter 22 · 0 · 0 · 1.0 (floor = 0 x 1.0) · 0 · 2 · 2. Per frame:
y[i] = s[i+1] - 0.97 s[i] over 401 samples; subtract the mean; Hamming; 512-point FFT; |X|^2 + 1; 13 triangular
mel filters (edges at f / 8000 x 257 bins, rounded to the nearest bin); natural log; orthonormal DCT-II
(c0 weight 1.00015, others lifted 1 + 11 sin(pi i / 22)); c0 moved last: 13 values, 100 frames/s.

**Context**: 19 frames centred on the frame (9 each side; the first frame repeated at the start), oldest first.

**Network** `# DNNLb v1.00\n\n\n`: 1, data size, 0x3b08 (feature flags, must not hit 0x1180e1), inputs 247,
outputs 8, 11 layers, 19, 13, name length + name, then a 16-byte table per layer (type, output size, data offset,
data size; offsets 16-aligned), then the data. Layer types:
- 3: per-unit (x + a) x b, (a, b) float pairs. 0xb: clamp to [0, 1]. 0xd: logistic.
- 0xc: affine. Input quantised to u8 = round-half-even(255 x); int8 weights, one row per output padded to a
  multiple of 16; int32 biases; one float s: y = (s / 255) x (sum q w + bias).
- 8: the same affine, then logistic. 9: the same affine, then log-softmax.
Apple's stack: 3 (min-max to [0,1], e.g. c1: (x + 33) / 50) · 0xb · 0xc 247->32 · 3 · 0xd · 4 x 8 (32->32) · 9 (32->8)
· 3 (unit 0 x 0, others + 2.818 (silence) or + 3.804: log p - log prior, priors flat).

**Units**: 0 = reference, always 0. 1 = silence (2.8 in a pause). 2..7 = the six parts of "Hey Siri" in order (3.8 at
their peak).

**HMM** (u32 count, then per model: u32 n, n x (u32 unit, f32 mean duration d)): keyword = 8 x (unit 1, d 1.001)
(a pause, about 8 steps) then units 2..7 with d 9.7..13.4; filler = (unit 0). Each state stays with probability
1 - 1/d. A background state 0 (filler unit, stays with 1 - 1/(100 x 3600)) feeds state 1.
**Every 7th frame** (skip 6) the network runs on the context and one Viterbi step runs; all scores are then made
relative to the background (entering the keyword costs 0). The score of the path that has left the last state,
divided by its length in steps, is compared with 0.977; above it (and outside 0.5 s after the last one) it fires,
reporting the start, length and the score.

## Status (2026-12-07)
Done, in the order planned:
1. **Offline engine.** `harness/custom-ww/vtengine.py` runs Apple's first pass offline and matches the AOP's scores on
   the same audio.
2. **"Hey Aurora" trained** (`harness/custom-ww/train.py`, runs 1-4). Run 4 adds the owner's 30 takes.
3. **Packed, armed and tested.** Packed with our own CBLOB (`cblob.py`), armed live, and tested with TTS through the
   speakers, then by the owner.

The same pipeline is now a tool for any phrase: `tools/aop-wakeword` (`aopww`, see its README). Compared with the
research scripts, it:
- finds the near misses automatically, by phoneme edit distance over a word list;
- records the owner with checked takes and a room-noise bed;
- picks the threshold from a false-alarm budget per hour;
- installs to `/var/lib/aurora-aop/active.bin`, which `aop-vt-arm` arms at boot.
