# Where the work stands (2026-12-05)

Goal: use the M2 Pro's Always-On Processor (AOP) as the native voice-trigger path on Aurora Silicon Linux
(not Asahi), for Omarchy Voice and other assistants. Detail: `aop-research.md`, `omarchy-voice.md`, `worklog.md`,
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
* **Wake word works on the main CPU (T3, stand-in).** `aop-wake` (user service) reads `lpai`, runs openWakeWord
  `hey_jarvis` (about 5% of one core) and turns on omarchy-voice (installed: widget, service, Super+Shift+V), the stand-in
  until Omarchy's official voice mode ships. omarchy-voice still needs an OpenAI API key; spoken test pending.
* Overall about 25%, a hand-set guess.

## Next
* T4: the `aop-voicetrigger` message set (macOS side: AppleAOPVoiceTrigger), before Linux talks to it.
* T1 again with speech (3 runs; needs the owner) for speech level and what channel 1 is.
* Owner: OpenAI API key for omarchy-voice; say "Hey Jarvis" to test aop-wake (scores in `journalctl --user -u aop-wake`).
* The default boot image keeps the T2 `aop.ko` (4 extra boot log lines); rollback in `harness/aop-services/README.md`.
