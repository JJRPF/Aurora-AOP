# Work log

Running log of what was run on the machine and what it showed. Times are local.

## 2026-12-05 20:20
- Scaffolded repo from Aurora-Research-Template; first web research pass (unverified).

## 2026-12-05 21:00 AOP survey and first tests prepared
- Read-only checks on the running J414s (kernel 7.3.0-port+): `aop`, `snd_soc_aop`, `aop_als`, `aop_las` loaded; ALSA card 0 `AppleJ414HPAI` has capture PCMs `hpai` and `lpai`; `hpai` busy (PipeWire `omarchy_asahi_mic`), `lpai` free.
- Boot log of the Nov 10 boot: `VoiceTrig ready!! <AppleAOPVoiceTriggerController v240.2 built: Jun 30 2023`, `AOP IS READY`. The current boot's journal no longer has those lines.
- Driver survey (`data/aop-driver-survey/`, pinned in `harness/aop-driver-survey/README.md`): `aop_audio.rs` sets `lpai` channel config with `voice_trigger_channel: 1`; `aop.rs register_service()` binds only `aop-audio`, `las`, `als`. Source tree is omacom/linux-aurora integration/aurora, not proven identical to the loaded modules.
- Omarchy Voice survey (`data/omarchy-voice-survey/`): wombatoperator/omarchy-voice, MIT, no wake word, `omarchy-voice listen toggle` is the hook.
- Apple's Hey Siri paper read against the page (notes in `docs/resources/hey-siri.md`).
- Written, **not run**: T1 `harness/lpai-capture/run.sh` (opens the AOP audio path), T2 `patches/0001-aop-log-unhandled-epic-services.patch` (not compiled; needs module rebuild and reload). Both wait for the owner's go-ahead.
- Page: jjrpf.com/AOP (PR JJRPF/jjrpf.com#13), data from `docs/aop-status.json`.
