# Research write-up

## Question
## Background
## Method
## Results
## Open questions

## Findings so far (2026-12-05, unverified web summaries; confirm against asahilinux.org / kernel tree)
* The built-in PDM mics hang off the AOP, not a normal I2S/MCA codec path.
* Asahi's `apple_aop` plus `asahi-audio`/PipeWire reportedly gives M2 Pro mic capture; status of T6020 specifically unconfirmed.
* No Linux implementation of Apple's "Hey Siri" detector found. The wake-word model is Apple's proprietary stack.
  Open question: does the AOP firmware expose a voice-trigger endpoint over RTKit that Linux can enable,
  and can its output reach a userspace daemon without Apple's model? (Check macOS kernelcache symbols as in Aurora-DeepIdle.)

## Reference: Apple's "Hey Siri" paper
Notes and citation: [resources/hey-siri.md](resources/hey-siri.md). Verified against the page on 2026-12-05
(the page: first AOP versions used a 5-layer x 32-unit first detector and a 5-layer x 192-unit second detector).
* Two stages: small detector on the AOP, larger checker on the application processor.
* Implication: a Linux wake path needs (a) AOP firmware able to run a first-pass detector and raise an interrupt,
  (b) our own AP-side second pass. Apple's trained models are proprietary; an open wake-word model would have to be
  loaded onto the AOP stage, if the firmware allows it. Unverified.

## Findings from the machine and the driver source (2026-12-05)
Method: read-only checks on the running J414s (kernel 7.3.0-port+), the boot log, and the driver sources
(`data/aop-driver-survey/`, pinned in `harness/aop-driver-survey/README.md`). Nothing was loaded, written or rebooted.

1. **The AOP stack is already up on Aurora.** Modules `aop`, `snd_soc_aop` (ALSA card 0 `AppleJ414HPAI`), `aop_als`, `aop_las`
   are loaded; `2a6c00000.aop` has child devices `las`, `accel`, `gyro`, `als`, `als-temp`, `devmotion6`, `audio`.
2. **There are two capture PCMs.** Card 0 device 0 `hpai` "High-Quality Microphone" (in use by PipeWire's `omarchy_asahi_mic`
   chain) and device 1 `lpai` "Low-Power Microphone" (free). These match Apple's high- and low-power audio interfaces.
3. **The firmware has a voice-trigger controller.** The boot log (Nov 10 boot) carries
   `VoiceTrig ready!! <AppleAOPVoiceTriggerController v240.2 built: Jun 30 2023`, then `AOP IS READY`. So the AOP firmware
   side of "Hey Siri" exists and starts on Linux. (The current boot's journal no longer holds those lines.)
4. **The driver already half-wires it.** `aop_audio.rs` attaches `pdm0`, `hpai`, `lpai`, then sends `lpai` a channel config
   (device property 301): `channels_enabled=7, channels_supported=7, voice_trigger_channel=1, unk4=7`.
   The `voice_trigger_channel` field is in Asahi's own code; what the firmware does with it is **not known**.
5. **Linux ignores every other AOP service.** `register_service()` in `aop.rs` binds only `aop-audio`, `las`, `als`;
   any other announced EPIC service name is dropped without a log line. A voice-trigger service, if the firmware announces one,
   is invisible today. Patch `patches/0001-...` logs the names (T2, not compiled).
6. **Setup endpoint 0x20 is "the low-power microphone's" source-ring binding** (`SETUP_SOURCE_EP`, op `0x6b803ce492bd9547`),
   per the code comment: another hint that the lpai path is the always-on one.
7. **Assistants are out of scope** (owner, 2026-12-05): a detection runs `omarchy-hook wake-word`, which any assistant can use
   (target: Omarchy's native voice mode). The earlier Omarchy Voice survey is kept in `docs/omarchy-voice.md`.

## What is still unknown
* Whether the firmware's trigger controller runs a detector without a model loaded from the host, and where macOS loads the
  model from (not found in this survey; a macOS kernelcache/`corespeechd` check is the next lead, as DeepIdle did for PMP).
* What `voice_trigger_channel` selects and how a trigger event reaches the AP (an EPIC report? an interrupt? a PCM flag?).
* Whether an open wake-word model can run on the AOP at all; the fallback is a userspace detector on the lpai PCM.
* Whether `lpai` stays powered, and at what cost, in s2idle/S2R (ties into Aurora-DeepIdle).

## First tests, in order (none run yet)
| ID | What | Touches | Needs approval |
|---|---|---|---|
| T1 | Capture 5 s from `hw:0,1` (lpai), read format and level (`harness/lpai-capture`) | opens the AOP audio path (normal use) | yes, asked below |
| T2 | Log announced EPIC service names (`harness/aop-services`, patch) | rebuild and reload the `aop` module | yes |
| T3 | lpai PCM -> userspace wake word -> "Heard" + `omarchy-hook wake-word` | userspace only | running (2026-12-05) |
| T4 | Find the firmware trigger path (macOS side, `voice_trigger_channel`) | read-only research | no |
