# aop-wake (T3): wake word on the AOP low-power mic -> "Heard" + wake-word hook
Stand-in for the AOP's own trigger (`aop-voicetrigger`, phase 3): a userspace openWakeWord detector on the main CPU reads
`lpai` (hw:0,1) and, on a detection, runs `aop-wake-action`: a "Heard" notification, then `omarchy-hook wake-word <score> <model>`.
Anything hooks in with an executable script in `~/.config/omarchy/hooks/wake-word.d/` (see `example.sample` there).
Starting an assistant is out of scope; Omarchy's native voice mode is the target.
- Install: `harness/aop-wake/install.sh` (uv venv in `~/.local/share/aop-wake`, user unit `aop-wake.service`), then
  `systemctl --user enable --now aop-wake`. Settings: `~/.config/aop-wake/env` (device, channel, gain, model, threshold,
  cooldown, action). Logs: `journalctl --user -u aop-wake -f` (scores above 0.2 are logged for tuning).
- Wake word: `hey_jarvis` (openWakeWord's bundled models: alexa, hey_jarvis, hey_marvin, hey_mycroft). A custom
  phrase ("Hey Omarchy") needs a trained model.
- Offline check: `sweep.py` (TTS phrases mixed into real lpai noise). Result 2026-12-05 in `data/aop-wake/`.
- Cost: about 5% of one core, and the main CPU wakes every 80 ms; the AOP path exists to remove that.
