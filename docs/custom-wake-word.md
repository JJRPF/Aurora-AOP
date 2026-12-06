# Custom wake word on the AOP ("Hey Aurora") — chunk 3

Owner, 2026-12-06: "Hey Aurora" for now (no reply yet from DHH on Omarchy's official wake word).

## What the AOP runs (established)
- The AOP's first pass (AppleAOPVoiceTriggerEngineCorealis, "NDE") takes one model blob from the host at configure
  (EPIC COMMAND 0x22, buffer 0xa000). Apple's is `rtblob_1_0.bin` (CBLOBv1, 16176 B, en-US asset
  VoiceTriggerAssetsMac-en-US). Local only, never committed.
- **No signature or hash check on the AOP:** a blob with one weight byte flipped arms (`runn`); one with 4 KB of DNN
  weights zeroed arms and detects 0/3 TTS "Hey Siri", the original 4/3 (2026-12-06 18:30). The model can be swapped
  live: reset 0x24 (`runn` -> `cnfg`), configure, start 0x23 -> `runn`. No reboot needed.

## rtblob layout (CBLOBv1, partly decoded)
- 0x00 `CBLOBv1\n`, then u32 words: 2, 0x30, 0x60, 0xb0, 0xb0, 0x3df0, 0x3ea0, 0x84, 0x3f30, 0x60d0, 0x3e80, 0, 1, 0xe10
  (section offsets/sizes; 0x60d0 likely the engine's working memory, so the 0xa000 buffer).
- 0x30..0xb0: front-end and decoder parameters (floats seen: 0.97 pre-emphasis, 13 coefficients, 8000.0 Hz,
  100000.0, 250000.0, 1.0, 0.5, ...). To decode.
- 0xb0: `# DNNLb v1.00` network. Header: 1, size 0x3d00, 0x3b08, in 247 (= 13 x 19 frames), out 8, 11 layers, 19, 13,
  12. Layer table (type, dim, data offset, data size), data from 0x1a0:
  `3 247 0 0x7b8` (per-input scale/offset: normalisation) · `0xb 247` · `0xc 32 0x7c0 0x2084` (247->32, int8 + scales)
  · `3 32 0x2850 0x100` · `0xd 32` (activation) · 4 x `8 32 0x484` (32->32, int8 + scales) · `9 8 0x3b90 0x124` (32->8)
  · `3 8 0x3cc0 0x40`.
- 0x3ea0: keyword HMM (binary): 14 states, (output unit, float) pairs; units 1..7 used (0 = background?).
  The AP-side assets carry a bigger DNNLb (20 outputs) and a text HMM `hs 28 ...`, `gsm`, `sil30` of the same kind.
- AP-side configs (config_rt.txt etc.) are obfuscated ("Novauris sfile 2").

## Plan
1. Reproduce Apple's first pass offline, exactly: front end (from the blob parameters and the AOP firmware's code:
   no symbols, found from the `nde_process` / `DNNLb` string references), DNNLb layer math (quantisation,
   activations), HMM scoring. Check: it must fire on the audio where the AOP fires (TTS through the speakers, lpai
   captures) and not elsewhere.
2. Train "Hey Aurora": same topology (247 -> 32 -> 4 x 32 -> 8), own HMM. Data: Piper TTS, many voices and speeds,
   mixed with real lpai room noise; negatives from other speech. Owner recordings later would help.
3. Pack our own CBLOB (ours, can be committed), arm live (reset/configure/start), test with TTS, then the owner.
