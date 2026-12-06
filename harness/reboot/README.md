# reboot (unattended reboots for tests)
Modelled on Aurora-DeepIdle's post-boot hooks (`~/.config/omarchy/hooks/post-boot.d/deepidle-resume`, its `harness/reboot.sh`).
- `aop-resume`: Omarchy post-boot hook (install: copy to `~/.config/omarchy/hooks/post-boot.d/`). Armed by
  `~/.local/state/aurora-aop/resume` (repo dir, Claude session id). Waits for herdr to restore this conversation's pane,
  types `Boot resume: read ~/.local/state/aurora-aop/prompt.txt and follow it.`; if the pane is gone, starts
  `claude --resume <id>` in a new herdr workspace. Log: `~/.local/state/aurora-aop/resume.log`.
- `reboot.sh PROMPT [DELAY]`: copies the prompt, arms the hook, reboots after DELAY s (`sudo systemd-run ... systemctl reboot`).
  Refuses while DeepIdle's resume hook is armed (only one agent resumes per boot).
- The resumed session removes `~/.local/state/aurora-aop/resume` first thing, so a later reboot does not resume it by surprise.
- DeepIdle's hook was paused for this 2026-12-05 (`~/.local/state/deepidle/resume` renamed `resume.paused-for-aurora-aop`);
  restore it with `mv ~/.local/state/deepidle/resume.paused-for-aurora-aop ~/.local/state/deepidle/resume` when the AOP reboots are done.
