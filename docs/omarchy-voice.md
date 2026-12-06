# Omarchy Voice (out of scope since 2026-12-05)

The owner scoped assistants out: this project delivers the listener and a hook (`omarchy-hook wake-word`); Omarchy's
native voice mode is the target. wombatoperator/omarchy-voice was installed and removed the same evening (uninstall.sh --purge,
python-websockets removed, bindings.lua identical to before). Kept as a record.

Source: one web-search pass on 2026-12-05 (search summaries, links were redirects; **not yet verified against the repos**).

* `omarchy-voice` ("OMA"): voice desktop assistant for Omarchy, a low-poly theme-coloured face, OpenAI Realtime backend,
  desktop actions (windows, apps, browser pages, coding tasks) behind a policy gate.
* Related, not the same: Superwhisper (default dictation on x86_64 Omarchy), Voxtype (alternative backend),
  Atticus (faster-whisper Hyprland overlay). Dictation is switched in Omarchy menu > Setup > Defaults > Dictation.
* To check: how it captures audio (PipeWire source?) and how it is triggered (hotkey vs wake word).
  If it reads a PipeWire source, an AOP-backed mic source plus a wake trigger is the integration point.

## Verified and installed (2026-12-05)
* Repo read at 8ef9d60 (MIT); cloned to `~/Work/src/omarchy-voice`, installed with its `install.sh`: python-websockets (pacman),
  bar widget `voice.indicator` (placed with `omarchy bar put`), user service `omarchy-voice.service` (enabled),
  Super+Shift+V in `~/.config/hypr/bindings.lua` (backup `.bak-voice`). Not installed: the `omarchy voice` routes in /usr/bin.
* Captures from the PipeWire default source (`omarchy_asahi_mic`, i.e. `hpai`), OpenAI Realtime, toggle-only, no wake word.
  `omarchy-voice status --json` gives `status` (stopped, idle, listening, ...). While listening, room audio goes to OpenAI.
* `doctor`: everything passes except OPENAI_API_KEY (and one stale manifest route, `omarchy launch nautilus`).
* Omarchy's own voice mode is announced, not released (DHH on X, 2026-12-05: "Training Omarchy's upcoming voice mode").
