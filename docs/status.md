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
* Plan: `plan.md`. 1c: first voice-trigger trace done (run 135-vt3): the AOP detected "Hey Siri" 12 times; the 0x28 protocol (state, configure, start, trigger packets) is in `voicetrigger-protocol.md`. Open: how the model reaches the AOP, and why the Pi's TTS did not trigger. Next: 2a, replay configure + start from Linux.
* T1 again with speech (3 runs; needs the owner) for speech level and what channel 1 is.
* Owner: say "Hey Jarvis" to test aop-wake (scores in `journalctl --user -u aop-wake`).
* The default boot image keeps the T2 `aop.ko` (4 extra boot log lines); rollback in `harness/aop-services/README.md`.
