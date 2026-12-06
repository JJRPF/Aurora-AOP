# aop-voicetrigger: how macOS drives it (1b static; 1c traced, see "Observed" below)

Sources, read locally and not redistributed: macOS 13.5 (22G74) `InstallAssistant.pkg` ->
`kernelcache.release.mac14j` (fileset; kext `com.apple.driver.AppleAOPVoiceTrigger`, built Jul 10 2023) and
`Firmware/AOP/aopfw-mac14jaop.im4p` (dated Jun 30 2023: **the AOP firmware Linux runs**, `VoiceTrig ready!!` build date).
Work files: `~/Work/macos-re-work/13.5/` (local only). Everything below is from strings and names; unverified until traced.

## Kernel side (AppleAOPVoiceTrigger.kext)
- `AppleAOPVoiceTriggerController` starts on the AOP's `aop-voicetrigger` service through `AppleAOPAudioService`
  (an `AppleSPUAppInterface` client: commands plus a `state` property, the same service shape `aop_audio` uses).
- **At start, with no userspace:** `_createConfiguration` builds a dictionary from a model **built into the kext**
  (`gNDEInitData`, description `builtin`), `_setConfiguration` sends it (`configure(bytes, len)` =
  `PerformCommand(kCommandConfigure, ...)`, then waits for `state == kStateConfigured`), and `_enableListening(true)`
  sends `PerformCommand(kCommandStart)` and waits for `kStateRunning`. `reset` = `kCommandReset`.
  So macOS arms the first pass at boot from the kernel alone. Boot arg `aopvt-load-config` affects this.
  **Contradicted by trace 135-vt3:** at boot macOS only polled the state (`redy`); it configured and started the
  engine 7 min later, when the owner turned on Hey Siri (see Observed).
- Userspace (via `AppleAOPVoiceTriggerUserClient`, entitlement `com.apple.private.aop-voicetrigger.user-access`) can
  replace the configuration (`CorealisRTModel`, `CorealisRTModelVersion`), enable or disable listening
  (`kControlVoiceTriggerEnable`) and read the last trigger (`method_GetVoiceTriggerData`, `TriggerData`).
- **Detection:** the service calls back with a packet; a `TriggerEvent` gives now, trigger time, sample time, trigger
  length in frames, whether the AP was woken, and a trigger-state blob, logged as "'Hey Siri' first pass trigger
  occurred". The kext then sends `Event::PhraseDetect` to its clients. Registry properties: `VTSupported`, `VTEnabled`,
  `VTConfigured`, `VTTriggerCount`, `VTLastTriggerTime`, `VTLastTriggerSampleTime`, `VTLastWakeReason`, `VTConfiguration`.

## Firmware side (aopfw-mac14jaop)
- `AppleAOPVoiceTriggerSPUService`, `AppleAOPVoiceTriggerController`, `AppleAOPVoiceTriggerEngineCorealis`.
- The engine is loaded from the host's buffer (`Initialize(buf, size)`) and runs `nde_process` on the mic samples
  (NDE: the Corealis detection engine), with `nde_reset`.
- Events: `kTriggerEarly`, `kTriggerFinal`, `kTriggerFinalV2`, `kTriggerTimeout`.

## What this means for the plan
- Step 2 (Hey Siri on Linux) needs no macOS userspace: send `configure` with the built-in model, then `start`, and
  listen for the trigger packet. The model comes from the owner's macOS kernelcache at runtime (testing only).
- Siri enrollment and speaker checks are on the host side (CoreSpeech); the AOP first pass should fire without them.
  The trace will show whether macOS disables listening when Siri is off.
- Step 3: the model is host-supplied (Corealis RT model), so a custom phrase is possible in principle if its format and
  limits can be met. To learn: the blob format, size limits, and whether it is signed.
- Linux already has the transport: `epic_call(service, subtype, bytes)` in `aop.rs`, used by `aop_audio.rs`.

## Observed: trace 135-vt3 (macOS 13.5 guest under Aura, 2026-12-06)
Raw ring dumps local only (`~/Work/macos-re-work/traces/135-vt3/`); decoded with `harness/hv-aop/epic-decode.py` and the
script in `data/hv-aop/135-vt3/summary.md`. Field names are ours; meanings marked (?) are inferred from one run.

Endpoint 0x28 is a plain AFK ring endpoint (Init, GetBuf -> DVA 0x1000004c000, InitTX 0x0+0x100, InitRX 0x100+0x100,
block size 0x40). Its messages are **not** EPIC-framed like the other services: every one starts with the service
channel `0x1000000e` (u32) and a u32 kind (0 = request / notification, 4 = reply).

| Offset | Request (AP -> AOP) | Reply (AOP -> AP, kind 4) | Trigger (AOP -> AP, kind 0) |
|---|---|---|---|
| 0x00 | channel 0x1000000e | channel | channel |
| 0x04 | kind 0 | kind 4 | kind 0 |
| 0x08 | 0 | 0 | u64 now (us, AOP clock) |
| 0x10 | u16 sequence | u16 sequence (echo) | u16 event number (1, 2, ...) |
| 0x12 | 0 | u48 AOP time (?) | u48 now again (?) |
| 0x18 | u32 0 | 0 | u64 trigger time (us) = syslog `ts` |
| 0x1c | u32 request: 1 = get state | u32 state, a FourCC stored LE: `redy`, `cnfg`, `runn` | |
| 0x20 | configure: u32 0x100 (8 B arg) | | u32 score-like value, 9567..11642 (?) |
| 0x28 | | | u32 start sample, u32 end sample (16 kHz) = syslog `st` |

Sequence seen:
1. Boot (15:59:28): the service announces itself (`aop-voic...`), then 4 x get state -> `redy`. Nothing else for 7 min.
2. Hey Siri turned on in the guest (16:06:28): get state `redy`; **configure** (40 B request, payload u32 0x100, reply all
   zero = OK) -> get state `cnfg` x3; a 28 B request with no request word (**start** (?)) answered by a 144 B reply
   (AOP addresses, a 0x28 length, 0x512f0; a status or buffer description (?)); get state -> `runn` x3.
3. Detections: 12 trigger packets 16:06:33-16:11:50, each matching an AOP syslog line
   `VoiceTrig 'Hey Siri' event #n st <start sample>, ts <trigger time>` and reported ~0.63 s after `ts`. Trigger length
   (end - start sample) 0.49-0.56 s. No request was sent by the AP afterwards (no ack).
- **No model went over the ring:** the configure request carries 8 bytes. The built-in model (`gNDEInitData`) must reach
  the AOP another way (shared memory or another service), or the firmware already has it. Unverified; next to find.
- The TTS phrases from the Pi (16:14, 16:18) produced no triggers, while the owner's voice did (see worklog).
