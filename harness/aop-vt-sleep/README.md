# aop-vt-sleep: a detection wakes the Mac (patch 0006)

Question: can a voice-trigger detection end a system sleep, in s2idle and in deep, and what does the AOP need for it?

Found on 2026-12-07 (data/aop-sleep): in s2idle the AOP detects while Linux sleeps (4 of 5) but its reports wait for the
resume; in deep it hears nothing. Reading the driver and DeepIdle's sleep driver (kernel tree ~/Work/src/row-main):
- `aop.ko` treats both the same: in suspend_late it stops every AFK endpoint (`0xa4`) and sends the AP idle notice
  (RTKit SetAPPower). So the voice trigger's endpoint (0x28) is stopped in both: its reports queue.
- The AOP mailbox's receive IRQ is `IRQF_NO_SUSPEND` and the RTKit workqueue is not freezable: in s2idle a message the
  AOP sends is handled at once. Nothing in the AOP driver turns one into a wakeup event.
- J414s's PMGR wake mask (deep) already enables `AOP.OutboxNotEmpty` (26) and `AOP.CPUWakeupAP` (27).
- DeepIdle's sleep keeps DRAM up across a deep sleep only for the USB host's always-on side (`WAKE_SLP_DDR` bit 0);
  T6020 does not set `coproc_slp_ddr`, and `aop.ko` never asks. Hypothesis (unverified): the voice trigger reads our
  model from DRAM (it is configured with a DMA buffer), so in deep, with DRAM in self-refresh, it stalls.

Patch 0006 (`patches/0006-aop-voicetrigger-sleep-wake.patch`, on 0001+0003+0004+0005) adds
`/sys/kernel/debug/aop-voicetrigger/sleep` (root; read or write a number). 0, the default, is the stock behaviour.
| Bit | Effect |
|---|---|
| 1 | a new-detection report (0xc5, lag < 32000, score > 0) is a wakeup event of the AOP device (hard while sleeping: it ends s2idle) |
| 2 | the voice trigger's endpoint is not stopped for the sleep |
| 4 | a firmware (deep) sleep requests `WAKE_SLP_DDR` (through `apple_sleep_usb_slp_ddr`, the only lever a module has; a proper version is `coproc_slp_ddr` for T6020 in DeepIdle's tree) |
| 8 | the AP idle notice is not sent |

Module: `data/aop-vt-sleep/aop.ko.vt-sleep-v1` (sha256 103f958c...), built in row-main as README of 2a describes,
155 undefined symbols all in /proc/kallsyms. Installed with UKI fa9f3a67 (previous 346fd080). The module before it:
`data/aop-vt-sleep/aop.ko.installed-before-vt-sleep` (7b8ba0ff, 2a-v4).

Runs (each `OUTROOT=data/aop-vt-sleep VT_SLEEP=<bits> PLAYS="p2 p2 p2" harness/aop-sleep/run.sh 240 <mode>`):
1. s2idle, 1: does a stopped endpoint send anything? (expect: no wake, reports at resume)
2. s2idle, 3: endpoint kept running (expect: suspend exit 1-2 s after the first play)
3. deep, 3: the same in deep (DRAM down)
4. deep, 7: with SLP_DDR

Risks: the AOP firmware may crash with an endpoint running while told the AP is idle (DeepIdle saw a ring-writer crash
when the notice went alone): then sensors and the low-power mic are gone until a reboot. A deep sleep that does not
complete is reset by the S2R watchdog (WD2). Rollback: install `aop.ko.installed-before-vt-sleep`, depmod,
`stage-main-uki.sh rollback`.

## Results 2026-12-07 (data/aop-vt-sleep)
| Run | Mode, bits | Heard while asleep | Woke | AOP |
|---|---|---|---|---|
| 20261207-180357 | s2idle, 1 | 3 of 3 (1.25, 1.27, 1.25), delivered at the alarm | alarm (+180.8 s) | fine |
| 20261207-180810 | s2idle, 3 | none | alarm | **crashed** after the AP idle notice (data abort, `rtk_ep_work`) |
| 20261207-181452 | s2idle, 11 | 1st play (0.98) | **the detection, +2.3 s** | fine |
| 20261207-181612 | deep, 11 | none | alarm (+182.4 s) | fine |
| 20261207-182027 | deep, 15 | none | alarm (+181.9 s) | fine |
- s2idle: a detection wakes the Mac when the voice trigger's endpoint keeps running and the AP idle notice is not sent.
  With the notice, a running endpoint crashes the AOP.
- deep: the AOP hears nothing even with its endpoint running and SLP_DDR requested (whether the bit was honoured at the
  commit is not verified: the T6020 commit has no read of it, and a deep-once request clears it). The AOP survives
  and detects again after the wake. What the commit stops that the voice trigger needs (its clocks, a power word such
  as AUDIO_P or SOC_DPE, DRAM) is DeepIdle's sleep sequence, replayed from macOS; whether macOS hears "Hey Siri" in its
  own S2R is not known.
