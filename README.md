# Aurora-AOP

Always-On Processor (AOP) integration research for the 14" MacBook Pro M2 Pro (T6020, `apple,j414s`)
on Aurora Silicon Linux (not Asahi). Goal: a Siri-style wake-word listener on the AOP (it listens while the main
processor sleeps), whose detections are an event any assistant can hook into. Target: Omarchy's native voice mode.
Starting or running an assistant is out of scope.

Start with [docs/status.md](docs/status.md): where everything stands, in one page.
The full write-up is [docs/aop-research.md](docs/aop-research.md) and
[docs/worklog.md](docs/worklog.md) is the running log of what was run and what it showed.

## Findings

* **The AOP stack already runs on Aurora**, with a low-power mic capture (`lpai`, hw:0,1) that Linux can read today (T1).
* **The firmware's voice trigger is an EPIC service of its own**, `aop-voicetrigger` on endpoint 0x28 (T2); Linux binds
  nothing to it yet. Driving it (its messages, a model) is the open research.
* **A stand-in listener works on the main CPU** (T3, `harness/aop-wake/`): openWakeWord `hey_jarvis` on `lpai`; a detection
  shows a "Heard" notification and runs `omarchy-hook wake-word` (scripts in `~/.config/omarchy/hooks/wake-word.d/`).
* Live status: https://jjrpf.com/AOP/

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
