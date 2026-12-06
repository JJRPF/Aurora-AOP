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
