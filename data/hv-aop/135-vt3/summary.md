# Trace 135-vt3 (2026-12-06 15:57-16:19)

- Guest macOS 13.5 (22G74) under Aura from the Pi, `hv/trace_aop_vt.py` (trace_aop.py + harness/hv-aop/trace_aop_vt.inc.py).
  Guest started 15:59:19; the owner logged in and turned on Hey Siri; Pi phrases (JLab over the Mac's mic) at 16:14:19-16:14:52
  and 16:17:54-16:18:26 (2 rounds: "Hey Siri" x3, "Hey, what time is it?"); reboot through the hypervisor at 16:18:58 (worked).
- Console 359790 lines, no tracer exceptions; 21 handler errors (EPICSubHeaderVer2 rename, now aliased).
- AOP syslog (17 lines): OSLog init, ALS VD6286 found, `VoiceTrig ready!! <AppleAOPVoiceTriggerController v240.2 built: Jun 30 2023>`,
  `===( AOP IS READY )===`, then 12 x `VoiceTrig 'Hey Siri' event #n`.
- Endpoint 0x28 ring: 13 requests, 26 messages from the AOP (14 replies, 12 triggers). Decoded in `docs/voicetrigger-protocol.md`.

| # | Time | Trigger ts (us) | Start sample | Length | Score (?) |
|---|---|---|---|---|---|
| 1 | 16:06:33 | 441713293 | 46880 | 0.52 s | 10047 |
| 2 | 16:06:40 | 449013293 | 163680 | 0.50 s | 9727 |
| 3 | 16:06:43 | 452563293 | 220480 | 0.49 s | 9567 |
| 4 | 16:06:47 | 456573293 | 284640 | 0.52 s | 10047 |
| 5 | 16:07:01 | 469733295 | 495200 | 0.56 s | 10687 |
| 6 | 16:10:10 | 658633607 | 3517600 | 0.54 s | 10362 |
| 7-12 | 16:10:13-16:11:50 | | | | |

Start samples count from when the engine started (16:06:30, 16 kHz): event 6 - event 1 = 3470720 samples = 216.9 s, the
wall-clock gap. Reproduce: `harness/hv-aop/epic-decode.py <dumps> 40` (raw dumps local: ~/Work/macos-re-work/traces/135-vt3/).
