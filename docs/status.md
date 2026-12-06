# Where the work stands (2026-12-05)

Goal: a Siri-style wake-word listener on the M2 Pro's Always-On Processor (AOP) under Aurora Silicon Linux (not Asahi),
whose detections any assistant can hook into (target: Omarchy's native voice mode; assistants themselves are out of
scope). Detail: `aop-research.md`, `worklog.md`,
live page https://jjrpf.com/AOP/ (data: `aop-status.json`).

## The short version
* **The AOP stack is already running on this machine.** `aop`, `snd_soc_aop` and the sensor drivers are loaded; ALSA card 0
  has a high-quality (`hpai`) and a low-power (`lpai`) capture PCM.
* **The firmware has a voice-trigger controller** (`AppleAOPVoiceTriggerController v240.2`, boot log). Linux does not talk to it.
  The driver sends `lpai` a config with `voice_trigger_channel: 1`; what that does is unknown.
* **The low-power mic works from Linux (T1, 2026-12-05).** `hw:0,1` opens beside PipeWire's `hpai`: S16_LE, 3 ch, 16 kHz only,
  real audio at about -75 dBFS in a quiet room, the same input as `hpai`. Channel 1 has a +224 offset. Speech not yet tested.
* **The firmware announces an `aop-voicetrigger` service** (T2, endpoint 0x28, channel 0x1000000e), plus `wakehint` (0x25),
  `cma` (0x2c) and `SPUApp` (0x20). The live driver binds none of the four.
* **A stand-in listener works on the main CPU (T3).** `aop-wake` (user service) reads `lpai`, runs openWakeWord
  `hey_jarvis` (about 5% of one core); a detection shows "Heard" and runs `omarchy-hook wake-word` (any assistant hooks in
  with a script in `~/.config/omarchy/hooks/wake-word.d/`). Spoken test pending.
* Overall about 25%, a hand-set guess.

## Next
* Plan: `plan.md`. 1c: the AOP detected "Hey Siri" 12 times in the macOS trace (135-vt3). 2a (replay from Linux) crashed the AOP on the first request: the trace showed fragments of the messages, not whole ones; rolled back. Next: re-trace with whole raw ring entries, then retry 2a.
* T1 again with speech (3 runs; needs the owner) for speech level and what channel 1 is.
* Owner: say "Hey Jarvis" to test aop-wake (scores in `journalctl --user -u aop-wake`).
* The default boot image keeps the T2 `aop.ko` (4 extra boot log lines); rollback in `harness/aop-services/README.md`.

**2026-12-06 17:45:** 2a v3 works: Linux arms the AOP's Hey Siri first pass (configure = EPIC COMMAND 0x22 with the en-US rtblob padded to 0xa000, start 0x23, state `runn`), armed at boot by aop-vt-arm.service; lpai held running (aop-vt-mic); triggers -> aop-vt-listen -> "Heard" + `omarchy-hook wake-word`. Waiting on the owner's voice test.
**2026-12-06 17:40:** proof boot OK: armed automatically at boot (runn). Ready for the owner's voice test.
**2026-12-06 18:16:** v4 works: the AOP detects "Hey Siri" under Linux ('lai ' set to runn after arming); aop-vt-listen -> "Heard" once per phrase. Ready for the owner's voice test.
