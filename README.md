# Aurora-AOP

Always-On Processor (AOP) integration research for the 14" MacBook Pro M2 Pro (T6020, `apple,j414s`)
on Aurora Silicon Linux (not Asahi). Goal: a Siri-style wake-word listener on the AOP (it listens while the main
processor sleeps), whose detections are an event any assistant can hook into. Target: Omarchy's native voice mode.
Starting or running an assistant is out of scope.

Start with [docs/status.md](docs/status.md): where everything stands, in one page.
The full write-up is [docs/aop-research.md](docs/aop-research.md) and
[docs/worklog.md](docs/worklog.md) is the running log of what was run and what it showed.

## Findings

* **The AOP runs our own wake word under Linux.** "Hey Aurora" is armed at boot; a detection shows "Heard" and runs
  `omarchy-hook wake-word` (scripts in `~/.config/omarchy/hooks/wake-word.d/`). The main CPU does nothing until then.
* **Any phrase:** `aopww build "<phrase>" --install` ([tools/aop-wakeword](tools/aop-wakeword/README.md)) makes and
  installs a model; `aopww record` adds the owner's voice.
* **How:** the firmware's voice trigger is the EPIC service `aop-voicetrigger` (endpoint 0x28). Linux configures it
  with a model, starts it, and powers the `'lai '` input, as macOS does ([protocol](docs/voicetrigger-protocol.md)).
  The engine takes any CBLOB model ([format](docs/custom-wake-word.md)).
* Live status: https://jjrpf.com/AOP/

## Layout

| Path | What |
|---|---|
| `docs/` | `status.md` (one page), `aop-research.md` (full write-up), `worklog.md` (dated log), plus topic notes |
| `data/<experiment>/` | Raw measurements, one directory per experiment |
| `harness/<experiment>/` | Scripts that produced the data, same names as `data/` |
| `patches/` | Kernel patches (`git format-patch` output) |
| `dts/` | Device tree changes |
| `tools/aop-wakeword/` | `aopww`, the wake-word tool, and the scripts and services it installs |

## Workflow

Push straight to `main`. No branches or PRs; there is no fixed divide between tasks.
See [AGENTS.md](AGENTS.md).

## License

As [Aurora-DeepIdle](https://github.com/JJRPF/Aurora-DeepIdle):

- **Kernel changes** (`patches/`, and the driver on the kernel branch) are under the kernel's license, GPL-2.0.
- **DTS files** (`dts/`), when there are any, are `GPL-2.0+ OR MIT`, as their SPDX lines will say.
- **Tools and harness scripts** (`tools/`, `harness/`, `packaging/`) are MIT ([LICENSE](LICENSE)); the files in
  `tools/aop-wakeword` carry `SPDX-License-Identifier: MIT`.

Recordings, captures, Apple's models and firmware, and decompiler output are not part of the repository and are
under none of these licenses.
