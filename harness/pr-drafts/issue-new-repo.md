Repo: aurora-silicon/agent-guidelines (owners: repository requests)
Title: New repository: aurora-silicon/aop-wakeword (wake word on the AOP)

**Goal:** a home for the userspace of the AOP voice trigger, so alarm-aurora can package it like kbd-light and camera-denoise. The kernel side is aurora-silicon/linux PR #NNNN (`/dev/aop-voicetrigger`).

**What it holds:** a session listener that gives the AOP a wake-word model and runs the wake-word hook on detections (standard-library Python; an optional second check re-scores each detection on the CPU from the low-power microphone, only where that capture is shown), and `aopww`, which trains a model for any phrase. MIT, laid out like kbd-light (AGENTS.md/CLAUDE.md pointing at the rulebook, `make check`). The code is public now at https://github.com/JJRPF/aop-wakeword (signed-off commits: the code, then fixes from three rounds of independent review), so it can be read before deciding. The alarm-aurora packaging PR follows once the repo exists.

**Ask:** create `aurora-silicon/aop-wakeword` (empty, default branch `main`; I push the history as it is) or accept a transfer of JJRPF/aop-wakeword into the org, and give Justin Pfister (@JJRPF) push for `feat/` branches. Or say where it should live instead.

**Naming, your choice:** the package is `aurora-aop-wakeword` either way. For the command, either keep `aopww` as it is, or name it `aurora-aopww` (as `aurora-bless` does) with `aopww` kept as an alias. Either is a small change before packaging; I will follow whichever you prefer.
