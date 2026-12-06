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
(the earlier "5x32 / 5x192" numbers came from a search summary; the page says five hidden layers of 32, 128 or 192 units).
* Two stages: small detector on the AOP, larger checker on the application processor.
* Implication: a Linux wake path needs (a) AOP firmware able to run a first-pass detector and raise an interrupt,
  (b) our own AP-side second pass. Apple's trained models are proprietary; an open wake-word model would have to be
  loaded onto the AOP stage, if the firmware allows it. Unverified.
