# Hey Siri: An On-device DNN-powered Voice Trigger for Apple's Personal Assistant

* URL: https://machinelearning.apple.com/research/hey-siri
* Author: Apple Siri Team, Apple Machine Learning Research (2017)
* Accessed: 2026-12-05. Full text is Apple's; a private copy is kept in `docs/resources/local/` (gitignored, not published).

## Our notes (paraphrased, checked against the page text)
* The iPhone's AOP (its motion coprocessor, 6S and later) has access to the mic signal. A small share of the AOP runs
  a first detector with a small acoustic DNN; past a threshold it wakes the main processor, which runs a larger DNN.
* Input: mic samples at 16000/s, turned into spectrum frames of about 0.01 s; about 20 frames (0.2 s) go to the acoustic model.
* Networks have five hidden layers of equal size, 32, 128 or 192 units depending on memory and power limits.
  First AOP versions: first detector 5 layers x 32 units, second 5 x 192. Apple Watch uses a single pass.
  Two networks on iPhone: an initial detector (fewer units) and a secondary checker (more).
* The score is compared against a primary threshold and a lower one that does not normally trigger on its own.
* Not in the paper: anything about how a non-iOS OS can load a detector onto the AOP. That is our open question.
