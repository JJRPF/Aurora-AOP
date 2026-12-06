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
* **The live driver drops every AOP service except its seven known names** (audio, las, als, accel, gyro, devmotion6,
  als-temp) without a log line, so a trigger service would be invisible.
* **Omarchy Voice has no wake word**; `omarchy-voice listen toggle` is the hook.
* Overall about 15%, a hand-set guess.

## Next
* T1 again with speech (3 runs) for speech level and what channel 1 is.
* T2 service log: patch rebased on `~/Work/src/linux-port`, applies, not compiled. Needs the `aop` module reloaded; the
  driver keeps the AOP down until reboot if its shutdown is not acknowledged, so it is planned with a reboot.
* T3: `lpai` to a userspace wake word to `omarchy-voice listen toggle` (unblocked).
* T4: find the trigger interface on the macOS side.
