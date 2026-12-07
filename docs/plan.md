# Plan: the wake word on the AOP, exactly like Siri (agreed 2026-12-05)

Status 2026-12-07:
- 1 is done (trace 135-vt3).
- 2a and 2b are done: armed at boot, detections reach the hook. 2b works through debugfs, not yet a proper driver
  interface.
- 2c (a second pass) is not done.
- 2d (sleep) is next.
- 3 is done for "Hey Aurora". A model of our own replaces Apple's at boot, and `tools/aop-wakeword` makes any phrase.

Owner's three chunks; the steps between them are filled in. Linux runs AOP firmware v240.2 (built Jun 30 2023), the
macOS 13.5 firmware, so **MacOS135** is the guest whose traces match Linux; **MacOSTest** (14.8.x) is the comparison.

## 1. Trace exactly how it works on macOS, via the Pi
- 1a. Prep (no reboot): DeepIdle's HV run scripts on the Pi (`core-node`, `~/deepidle`), adapted for AOP;
  `trace_aop.py` full payload dumps for `aop-voicetrigger` 0x28, `wakehint` 0x25, audio 0x27; a guest boot job that saves
  `ioreg` and CoreSpeech's `log stream`.
- 1b. Read the macOS volumes (`apfs-fuse`, read-only): voice-trigger kext, CoreSpeech, Hey Siri model assets and config.
- 1c. HV traces, MacOS135 first: boot to armed; "Hey Siri" x N (the owner speaks; an automated method later) and a
  control phrase; Siri off and on. Hey Siri is not set up on MacOS135 yet: the owner enrolls it on the first boot.
- 1d. Decode into `docs/voicetrigger-protocol.md`.

## 2. Get it working via "Hey Siri"
- 2a. Userspace prototype: a debug EPIC passthrough for 0x28 in `aop.rs`, replay the traced sequence; Apple's model loaded
  at runtime from the owner's macOS (testing only, never committed).
- 2b. A real `aop-voicetrigger` client in the driver: arm at boot, detection -> event to userspace.
- 2c. `aop-wake` waits for the AOP event, runs an open second pass on the buffered audio, then "Heard" + `omarchy-hook wake-word`.
- 2d. Sleep: armed in s2idle and S2R, the phrase wakes the Mac and fires the hook; power against Aurora-DeepIdle.
- 2e. T1 with speech, second-pass tuning.

## 3. Other phrases: one first, after finding out what Omarchy will use
- 3a. The phrase: asked DHH 2026-12-05 (no official code or wake word public yet); "Hey Omarchy" as the working candidate.
- 3b. The model format and the AOP's limits (size, layers, signing). If only Apple-signed models load, this stops here and
  the main-CPU stand-in carries other phrases.
- 3c. Train the phrase in that format (synthetic plus owner recordings), test false accepts and misses.
- 3d. Same hook, so whatever uses `wake-word` keeps working. A custom model replaces Apple's for good (owner).
