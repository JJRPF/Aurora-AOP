# aop-voicetrigger: how macOS drives it (step 1b, static; 1c traces to confirm)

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
