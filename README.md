# Aurora-AOP

Always-On Processor (AOP) integration research for the 14" MacBook Pro M2 Pro (T6020, `apple,j414s`)
on Aurora Silicon Linux (not Asahi). Goal: the native Siri-style wake path through the AOP for Omarchy Voice
and other OS voice assistants.

Start with [docs/status.md](docs/status.md): where everything stands, in one page.
The full write-up is [docs/aop-research.md](docs/aop-research.md) and
[docs/worklog.md](docs/worklog.md) is the running log of what was run and what it showed.

## Findings

* **Finding, with the number.** One or two sentences, then where the data lives (`data/<name>/`).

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
