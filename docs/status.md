# Where the work stands (2026-12-07)

Goal: a Siri-style wake-word listener on the M2 Pro's Always-On Processor (AOP) under Aurora Silicon Linux (not Asahi),
whose detections any assistant can hook into (target: Omarchy's native voice mode; assistants themselves are out of
scope). Detail: `aop-research.md`, `custom-wake-word.md`, `worklog.md`; live page https://jjrpf.com/AOP/ (data:
`aop-status.json`).

## The short version
* **The AOP runs our own wake word under Linux.** "Hey Aurora" (run 4, threshold 0.90) is armed at every boot by
  `aop-vt-arm.service`. A detection shows "Heard" and runs `omarchy-hook wake-word <score> <phrase>`. The main CPU does
  nothing until the AOP reports.
* **How the trigger is driven** (patches 0003-0005 to `aop.ko`):
  - configure: EPIC COMMAND 0x22, with the model in a 0xa000 DMA buffer;
  - start: 0x23;
  - `'lai '` to `runn` on the audio service;
  - reset: 0x24, which swaps models live.
  - Traced from macOS 13.5 (run 135-vt3); details in `voicetrigger-protocol.md`.
* **The engine takes any model in its CBLOB format**, with no signature check. The format and what the engine computes
  are decoded, and a clean-room offline copy matches the chip's scores (`custom-wake-word.md`).
* **`aopww` (tools/aop-wakeword) makes a wake word from any phrase** and installs it:
  - it finds the near misses by sound, synthesises takes, records the owner's voice, trains, and tests with the
    offline decoder;
  - it prints JSON for agents.
  - "Hey Omarchy", from the bare phrase: 33 min to build; recall 0.74 on the test stream; on the AOP 4/6 synthetic
    takes, 0/6 near misses.
* **Hey Aurora results:**
  - run 4 (owner's voice in training): recall 0.81 on the test stream at 28 false alarms per hour, all of them near
    misses ("Hey Ora", "Hey Rory");
  - owner: "pretty good";
  - self-test through the speakers: 2/6, with 0/6 near misses.
* Overall about 78%, a hand-set guess.

## Next
* **Sleep (tested 2026-12-07):**
  - s2idle: the AOP keeps listening (4 of 5 detected while suspended), but its reports only reach Linux at resume.
    Next: make a report a wake source in `aop.ko`.
  - deep (lid close): the AOP hears nothing. Next: find out why.
  - Then the power cost, against Aurora-DeepIdle.
* **Better recall for the owner:** more takes in the styles that miss (quick, casual): `aopww record hey-aurora`, then
  `aopww build hey-aurora --install`.
* **Optional:** a second pass on the main CPU over the buffered audio, to cut the near-miss false alarms.
* **Driver:** a proper interface in `aop.ko` instead of debugfs.

## Where things are
* The tool and the scripts on the machine: `tools/aop-wakeword/` (README there).
* Research scripts and the runs behind them: `harness/custom-ww/` (engine, packer, trainer, decompilation script).
* Apple's model and the decompiler output stay local (`~/Work`) and are never committed. Neither are the owner's
  recordings.
