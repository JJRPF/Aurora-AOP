# omarchy-voice-hook (T3, later)
Omarchy Voice (wombatoperator/omarchy-voice, MIT) has no wake word: it starts muted and is toggled by
Super+Shift+V, the bar widget, or `omarchy-voice listen toggle` on the running daemon. A wake daemon only has to run
that command. Plan: AOP trigger (or, as a stand-in, a userspace wake-word model on the lpai PCM) -> `omarchy-voice listen toggle`.
