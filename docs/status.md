# Where the work stands (2026-12-05)

Goal: use the M2 Pro's Always-On Processor (AOP) as the native voice-trigger path on Aurora Silicon Linux
(not Asahi), for Omarchy Voice and other assistants. Detail: `aop-research.md`, `omarchy-voice.md`, `worklog.md`,
live page https://jjrpf.com/AOP/ (data: `aop-status.json`).

## The short version
* **The AOP stack is already running on this machine.** `aop`, `snd_soc_aop` and the sensor drivers are loaded; ALSA card 0
  has a high-quality (`hpai`) and a low-power (`lpai`) capture PCM.
* **The firmware has a voice-trigger controller** (`AppleAOPVoiceTriggerController v240.2`, boot log). Linux does not talk to it.
  The driver sends `lpai` a config with `voice_trigger_channel: 1`; what that does is unknown.
* **Linux drops every AOP service except audio, `las` and `als`** without a log line, so a trigger service would be invisible.
* **Omarchy Voice has no wake word**; `omarchy-voice listen toggle` is the hook.
* Overall about 10%, a hand-set guess. Nothing past the survey has run.

## Next
* T1 capture from `lpai` and T2 service log: written, waiting for approval (`harness/`, `patches/`).
* T4: find the trigger interface on the macOS side.
