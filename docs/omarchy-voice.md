# Omarchy Voice

Source: one web-search pass on 2026-12-05 (search summaries, links were redirects; **not yet verified against the repos**).

* `omarchy-voice` ("OMA"): voice desktop assistant for Omarchy, a low-poly theme-coloured face, OpenAI Realtime backend,
  desktop actions (windows, apps, browser pages, coding tasks) behind a policy gate.
* Related, not the same: Superwhisper (default dictation on x86_64 Omarchy), Voxtype (alternative backend),
  Atticus (faster-whisper Hyprland overlay). Dictation is switched in Omarchy menu > Setup > Defaults > Dictation.
* To check: how it captures audio (PipeWire source?) and how it is triggered (hotkey vs wake word).
  If it reads a PipeWire source, an AOP-backed mic source plus a wake trigger is the integration point.
