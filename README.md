# Aurora-AOP

Always-On Processor (AOP) integration research for the 14" MacBook Pro M2 Pro (T6020, `apple,j414s`)
on Aurora Silicon Linux (not Asahi). Goal: the native Siri-style wake path through the AOP for Omarchy Voice
and other OS voice assistants.

Start with [docs/status.md](docs/status.md): where everything stands, in one page.
The full write-up is [docs/aop-research.md](docs/aop-research.md) and
[docs/worklog.md](docs/worklog.md) is the running log of what was run and what it showed.

## Findings

* **The AOP stack already runs on Aurora.** `aop`, `snd_soc_aop` and the sensor drivers are loaded on the J414s, with two
  capture PCMs: `hpai` (in use by PipeWire) and `lpai`, the low-power microphone.
* **The firmware has a voice-trigger controller.** The boot log shows `AppleAOPVoiceTriggerController v240.2`; the driver sends
  `lpai` a config with `voice_trigger_channel: 1`. What it does is not known.
* **Linux drops every other AOP service** without logging. A patch to list them is written, not compiled (`patches/`).
* **Omarchy Voice needs only a toggle**: `omarchy-voice listen toggle`; it has no wake word.
* Nothing past the read-only survey has been run. Live status: https://jjrpf.com/AOP/

## Layout

| Path | What |
|---|---|
| `docs/` | `status.md` (one page), `aop-research.md` (full write-up), `worklog.md` (dated log), plus topic notes |
| `data/<experiment>/` | Raw measurements, one directory per experiment |
| `harness/<experiment>/` | Scripts that produced the data, same names as `data/` |
| `patches/` | Kernel patches (`git format-patch` output) |
| `dts/` | Device tree changes |
| `tools/` | Helpers and agent prompts |

## Workflow

Push straight to `main`. No branches or PRs; there is no fixed divide between tasks.
See [AGENTS.md](AGENTS.md).
