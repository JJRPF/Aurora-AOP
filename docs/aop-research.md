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
https://machinelearning.apple.com/research/hey-siri (Apple Siri Team, 2017). Cited as a public reference; paraphrased, not copied.
Per a search summary of it (**re-read the page itself to confirm the numbers**):
* Two-pass design. A small first-pass DNN runs on the AOP over the mic stream (reported ~5 layers x 32 units)
  and wakes the application processor only past a threshold.
* A larger second-pass DNN (reported ~5 layers x 192 units) on the AP re-checks the audio before Siri starts.
* Implication for us: a Linux wake path needs (a) AOP firmware able to run a first-pass detector and raise an interrupt,
  (b) our own AP-side second pass. Apple's trained models are proprietary and not ours to extract; a different
  open wake-word model would have to be loaded onto, or replace, the AOP stage, if the firmware allows it. Unverified.
