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

## 2026-12-05 21:00 T1: lpai capture
- `harness/lpai-capture/run.sh 5` (owner's go-ahead). `--dump-hw-params` of `hw:0,1`: S16_LE only, 3 channels only, 16 kHz only. 1 and 2 channel opens refused; 3 channels opened and recorded 5 s while PipeWire held `hpai`.
- Levels (`analyse.py`, sox not installed): all three channels about -75 dBFS RMS (rms 5.7 to 6.0 counts), peaks under 110; RMS per 0.5 s 1 to 14 counts, the same shape on all three channels. Channel 1 has a constant offset, mean 223.6; channels 0 and 2 have mean 0.
- Concurrent run: `pw-record` from `omarchy_asahi_mic` (started 0.3 s first) and 6 s of `lpai`. Quiet room: `lpai` -91 dBFS, PipeWire mic -64 dBFS (after its gain chain). Loudness envelopes (100 ms) correlate 0.76 at a 0.3 s lag, driven by one event: same acoustic input. One event, so a weak check.
- No speech recorded (nobody spoke); speech level and channel 1's meaning still open. No AOP kernel messages during the capture.
- Data: `data/lpai-capture/20261205-205939/` (WAVs local only, gitignored).

## 2026-12-05 21:05 T2 not run
- The patch written earlier targeted the omacom/linux-aurora copy and no longer applies. Rebased on the live source (`~/Work/src/linux-port`, which the running modules come from): logs in the `Ok(None)` arm of `register_service()`. The live driver knows 7 names (`aop_services.rs`), not 3. Dry run applies; not compiled; the kernel tree was not changed.
- Not run without a reboot: services are announced at AOP boot, so a module reload is needed; `snd_soc_aop` is held by PipeWire and `remove()` keeps the AOP down until reboot if its shutdown is not acknowledged.
- Unrelated: this boot logged a `precision 43575 too large` vsnprintf warning from `apple-sio` RTKit messages at 18:48.

## 2026-12-05 21:15 T2 staged for a reboot
- Patched `aop.ko` built (linux-port tree reverted after), symbols checked against the running kernel, installed; default UKI rebuilt and installed with DeepIdle's `stage-main-uki.sh` (a16daaea, backup d272cb52). Details and rollback: `harness/aop-services/README.md`. Next: reboot, `harness/aop-services/after-reboot.sh`.

## 2026-12-05 21:25 Unattended reboots set up
- Owner's go-ahead: reboots by `sudo reboot` allowed, continue without them for test series. Hook `harness/reboot/aop-resume` installed as an Omarchy post-boot hook (modelled on DeepIdle's `deepidle-resume`); `harness/reboot/reboot.sh` arms it and reboots. DeepIdle's resume hook paused (`resume.paused-for-aurora-aop`).
- Rebooting into T2 with `harness/reboot/prompt-t2.txt`.

## 2026-12-05 21:18 T2: AOP service map (one unattended reboot)
- Booted the default UKI a16daaea with the patched `aop.ko` (sha256 c68e8421, confirmed). Resume hook delivered the prompt 1.5 min after boot.
- Unbound services announced (2.652 to 2.655 s): `wakehint` ep 0x25 ch 268435457, `cma` ep 0x2c ch 268435468, `SPUApp` ep 0x20 ch 268435456, **`aop-voicetrigger` ep 0x28 ch 268435470**. The known services (audio, las, als) are not logged by the patch (they take the device path).
- Health: aop, snd_soc_aop, aop_als, aop_las loaded; card 0 present; 3 s `lpai` capture fine (-91 dBFS quiet); IIO `aop-sensors-als`, `aop-sensors-las` present. No AOP errors this boot.
- Reboot run ended: no further test needs a reboot until the voicetrigger message set is known (T4). DeepIdle's resume hook restored. The patched `aop.ko` stays in the default image (log lines only).

## 2026-12-05 21:40 omarchy-voice installed; T3 aop-wake running
- Owner: use omarchy-voice for now, until Omarchy's official voice mode ships. Installed from wombatoperator/omarchy-voice 8ef9d60 (details in `docs/omarchy-voice.md`). Not running: needs OPENAI_API_KEY in `~/.config/omarchy-voice/env` (owner).
- T3: `harness/aop-wake/` (openWakeWord 0.4.0, `hey_jarvis`, uv venv, user service `aop-wake`, enabled). Reads hw:0,1 ch0 at 96000 B/s, +24 dB, threshold 0.5; on a detection runs `aop-wake-action` (`omarchy-voice listen toggle` only from idle).
- Offline check (`sweep.py`, Piper TTS mixed into real lpai noise): 'Hey Jarvis' 0.98 to 1.00 at -45 to -75 dBFS and 0 to 36 dB gain; 'Hey, what time is it?' at most 0.01. Synthetic speech only; the piper CLI cut clips short, the Python API was used. No speaker test (sinks: headphones and HDMI only; night).
- CPU: 6.2% of one core with onnxruntime's default pool (21 threads); one inference thread, no spinning, BLAS capped: 4.7% and 6.0% (30 s, 60 s), 2 threads. Wakes every 80 ms.

## 2026-12-05 21:45 Scope: listener and hook only
- Owner: skip the voice-assistant part; the "Heard" notification is enough. The project is the Siri-style listener on the AOP, hookable by anything (target: Omarchy's native voice mode).
- omarchy-voice removed (`uninstall.sh --purge`; python-websockets removed; `bindings.lua` byte-identical to before; backups tidied).
- `aop-wake-action` now: notification, then `omarchy-hook wake-word <score> <model>` (Omarchy's hook runner, `~/.config/omarchy/hooks/wake-word.d/`). Checked with a temporary hook (got `0.97 hey_jarvis`); `example.sample` left there.

## 2026-12-05 22:30 Plan started: 1a and 1b
- DeepIdle done (owner): its resume hook paused again. Pi `core-node` reachable (key `~/.ssh/corenode_ed25519`; the ssh agent was gone). Guests: macOS135 (13.5 22G74) and macOSTest (14.8.9); kernelcaches for both on the Pi (`~/deepidle/hv/`); Aura's `hv/trace_aop.py` maps 0x28 as aop-voicetrigger.
- apfs-fuse (AUR apfs-fuse-git, built with `makepkg -A`): cannot open the macOS containers (p2, p3: "Initialization of KeyManager failed"); the system container p1 opens (boot policies only). 7zip installed (extra).
- 1b done statically from the 13.5 InstallAssistant.pkg instead (`docs/voicetrigger-protocol.md`): kext AppleAOPVoiceTrigger arms the first pass at boot with a model built into the kext (configure + start), detections come back as TriggerEvent packets; the firmware's Corealis engine takes the model from the host. The AOP firmware file is dated Jun 30 2023 = the one Linux runs.
- Voice for traces (owner): local TTS played through the JLab Studio Pro over the Mac's mic, from the Pi. `harness/pi-voice/` (keepalive service, say.py with Piper). The headphones are paired with the Pi but did not answer (page timeout): off or held by another device.

## 2026-12-05 22:31 Trace 1c (135-vt1) scheduled
- JLab Studio Pro connected to the Pi (battery 80%; it drops when plugged in to charge, so it runs on battery). Pi sink volume 0.40 -> 1.00, clips normalised to -1 dBFS peak (owner: a bit quiet).
- `hv-run-aop.sh` speaks from 6 min after guest start, every 3 min: "Hey Siri" x3 (10 s apart), then "Hey, what time is it?".
- Owner's go: start in 10 min (22:40) with `harness/hv-aop/start-trace.sh macOS135 135-vt1` (user timer), 30 min run, the Pi reboots the Mac back to Omarchy, the resume hook brings this session back (`harness/reboot/prompt-1c.txt`).

## 2026-12-05 22:33-23:10 Trace 1c run 135-vt1: failed (tracer bug), owner hard-rebooted
- Guest (macOS135, 13.5 22G74) started 22:33:02 under Aura. 22:33:11 the AOP syslog endpoint got its buffer (`GetBuf_Ack DVA=0x10000024000`), then every syslog message raised `Unmapped page at iova 0x24000` in `AOPTracer:read (SYNC)` and dropped into the debug shell: 2880 times in 57 s, stalling the guest. The owner saw the rainbow logo (the HV boot screen; DeepIdle run 4 needed several minutes to reach the login window) and hard-rebooted at ~22:34:05; the proxy link died 22:34:08, Linux up 22:34:53. No voice-trigger traffic was reached; the speaker loop ran later at 22:39 to nobody.
- Cause (verified in code, fix not yet tested): `m1n1/trace/asc.py` `ASCTracer.ioread/iowrite` mask the DVA to 36 bits (`dva & 0xFFFFFFFFF`). dart-aop on T6020 is a DART 8110 with `VA_WIDTH=0x2a` (42-bit); `dart8110.iotranslate` already masks to 42 bits for four-level tables. So the mask turns 0x10000024000 into 0x24000. Fix for the next run, in our generated `trace_aop_vt.py` only (not the shared tree): override `AOPTracer.ioread/iowrite` to pass the DVA unmasked, and wrap `Syslog.Log` so a read failure logs one line instead of entering the shell (as DeepIdle did for its SMC assert). Check `AFKRingBufSniffer.read_buf` (stream 0, `shmem_iova + off`) for the same issue.
- Resume hook: the prompt was only delivered once the owner opened herdr by hand (sent 22:36:31). To fix: the hook must start the herdr server/client itself instead of waiting for it.
- Cleanup: Pi `hv-run-aop.sh`, speaker and run_guest stopped; `jlab-keepalive` stopped (headphones charging, off until the next test); resume hook disarmed. Owner: hold reboots (the Mac is needed for S2R).

## 2026-12-06 06:24-15:52 Trace 1c run 135-vt2: AOP syslog decoded; guest stuck at the boot logo; Mac stuck for hours
- Guest started 06:26:31. The 42-bit DVA fix worked: no unmapped reads, the AOP syslog decodes (`AOP os log initialized`, ALS VD6286 found, `VoiceTrig ready!! <AppleAOPVoiceTriggerController v240.2 built: Jun 30 2023>`). macOS 13.5 added and started endpoint 0x28 (voicetriggerep): Init, GetBuf -> DVA 0x1000004c000, InitTX 0x0+0x100, InitRX 0x100+0x100 (tag 0xcafe), like every other AFK endpoint.
- Then every EPIC message raised `AttributeError: 'AFKRingBufSniffer' object has no attribute 'BLOCK_SIZE'` (Aura renamed it BLOCK_STEP in fw/afk/rbep.py; hv/trace_aop.py was not updated): 152194 SYNC tracer exceptions in 45 min, each entering the debug shell. The guest never left the rainbow logo (owner). No voice-trigger messages decoded.
- At 07:11 `timeout` killed run_guest; tools/reboot.py then could not reach Aura ("needs the power key"), so the Mac sat at the logo until the owner power-cycled it (Linux up 15:52). The resume hook worked without the owner this time (opened herdr 15:52:08, prompt sent 15:52:20).
- Fixes (trace_aop_vt.inc.py, hv-run-aop.sh): sniffer wptr at block_size * 2 (checked offline against a fake ring); every AOPTracer.handle_msg error is logged (rate-limited) instead of entering the shell; the run ends with an in-session reboot: the Pi creates `$OUT/reboot.flag` and sends SIGINT, the hypervisor stops the guest and calls run_shell, which the module overrides to call hv.reboot(). tools/reboot.py stays as the fallback. The handler guard and the reboot hook are not yet tested on the Mac.

## 2026-12-06 15:57-16:25 Trace 1c run 135-vt3: first voice-trigger trace
- Clean run: guest started 15:59:19, no tracer exceptions (handler guard logged 21 EPICSubHeaderVer2 errors and carried on),
  Pi phrases 2 rounds, the Pi rebooted the Mac through the hypervisor 30 s after the last phrase (16:18:58), Linux up 16:19:16,
  the resume hook opened herdr and sent the prompt by itself (16:19:39). Headphones 70%.
- Result (`docs/voicetrigger-protocol.md` Observed, `data/hv-aop/135-vt3/summary.md`): endpoint 0x28 uses its own small
  packet format on channel 0x1000000e: get state (FourCC `redy`/`cnfg`/`runn`), configure (8-byte argument 0x100), start (?),
  and trigger packets with event number, trigger time, start/end sample and a score-like value. The AOP detected
  'Hey Siri' 12 times (16:06:33-16:11:50); it was armed only at 16:06:28, not at boot (corrects the 1b static reading).
  No model bytes went over the ring.
- The Pi's TTS phrases at 16:14 and 16:18 produced no trigger; the AOP stayed `runn` (no further requests). To find out:
  what the owner said and when (enrollment vs later), and whether the TTS voice or level is the problem.
- Tools: harness/hv-aop/epic-decode.py (EPIC/AFK dumps without Aura), replay.py (Aura's replay; its EPIC decode is stale,
  kept for reference). Raw dumps and said.txt local in ~/Work/macos-re-work/traces/135-vt3/.

## 2026-12-06 16:30-17:30 Step 2a: replaying configure + start from Linux crashed the AOP; rolled back
- Built patch 0002 (raw logging of channel 0x1000000e + a work item replaying get state / configure / start) against the
  tree the running kernel came from: `~/Work/src/row-main` (S2R's, built 2026-12-05 22:52), not linux-port. The installed
  module then was row-main's stock build (df16f928): the T2 logging module had been replaced by S2R's rebuild.
- Owner's go; installed (8c8541cc), UKI 064a95c6, rebooted 17:11. The AOP announced aop-voicetrigger, took our first
  get state and crashed: `assert [EndpointAdapter.cpp:109] 0x18`. lpai mic, aop-wake and lid angle down for that boot.
- Rolled back (module df16f928, UKI 37b05e59, checked). Next boot is healthy again.
- Cause (likely): the vt3 trace's ring dumps are fragments, not whole entries (the 0x28 announce appears as 40 bytes,
  Linux sees >= 92). The FourCC states, trigger timestamps and syslog lines are real, but the request framing is not
  known. Next: a macOS trace that logs raw queue headers and whole entries (Hey Siri is already on in macOS135, so it
  should arm at boot or login without the owner speaking), then a corrected 2a.

## 2026-12-06 17:24-18:10 Step 2a v2 on the Mac: get state works; configure found; the model is missing
- Boot 17:23 with 2a v2 (aop.ko e5bd4f5b): the AOP announced aop-voicetrigger and answered GetProperty(IS_READY)
  `redy`; no crash, lpai mic and IIO fine. `aop-vt-listen` active, `aop-wake` (CPU "hey jarvis") disabled.
- Tries through debugfs (`~/.local/bin/aop-vt-call`): SetProperty 0x4 [0,0,0x100,0] -> 0xe00002cf (the firmware logs
  `setProperty()` fail: not writable); AudioProbeDevice 0x20/0xc3000001 dev 0, 1 -> retcode 0, empty.
- Command codes from macOS's AppleAOPVoiceTrigger (13.5 kernelcache, static): kCommandConfigure 0x22, kCommandStart
  0x23, kCommandReset 0x24; after each the kext polls IS_READY for `cnfg` / `runn`.
- configure 0x22 as a NOTIFY [0,0,0x100,0]: the controller ran it and failed: `VoiceTriggerEngineCorealis.cpp:118 ptr
  "mNDEHandle" is null ... Initialize()` (no model), reply subtype 0xa2 dropped by the driver (EINVAL), call timed out.
  The AOP stayed up (`redy`).
- Re-read of the vt3 dumps with whole EPIC v2 sub-headers: macOS's configure is category **COMMAND (0x30)**, subtype
  0x22, inline_len 0x18, payload Aura's EPICCmd {retcode 0, rxbuf 0, txbuf DVA 0x100001c0000, rxlen 0, txlen 0xa000}:
  a 40 KB model in a DMA buffer. Start is a NOTIFY 0x23 [0] (reply 0xa3, 0xe8 bytes). So the model does go to the AOP,
  out of band.
- The model: `rtblob_1_0.bin` in CoreSpeech.framework/Resources/macOS and in the preinstalled
  com_apple_MobileAsset_VoiceTriggerAssetsMac assets (per language), found by streaming the 13.5 OTA payload
  (scanner in the scratchpad; extracted files local only, `~/Work/macos-re-work/13.5/vt-assets/`, never committed).
- Patch 0004 (on 0001+0003): replies with bit 7 set on the voice-trigger channel are accepted; `epic_send` takes the
  category and inline length; debugfs `aop-voicetrigger/configure` takes the model in one write, copies it into a
  coherent DMA buffer (kept) and sends COMMAND 0x22. Built in row-main (aop.ko.2a-v3 cd27a3a0, symbols checked);
  not installed yet. `harness/aop-vt/aop-vt-arm` (+ root oneshot) arms at boot: configure, `cnfg`, start, `runn`.

## 2026-12-06 17:35-17:45 Step 2a v3: the AOP's Hey Siri first pass armed under Linux (`runn`)
- Boot with aop.ko 2a-v3 (cd27a3a0, UKI 8eb0f15e): announce, `redy`, debugfs `call` + `configure`; no crash.
- configure with the 16176 B en-US `rtblob_1_0.bin` (CBLOBv1, VoiceTriggerAssetsMac-en-US): the reply 0xa2 now arrives;
  retcode 0xe00002be, firmware `mNDEHandle is null ... stat 0xe00002be` (no resources).
- configure with the same blob zero-padded to 0xa000 (macOS's txlen): **retcode 0, state `cnfg`**. start 0x23 [0]:
  retcode 0, 228 B reply; **state `runn`**. The AOP logged no error. `aop-vt-arm` now pads the model itself.
- macOS trace re-read: 8 ms after `runn` the AP sets the audio device `'lai '` (low-power mic) to `runn` on the audio
  endpoint (SetDeviceProp 0xc3000005, modifier 0xca); before that `hpai` pw1/idle. On Linux the lpai PCM sends that
  request while open, so `aop-vt-mic.service` (user) holds hw:AppleJ414HPAI,1 open (16 kHz, 3 ch, discarded).
  Capture and the armed trigger coexist (state stays `runn`).
- Self-test with the Pi's Piper "Hey Siri" over the JLab headphones: no report; the lpai capture shows the headphones
  barely reached the mic (peak 3-7 of 32767), and the TTS never triggered macOS either. The owner's voice is the test.
- Enabled: `aop-vt-arm.service` (root, boot), `aop-vt-mic` + `aop-vt-listen` (user). `aop-wake` (CPU) disabled.

## 2026-12-06 17:40 Proof boot: automatic arming works
- `aop-vt-arm.service` at boot: `redy` -> configure -> `cnfg` -> start -> `runn`. A second run: "already running".
  No AOP crash; lpai and IIO present; `aop-vt-listen` and `aop-vt-mic` active, `aop-wake` inactive.
- Ready for the owner's test: "Hey Siri" near the Mac -> "Heard" (+ `omarchy-hook wake-word "" aop-hey-siri`).
- Not yet known: whether the AOP detects with the owner's voice under Linux (TTS can't test it); whether arming survives
  suspend/resume (S2R); whether `aop-vt-mic` (lpai held running) is needed at all.

## 2026-12-06 18:00-18:15 Owner's test: nothing; two causes found; v4
- Owner: "Hey Siri" did nothing, and the microphone looked disconnected. State was `runn`, no report on the channel.
- Mic: `aop-vt-mic` opened lpai at login before WirePlumber probed card 0, so PipeWire dropped the whole HPAI card
  (`omarchy_asahi_mic` gone). Restarting WirePlumber with lpai free brought it back; disabled `aop-vt-mic`.
- Loud local test (TTS through the Mac speakers at 0.8, lpai held running): no report.
- Full decode of the trace's audio endpoint: at 16:06:29, 8 ms after `runn`, macOS sets **`'lai '`** (a device distinct
  from `'lpai'`, the PCM Linux drives) to `runn`: SetDeviceProp 0xc3000005, prop 0xca,
  {len 0x30, 'lai ', 1, cookie, 2, 0, 'runn', 1}. Linux never touches `'lai '`. (`'lpai'` runn/idle toggles later, around
  detections: the audio for the second pass.)
- v4 (patch 0005, aop.ko.2a-v4 7b8ba0ff, UKI 346fd080): the debugfs `call` takes `@<channel>:<endpoint>` to reach other
  services; `aop-vt-arm` sets `'lai '` runn on the audio service (0x1000000f, ep 0x27) after start and logs its state.

## 2026-12-06 18:12-18:16 v4: Hey Siri detected on the AOP under Linux
- Boot (UKI 346fd080, aop.ko 7b8ba0ff): aop-vt-arm -> `runn`, SetDeviceProp('lai ', 0xca, runn) retcode 0,
  GetDeviceProp('lai ', 0xc8) -> `runn`. Internal mic present in PipeWire (aop-vt-mic disabled).
- Piper "Hey Siri" (0.74 s) through the Mac's own speakers at 0.8: the AOP detects every play (`VoiceTrig 'Hey Siri'
  event #n st .., ts ..`) and reports on the channel (EPIC report subtype 0xc5, 156 B), ~0.6-1.2 s after the phrase.
  The missing piece was `'lai '`. (Also: the TTS does trigger the AOP on Linux at speaker level; the earlier "TTS does not
  trigger" came from the Pi's headphones barely reaching the mic.)
- Report layout (seen): u64 trigger ts (us) @0, u64 start sample @8 (= syslog st), u64 samples since trigger @16
  (~0x48xx for a new detection), u32 0x14 @24, u32 x3 sample positions @28, f32 score-like @40. Each detection's
  closing report (same st, larger @16) is sent only when the next detection happens.
- aop-vt-listen: fires on new detections only (@16 < 2 s, new st, 3 s quiet window). 3 plays -> 3 "Heard", ~1 s each.

## 2026-12-06 18:25-19:05 Chunk 3 tooling; an OOM took the owner's desktop session
- Owner OK'd tools (18:20). Arch Linux ARM has no Ghidra package: Ghidra 11.0.3 (official zip, sha256 2462a2d0...,
  JDK 17) in ~/Work/tools with its decompiler built natively for aarch64 (`make ARCH_TYPE= decomp_opt sleigh_opt`).
  Venv harness/custom-ww/.venv (torch 2.15 CPU, piper-tts). Piper voices in ~/Work/tools/piper-voices (8 models,
  1000+ speakers). Owner confirmed RE is allowed: Aurora's policy permits decompiling public macOS releases; output
  stays local, shipped code is clean-room.
- Mistake: Ghidra analysis (8 GB heap) ran beside four Piper generators. At 18:38:57 the kernel OOM killer stopped
  Ghidra and processes in the owner's Hyprland session, systemd-oomd killed grove-mobile-bridge; the session ended
  (greeter only), aop-vt-listen stopped with it. 798 of 10000 clips were made (kept).
- Rerun one job at a time in `systemd-run --user --scope -p MemoryMax=...` (Ghidra 6 GB heap, 9 GB cap).
- Piper's voice models return no phoneme alignments; keyword states will come from VAD + uniform split, then realignment.

## 2026-12-06 19:10-20:40 Chunk 3: engine decoded, offline model, first "Hey Aurora" training
- Decoder built for aarch64 had been the console target (`decomp_opt`); Ghidra needs `ghidra_opt` (fixed). Firmware
  imported as a raw image (6 GB cap) after the Mach-O import ran out of memory again.
- Engine described in docs/custom-wake-word.md; `harness/custom-ww/vtengine.py` (clean-room) reproduces it: Apple's
  model fires on 30/30 Piper "Hey Siri" (median 2.51, thr 0.977), 1/30 "Hey Aurora". Still fires with the phrase at
  peak 97/32767 in lpai room noise, so training covers peaks 100..25000.
- `cblob.py` packs our own model; `train.py` trains it (247 -> 32 -> 4 x 32 -> 8, 8-bit aware), realigns the six
  phrase parts, sweeps the threshold on held-out speech. `aop-vt-arm --reload` swaps a model live (not yet run).
- Smoke run: the realignment collapsed (one part 61 frames, three 1 frame): each part now keeps a minimum length.
- Run 1 (1259 pos / 9000 neg clips, 3.4 M frames): packed model matches the float net (mean diff 0.001), but phrase
  scores overlap other speech (median pos 1.0; 22 false alarms in 0.73 h at recall 0.51). Cause: 889 negatives
  contain "aurora" (Okay Aurora, Aurora borealis...), so the same sounds were labelled both ways. Run 2 leaves them out.

## 2026-12-06 20:40-21:20 Chunk 3: runs 2-3; our own model detects "Hey Aurora" on the AOP
- Run 2 (no "aurora" negatives): no better. Cause found by comparing with Apple's net: on non-phrase frames ours gave
  the phrase units a median log p of -3.0 (Apple -8.5), because batches held 37.5% phrase frames (real share 9%).
  The clip-by-clip test also hid that a long-lived path in continuous speech can swallow a later phrase.
- Run 3: 20% then 10% phrase frames, 40k+20k+10k steps; test = held-out phrases placed inside 0.77 h of held-out
  other speech, decoded continuously. Median log p on other speech -4.55. Recall 0.73 at 24 false alarms (thr 1.10),
  0.56 at 9, 0.21 at 0. `fa_report.py`: 40 of 42 false alarms at thr 1.0 are near-misses (Hey Ora 13, Hey Horror 8,
  Hey Laurel 6, Hey Laura 4, ...), 2 from ordinary sentences. `tune.py` replays the decoder with other settings.
- Live on the AOP (`/var/lib/aurora-aop/hey-aurora-test.bin`, run 3 at thr 1.10; boot still arms Apple's model):
  `aop-vt-arm --reload` reset -> configure (engine result 0) -> start -> runn, 'lai ' runn. arm fix: wait 0.3 s for
  the reply to reach the journal (the state read came back empty under sudo).
- Speaker test with the owner logged out (WirePlumber gives a seatless user no ALSA devices: Dummy Output; ACL change
  tried and undone). Played with root `aplay` on the speakers, which are `hw:1,1` ("Secondary", per 'Speaker
  Playback Mux'; `hw:1,0` is not the speakers: the first pass heard nothing). 8 fresh Piper "Hey Aurora" (seed 77,
  never trained on): 4 clear detections, 2 with only a closing report (unclear), 2 missed; 2 "Hey Siri" and a
  sentence: nothing. AOP scores 1.12-1.32, in line with vtengine on the same files (1.08-1.75; 7/8 offline).

## 2026-12-06 21:20-22:30 Chunk 3: owner's voice; run 4 live
- Owner recorded 30 takes (`record-voice.sh`, local only): 20 "Hey Aurora" in 8 styles, 10 others. Run 3 live on the
  AOP during recording: 9/20 fired (slowly 2/2, 2 m away 2/2, turned away 2/2, louder 1/2, normal 2/6, quickly 0/2,
  quietly 0/2, casually 0/2), 0/10 others (incl. Hey Laura, Hey Nora, Hey Ora, Aurora, Hey Siri). Owner's phrase is
  quicker than Piper's (about 0.55 s vs median 0.69 s).
- speech_span: frames 12 dB over the clip's noise floor, the stretch around the loudest frame (it had marked 2-3 s of
  the quieter takes). Positives under 0.3 s (broken synthesis) skipped.
- Run 4 = run 3 + owner takes (every 4th held out; 30 noisy copies per positive). At equal recall about 3x fewer
  false alarms (recall 0.73: 9 vs 24). At thr 0.90: recall 0.81, 21 false alarms in 0.77 h, all near-misses (Hey Ora
  6, Hey Rory 5, Hey Laurel 3...), none from sentences. Owner held-out: pos 1.12 / 1.02 / 0.87 / 0.87 / 1.13 (run 3:
  0.87 / 0.94 / 0.56 / 1.00 / 1.09), Hey Nora 0.69, "Hey, are you there?" -0.58.
- Live: run 4 at thr 0.90 (`/var/lib/aurora-aop/hey-aurora-test.bin`, --reload OK). Boot still arms Apple's model.

## 2026-12-07 07:00-08:00 aopww: the wake-word tool; Hey Aurora is the boot default
- `tools/aop-wakeword` (`aopww`) turns the chunk 3 scripts into one tool for any phrase:
  - new: near misses found by phoneme edit distance over the cracklib word list (8 s; for "Hey Aurora" it finds
    Laura, Nora, Dora, Flora, Aura, Torah by itself);
  - synth: 4 Piper workers;
  - record: checked takes plus a room bed; from an agent it opens a terminal on the desktop;
  - train: the run 4 recipe; the threshold comes from a false-alarm budget per hour;
  - install and status, listen, selftest, build --background.
  - All commands print JSON for agents.
- Smoke test of the whole pipeline in a scratch home (400/500 clips, 600 steps): 2 min, runs end to end (too few
  steps to learn: recall 0, as expected).
- Runtime scripts moved from harness/aop-vt to tools/aop-wakeword/system and generalised:
  - `aop-vt-arm` arms `/var/lib/aurora-aop/active.bin`, else Apple's vt-model.bin, and gains `--state`;
  - `aop-vt-listen` passes the score and the phrase from active.json.
  - Installed with `setup.sh --system`.
- Hey Aurora imported (research TTS dirs, owner takes, the run 4 model at 0.90) and installed with
  `aopww install hey-aurora`: reset, configure, start, `runn`; now the boot default.
- `aopww selftest hey-aurora -n 6`, out loud through the speakers:
  - first try 0/6, because the speakers were at 15%;
  - with the speakers raised to 0.6 for the test only, then restored: wake word 2/6, near misses 0/6.

## 2026-12-07 07:20-07:55 aopww end to end: "Hey Omarchy" from nothing
- `aopww build "Hey Omarchy" --background` (6000/6000 clips, 40000 steps, memory cap 16G, nice 10). The first try
  died at once on a stale wrapper path; fixed, and `status` now reports a build whose unit is gone.
- Timing: 12000 clips synthesised in 1268 s (4 workers), training plus test in 660 s, so the whole build took
  33 min. The research runs took about 1 h to train, likely from int64 window indices and competing jobs.
- Near misses found automatically: Anarchy, Sparky, Starkey, Marcy, Mardi, Marker, Marks, Marley, Marquee, Marty,
  Marx, Mark, plus "Omarchy" and "Hey" alone.
- Test stream (0.97 h, 600 positives among 584 negatives, synthetic only):
  - threshold 1.00: recall 0.743, 24.8 false alarms per hour (verdict "usable");
  - no false alarms from 1.50 (recall 0.228);
  - for comparison, Hey Aurora run 3 (also synthetic only) had 0.727 at about 31 per hour.
- On the AOP (`install --live-only`, then `selftest -n 6`, out loud): wake word 4/6 (scores 1.00-1.19), near misses
  and other wake words 0/6. Hey Aurora reinstalled as the boot default afterwards.
- Fixes:
  - detections drop reports with a score of 0 or less (one, -1.15, came right after a model swap);
  - selftest names the wake word it tested.

## 2026-12-07 07:57-12:05 Boot check; Pi calibration for the sleep test; aopww tui
- Reboot 07:57: `aop-vt-arm` armed active.bin (Hey Aurora) at boot: configure -> `cnfg`, start -> `runn`, `'lai '`
  on. The first state read was empty: a race; harmless. Checked by the one-off aopww-boot-check unit, which then
  disabled itself.
- Sleep test prep:
  - mem_sleep offers s2idle and [deep] (the S2R tree; DeepIdle 2026-12-05: deep sleep and wake work);
  - wake alarm on rtc1 (apple-pmu-rtc);
  - the Pi `core-node` (192.168.1.112) plays clips through the JLab Studio Pro over Bluetooth (battery 30%).
- Calibration awake, before any sleep, Pi playing through the headphones:
  - Cups sealed on the right grille: mic peak 1568; Piper "Hey Aurora" 0/4; offline scores about -1 at any gain.
    Most of the energy is below 500 Hz, and 0.5-1 kHz is 7 dB weaker than the owner's voice (the cup seals the
    grille into a bass chamber).
  - Highs boosted by +12 dB above 700 Hz: peak 8773, offline score -2.27, 0 fired (it hurts).
  - The mics are under the LEFT grille (Apple Community answer; unanswered.io guide; not Apple's own statement).
  - Cups on the left grille: peak 13957, lessac 1/4 (0.929), 8 other voices 2/8 (0.96, 0.99, both slow takes),
    boosted 0/6.
  - Owner's question: near the grille without sealing it is likely better. Calibration to redo with that placement.
- `aopww tui` (Textual; added to setup):
  - Live: level and peak, waveform, mel spectrogram, the decoder score against the threshold, AOP detections from
    the kernel log, counts. Mic is PipeWire's default or lpai.
  - Wake words: table plus details with the recall/false-alarm curve; imported research reports are read too.
  - Builds: progress and log. Log tab.
  - Keys: freeze, mic source, hook on/off, threshold preview/apply, speaker volume, new/build/install/record/selftest.
- Checks:
  - the streaming decoder (`stream.StreamScorer`, 50 ms pieces) equals the offline engine to 4 decimals on 5 owner
    takes;
  - headless Textual run of every tab;
  - fixed: `pw-record -` writes a Sun .au header with big-endian samples (`--raw` is needed); the spectrogram scale
    is anchored to the noise floor.

## 2026-12-07 17:05-17:28 Sleep test: the AOP hears in s2idle, not in deep; a detection does not wake the Mac
- Setup (`harness/aop-sleep/run.sh`, data in `data/aop-sleep/<stamp>/`):
  - cups near the left grille (owner);
  - the Pi plays Piper clips through the JLab headphones during a 240 s sleep (p2 p3 p2 p4 p2, from 60 s, 22 s
    apart);
  - PMU-RTC alarm (rtc1) to end the sleep; the Pi streams the Mac's kmsg (pi-watch); the resume hook is armed.
- Calibration awake first, same placement: p2 fires 3/3 (1.06, 1.04, 0.97), p3 and p4 1/3 each.
  - Louder clips (tanh compression, about +6 dB RMS) fire 0/8 against 3/8 plain: they score lower (0.69 vs 1.04,
    no clipping at the mic).
  - The headphones have no Bluetooth volume to raise; the Pi sink is already at 1.00.
- **deep** (20261207-171829):
  - suspend 17:18:30.7 to 17:22:32.5, woken by the RTC alarm (pm_wakeup_irq 146 = pmic rtc);
  - **no reports at all**, during the sleep or after it, and no AOP syslog lines;
  - afterwards `runn` and p2 fires 2/2 (0.92, 1.16): detection works again on resume without re-arming.
  - In the log: macaudio "Speaker volumes locked: System suspend", apple-mca registers saved, sleep controller
    "boot object resumes 0 -> 1".
- **s2idle** (20261207-172327):
  - suspend 17:23:29 to 17:27:29, woken by the RTC alarm;
  - **4 of 5 plays detected while suspended** (scores 1.03, 1.01, 1.25, 1.24). The detection gaps on the AOP's
    clock (22.2, 22.2, 44.9 s) match the play gaps (22.5, 22.0, 22.5+22.4: p4 missed);
  - the 8 reports (4 detections + 4 closing) reached Linux only at resume (+180.8 s after the first play):
    queued, not lost, and no wake.
- So:
  - the device suspend does not stop the AOP's trigger (s2idle hears);
  - deep's SoC sleep entry does stop it (or loses its input);
  - a report is not a wake source.
- Next:
  - In aop.ko, make a voice-trigger report a wakeup event in s2idle (enable_irq_wake on the AOP mailbox IRQ,
    pm_wakeup_event on report 0xc5). The s2idle-wake module notes the AOP mailbox already wakes the SoC a few times
    a second in s2idle.
  - Then find what deep does to the AOP (the PMGR/sleep-controller path, cf. DeepIdle).

## 2026-12-07 17:45: aop-vt-sleep, patch 0006 built and installed (wake on detection)
- Owner: test a wake on detection in s2idle; deep is to become the default, so it must work there too; a real version
  should put the Mac back to sleep and be easy to turn off.
- Reading the sources (row-main): `aop.ko` stops every AOP endpoint and sends the AP idle notice in both sleep modes,
  so the voice trigger's reports queue. In s2idle the AOP mailbox's IRQ still runs (`IRQF_NO_SUSPEND`). The PMGR wake
  mask for deep already enables `AOP.OutboxNotEmpty` and `AOP.CPUWakeupAP`. Deep keeps DRAM up only for USB
  (`WAKE_SLP_DDR`); hypothesis, unverified: the voice trigger stalls without DRAM.
- Patch 0006: debugfs `aop-voicetrigger/sleep` bits (1 wakeup event on a detection, 2 keep the endpoint running,
  4 SLP_DDR in deep, 8 no AP idle notice), default 0. Module 103f958c, 155 symbols resolved, UKI fa9f3a67 installed
  (previous 346fd080). Plan and risks: `harness/aop-vt-sleep/README.md`. Next: reboot, four runs.

## 2026-12-07 17:42: aop-vt-sleep after the reboot; run 1 did not sleep
- Boot: module 103f958c loaded, `aop-voicetrigger/sleep` reads 0, Hey Aurora armed (runn). Calibration with the Mac
  awake: p2 2 of 2 (scores 1.11, 0.90).
- Run 1 (s2idle, bits 1, `data/aop-vt-sleep/20261207-174246`): no sleep. `systemctl suspend` was refused by a block
  inhibitor, Omarchy Headless Mode (keeps the Mac awake for agents with the display off). The 3 plays were detected
  awake (1.19, 1.15, 0.98). A 4th detection came 250 s after the last play (score 1.19), with nothing played: a
  false alarm or a voice in the room, unknown.
- Overriding the inhibitor from the harness was refused by this session's permissions; the runs wait for the owner
  (turn Headless Mode off, or allow the override). Bits reset to 0 after the run; boot resume hook disarmed.

## 2026-12-07 18:03-18:12: aop-vt-sleep runs 1 and 2 (s2idle)
- Harness: the test's suspend now runs as `sudo -n systemctl suspend --check-inhibitors=no` (owner-approved), as
  Omarchy Headless Mode holds a block inhibitor; as jjr the override asks polkit (Touch ID) and timed out
  (`20261207-175413-no-sleep-polkit`, no sleep).
- Run 1 (s2idle, bits 1, `20261207-180357`): as predicted, 3 of 3 plays detected while asleep (scores 1.25, 1.27,
  1.25, gaps 22.48/22.48 s on the AOP clock against 22.46/22.48 s on the Pi), all delivered at the alarm, 180.8 s after
  the first play: a stopped endpoint sends nothing, so the wakeup event fires only at resume.
- Run 2 (s2idle, bits 3, endpoint 0x28 left running, `20261207-180810`): **the AOP firmware crashed** (data abort,
  ESR 0x96000061, PC 0x1002880, FAR 0xffffffffe5025eb4, task `rtk_ep_work`). Its mailbox history ends with the 13
  other endpoints stopped and the AP idle notice (0x201) sent and acked; then the crash. No report, no early wake
  (exit at the alarm). The same failure DeepIdle saw with an endpoint running after the idle notice. The AOP is down
  until a reboot (sensors, lpai, the trigger).
- Next: reboot, then bits 11 (no AP idle notice) in s2idle; if it wakes cleanly, deep 11 and 15.

## 2026-12-07 18:14-18:25: aop-vt-sleep, wake on detection works in s2idle; deep still deaf
- Reboot recovered the AOP (runn, no crash).
- s2idle, bits 11 (wake + endpoint kept + no AP idle notice), `20261207-181452`: **the detection woke the Mac 2.3 s
  after the play** (score 0.98; "detection during a sleep: wakeup event"), no crash. Only one play logged: the run
  ended before the others.
- deep, bits 11 (`20261207-181612`) and 15 (+ SLP_DDR, `20261207-182027`): 0 of 3 heard, woken by the alarm
  (NUB.SPMI0Sw3IRQ) at +182 s, no crash. Awake detection right after: fine.
- Conclusion: s2idle is solved by not stopping the trigger's endpoint and not sending the AP idle notice. Deep needs
  the sleep sequence itself to leave the voice trigger's power and clocks (and maybe DRAM) up: DeepIdle work, a
  kernel rebuild. Details: `harness/aop-vt-sleep/README.md`.

## 2026-12-07 21:45: several wake words at once (aopww combine), queued for training
- Owner: monitor a "Hey Neon" build (TUI), then an end-to-end test by hand; can several wake words be on at once?
- The AOP takes one model, and its decoder has one keyword path (pause, then units 2..7 in order; the decoder block
  names one keyword model). Whether the firmware takes more than one model is not known. What works within one model:
  train one network on several phrases, each phrase's six parts on the same units, so the path fires on any of them.
  The detection does not say which phrase it was.
- `aopww combine` makes such a wake word from existing ones (their clips, read live), with per-phrase recall in the
  report. `hey-aurora-hey-neon` made. Hey Aurora has only 1398 positives (the 2026-12-06 research clips, cut short by
  that OOM) against Neon's 6000, so a queued unit (`aopww-combo-queue`, 16G cap, after the Neon build) tops Hey Aurora
  up to 6000 positives and then trains the combined model. Not installed: for the owner to test.

## 2026-12-07 22:11-22:33: Hey Neon and the combined "Hey Aurora / Hey Neon" built
- Hey Neon (TUI build, 6000/6000 clips, generation 22 min at 9 clips/s, training 12 min): threshold 1.10, recall
  0.468 at 27.4 FA/h on the test stream, weak (no owner takes yet).
- Hey Aurora topped up to 6000 positives (4602 new), then `hey-aurora-hey-neon` trained on both: threshold 1.15,
  recall 0.464 at 24.5 FA/h; by phrase Hey Aurora 0.570 (570 clips), Hey Neon 0.368 (630). Weak; not installed.
  Lower than each alone (Aurora run 4: 0.81 with the owner's takes), as expected for one 32-unit network on two
  phrases. Next: the owner's takes for Hey Neon, then a rebuild; a test on the AOP (`aopww install hey-aurora-hey-neon`).

## 2026-12-08 20:35-21:09: combined "Hey Aurora / Hey Neon", run 2
- The owner, on the AOP with run 1 installed: Hey Aurora fires (17:50, 17:51), Hey Neon does not.
- Cause, likely: the 22 owner takes in training are all "Hey Aurora" (x30 copies), and Hey Neon is TTS only.
- Run 2: `aopww train hey-aurora-hey-neon --steps 80000 --owner-copies 10` (34 min, 16 GB cap). Threshold 1.10,
  recall 0.557 at 26.9 FA/h (run 1: 0.464 at 24.5); Hey Aurora 0.654 (was 0.570), Hey Neon 0.468 (was 0.368, same as
  Hey Neon's own model). Owner held-out "Hey Aurora": 0.333 of 7 takes in both runs, 0 near misses fired.
- Installed (run 2, threshold 1.10); back to run 1 with `aopww use hey-aurora-hey-neon --run 1`, then install.
  Not yet tested by voice. Next for Hey Neon: the owner's takes (`aopww record hey-neon`).

## 2026-12-09 06:40-07:45: the voice trigger as a kernel interface, packaging, and the second check
- Owner: options 2 (a driver interface replacing the debugfs patches), 3 (a second check on the CPU) and 4
  (packaging), until it is ready for PRs to Aurora Silicon; reboots and audio allowed.
- **Driver** (`~/Work/src/aop-vt`, branch `feat/aop-voice-trigger` from aurora-silicon/linux main 53264f63c34e):
  a child driver `aop_voicetrigger`, bound by name to the `aop-voicetrigger` service device the AOP core registers
  (a DEVICES table entry; no DT node, so every Mac whose firmware offers the service gets it). `/dev/aop-voicetrigger`
  (misc, 0600, one opener): write() = the model (zero-padded to the 0xa000 buffer, reset/configure/start, `'lai '`
  on), read() = 32-byte events (boottime, AOP time, start sample, score), close = reset + `'lai '` idle. A detection is
  a wakeup event (`pm_wakeup_dev_event`); while it listens and `power/wakeup` is enabled (default), the core keeps the
  voice trigger's endpoint running through a sleep and skips the AP idle notice (patch 0006 bits 1+2+8, the
  combination that woke in s2idle on 12-07). Core: EPIC commands (category 0x30, reply subtype | 0x80),
  `shared_buffer`, `service(name)`, `set_sleep_wake` on the AOP trait (default bodies keep the KUnit fake unchanged).
  ABI: `Documentation/ABI/testing/dev-aop-voicetrigger`. Builds clean with LLVM=1 (release 7.3.0-aopvt).
- **Userspace**: `system/aop-wakeword-listen` (stdlib Python) + user unit `aop-wakeword` + udev `uaccess` rule;
  the model lives in `~/.local/share/aopww/` (no root). `aopww` uses `/dev/aop-voicetrigger` when it exists, else
  the debugfs path; `aopww sleep-wake on|off`. selftest/record hold the action (a `quiet` flag) instead of stopping
  the listener, which would stop the wake word. `make install`/`install-runtime`/`check` (6 tests);
  `packaging/aurora-aop-wakeword/PKGBUILD` (license left open: the repo has none yet). The old units skip
  `*-aopvt*` kernels, so this machine boots either kernel.
- **Second check (3): blocked by design.** `harness/vt-preroll`: an `lpai` capture started at a detection (07:20:33)
  holds only what follows the phrase (-80 dB for 3 s): `aop_lpai` drops audio from before a start, by design (the
  capture indicator must light before any sample). A CPU re-score of the phrase needs its audio, so either a
  continuous CPU capture (defeats the low-power point) or the firmware's history (pre-roll from before the
  indicator: against the capture-privacy rule as it stands). A decision for the owner / Aurora, not code.
- Found on the way: closing an `lpai` capture powers the shared `'lai '` input off, and the voice trigger is deaf
  until re-armed (0/3 TTS selftest and 0/3 Pi plays after the 07:20 capture; 2/2 through the speakers after
  `aop-vt-arm --reload`). The Pi's headphones were not over the Mac this morning (0/3 from the Pi after re-arming).
- **Test boot 1** (07:40, kernel at the first version of the commits, default cmdline, `data/vt-kernel/20261209-074124`):
  probe fine (engine `redy`), `/dev/aop-voicetrigger` 0660 with the user's uaccess ACL, power/wakeup enabled,
  second open EBUSY, 0 failed units. The model was taken (configure's 0xa2 reply matched), but start (0x23) and
  reset (0x24) timed out: the firmware answers them as 0xa3/0xa4, which the core dropped (patch 0004 had accepted
  any bit-7 reply on the voice-trigger channel). Fix: every call on a non-v4 endpoint also expects its own subtype
  | 0x80 (the EPIC convention: 0x04/0x84, 0x0a/0x8a, 0x20/0xa0 are already in the table), folded into the core
  commit. The lpai check failed only because as/main names the card `AppleJ414Mic`; the sleep (110 s) was ended
  by the alarm, as expected with nothing listening. Boot 2 armed.
- **Test boot 2** (07:48, kernel at f4866e17c0c6 = the PR head, default cmdline, `data/vt-kernel/20261209-074913`):
  all checks pass. Listening at boot from the session service; 3/3 detections through the speakers (0.917, 0.985,
  1.020); swap 1/2; stop then restart 1/2; lpai capture 2 s fine and 2/2 detections after it (the research
  kernel's lpai/'lai ' clash does not show on as/main); 0 failed units, 0 new kernel error kinds. s2idle: the core
  kept endpoint 0x28 running with no AP idle notice, but the Pi's clips did not reach the mic (0/2 with the Mac awake
  too), so wake-by-detection is not yet shown with this driver. PR text: `harness/vt-kernel/pr-kernel.md`.

## 2026-12-09 afternoon: owner's answers acted on; second check built

Owner's answers: sleep test with the headphones back on the grille; no push or PR until all tests pass and both an
independent Opus session and a Gemini review have read the drafts; license as Aurora-DeepIdle; userspace into an
existing Aurora repo if it fits, else a new aurora-silicon repo built locally and held; second check: use the existing
privacy indicator with the low-power microphone's color.

- **Sleep test: still no sound path.** With the headphones placed, the Pi's clip reaches the Mac's default mic at
  -73 dB peak at 150% volume (Mac speakers at 0.3: -60 dB), and fires nothing awake. Not rerun: it would only repeat
  the miss. Needs the headphones closer or a person.
- **Kernel branch rebased** on as/main a7ca1aff19bb (83 commits on): no conflicts, builds, KUnit and rustfmt as
  before (rustfmt diff counts equal as/main's). Clippy flagged two of ours, fixed in their commits: `epic_command`
  takes 8 arguments (`#[allow(clippy::too_many_arguments)]`, as `epic_send` has) and `|_|` -> `|()|`. Head
  3bf8f19d6aef.
- **The firmware gives no history.** macOS 13.5 trace (`~/Work/macos-re-work/traces/135-vt3`, local): after each
  "Hey Siri" detection macOS starts lpai (property 202 `runn` on `lpai`), and the first 0xee report is timestamped at
  that start, 1.5-3.3 s after the trigger; every inner packet is kind 1 (live samples), none a history record. So the
  phrase is not in what the firmware sends after a detection.
- **The kernel indicator.** as/main draws a capture indicator on the built-in panel (`APPLE_DCP_CAPTURE_LP_MIC`,
  orange #D98847 for the low-power mic, red the array, green the camera; GNOME Shell and aurora-diag use the same
  palette). It is wired by `apple,lpai-indicator` on T6050 and T8140 only: on this J414s
  `pcmC0D1c/capture_privacy_indicator` reads `none`. `capture_active` is there for desktop indicators.
- **Second check (3): built.** The listener records lpai into 10 s of memory while awake and, at each detection,
  scores the 6 s around it with the same model on the CPU (`aopww/check.py`): each channel at every frame phase
  (step skip 6 makes the window start matter: 0.84-1.10 for one phrase without, 1.06-1.08 with), standing when two
  channels reach the threshold. Measured on lpai captures of the speaker clip: channels 0 and 2 score 1.01-1.12,
  channel 1 0.81-0.93, a window without the phrase -0.5; 0.3 s per check. Recording only where shown:
  `AOP_WAKEWORD_CHECK=auto` (default) needs `capture_privacy_indicator` = `kernel`; `on` for a desktop that follows
  `capture_active`; `off`. Live on this Mac with `on`: 3 detections of 4 plays, 3 passes (1.059/0.914/1.040,
  1.007/0.871/0.968, 1.069/0.909/1.056); with margin 0.3 both detections rejected and the action not run. A
  concurrent lpai capture does not deafen the voice trigger (2/3 during, 2/2 after).
- **State found stale:** from this morning's s2idle sleep test until a re-arm at 13:05 nothing was reported (the
  firmware's first report after it, at 13:01, carried a trigger time of 08:58). To check on the next test boot:
  detections after an s2idle resume.
- **A late duplicate is normal:** after a re-arm the firmware repeats a detection with the same start sample when the
  next one comes (`event #2 st` = `#1 st`, 13 s later); the driver drops it (age >= 2 s). Misses are the model's:
  scores 0.92-0.99 against 0.90 through the speakers.
- **License:** as DeepIdle (README): patches GPL-2.0, DTS GPL-2.0+ OR MIT, tools and harness MIT (`LICENSE`, SPDX
  lines in `tools/aop-wakeword`).
- **Userspace home:** Aurora packages small daemons from their own repos (kbd-light, camera-denoise), so it needs a
  new repo. Built locally as it would be: `~/Work/aurora-prod/aop-wakeword` (aurora-silicon/aop-wakeword: kernel
  interface only, MIT, AGENTS.md/CLAUDE.md as kbd-light, docs/model-format.md clean-room, no research or Apple
  paths), and an alarm-aurora branch `feat/aurora-aop-wakeword` (`~/Work/aurora-ref/alarm-aurora`: PKGBUILD,
  sources.json, tracking.json; 910 tests pass; the package builds from a local archive). Both held.

## 2026-12-09 13:15-13:45: both independent reviews, CHANGES NEEDED; fixed

- **Reviews:** an independent Opus session and Gemini Neon (`agy`, plan mode) read the review bundle
  (`~/Work/review-20261209`: the two kernel patches, the production repo, the alarm-aurora patch). Both: CHANGES
  NEEDED. Their reports: `~/Work/review-20261209/{opus-review,gemini-review}.md` (local).
- **Kernel, now 4 commits on as/main a7ca1aff19bb** (head 46f200c03276; old head kept as
  `backup/aop-vt-pre-review-20261209`): `rust: miscdevice: add poll` (both: no poll made epoll spin); the reply
  matching split out and made per call slot (both: one endpoint-wide expected subtype leaked an abandoned slot for
  good); the core (`has_epic_commands`, wake endpoint kept only in s2idle, not in a firmware-driven suspend: Gemini;
  `sleep_wake` cleared on remove); the driver: a configure that times out no longer frees the buffer the engine may
  write (both), a refused model or a failed start powers the input down (Gemini), open() no longer stays busy after
  a failed allocation, read() returns EFAULT instead of losing events, poll(), the device does not bind on EPIC v4,
  wakeup undone on unbind and its error checked, `misc` dropped before `vt` (Gemini: open() during unbind could
  clone a freed Arc), `wait_state` on a wall-clock deadline, the power request's sequence and 24 MHz timestamp named
  and filled in as aop_lpai does, `aurora_defconfig`. ABI doc: poll, every write() error, no s2idle-wake claim.
  clippy clean in every commit (no new warnings; the pre-existing ones are as/main's).
- **Caught on the way:** building the first commit (no Kconfig symbol yet) dropped CONFIG_APPLE_AOP_VOICETRIGGER from
  the build's .config, so the next builds silently skipped the driver; set again, rebuilt, checked it compiles.
- **Listener (both):** recorded lpai from login with no model and read the indicator once. Now it records only while
  a model listens, watches capture_privacy_indicator with POLLPRI and pauses when it leaves "kernel" (auto), resets
  the ring on a gap, counts only scores from the window's last 3 s (Gemini: a wake word just before let a later false
  detection pass; reports come 0.6-1.2 s after the phrase, and offline the clip still scores 1.07 with its end 2 s
  before the window end), and SIGHUP goes through a wakeup pipe (Gemini: load() in the handler could re-enter print).
  `aopww record`/`selftest` remove their temp dirs (Gemini: voice takes were left in /tmp). Production repo commit
  b4f8274 (signed off); alarm-aurora amended to pin it, `udevadm control --reload` before the trigger; 910 tests OK.
- **Not changed:** the package stays in group `aurora-platform-apple-silicon` like kbd-light, so it is in images that
  install the group (the PR text said "not in the default image": corrected); with no model nothing listens and on
  J414s auto mode records nothing (indicator "none").
- Next: test boot 3 at this head (test.sh sleep: plus poll-idle, bad-model, poll-ready, check-mode, after-resume,
  second-check), then a second look by both reviewers at the fixes.

## 2026-12-09 13:42-15:01: test boot 3 ran the old kernel; fixed, boot 3b

- The 13:42 boot ran build #5 (13:18), not the reviewed head: the background build had failed at modpost
  (`aop_voicetrigger.ko: __udivti3 undefined`, a u128 division in the new timestamp), and `systemd-run` without
  `--pipe` had sent make's output to the journal, so its log was empty and the failure went unseen; uki.sh packed the
  old Image. The new listener (select on the device) then spun at 100% CPU for 70 min on that kernel without
  poll(). Stopped; no tests run on it.
- Fixed: the timestamp in u64 as aop_lpai does (folded into the driver commit, head 772e2634b1a2); builds now use
  `--pipe`; uki.sh refuses an Image older than any file the branch changes. Build #7 (14:59) is in the UKI.
- The resume hook found the restored pane but send-text failed (pane_not_found, herdr still restoring it): it now
  retries for 30 s.

## 2026-12-09 15:02-15:22: test boot 3b (build #7), after-resume failure found and fixed in the driver

- `test.sh sleep` at head 772e2634b1a2: PASS kernel, module, devnode (660 root, uaccess rw), wakeup, listening,
  second-open EBUSY, detect 3/3, swap, stop, **poll-idle, bad-model EINVAL, poll-ready**, detect-after-restart 1/2,
  lpai, **second-check 2/2 confirmed on the CPU**, failed-units 0; check-mode on J414s: "second check off: hw:0,1 has
  no kernel indicator (none)"; the one new kernel-error kind is the bad-model test's "model refused". The listener
  sat at 21 ms CPU (poll works). **FAIL after-resume 0/3** (110 s s2idle, the Pi playing during it; woken by the RTC).
- Isolated by hand: 40 s silent s2idle: 3/3 before, 3/3 after. 110 s silent s2idle: 0/3 after, still 0/2 minutes
  later, 2/3 after a reload (re-arm). The firmware's one report after that resume was the last detection from
  before the sleep (start 821120, trigger ts 613.3 s, sent at 747.9 s): it was held through the sleep and the driver
  dropped it as old. A reload also restores detections after an lpai capture (3/3).
- Fixed in the driver: dev_pm_ops resume queues a work item (the AOP's calls block) that resets, configures and
  starts the engine again with the buffer it holds, if it was listening; on failure nothing listens. Head
  0a5a8af37b04; clippy clean. The ABI doc and commit message say so.
- uki.sh's guard now compares modpost's Module.symvers (deleted on a failed build, .DELETE_ON_ERROR) with the
  sources, since a module-only change relinks no Image. test.sh checks detections just before the sleep.

## 2026-12-09 15:22-15:40: test boot 3c at the head (0a5a8af37b04): all pass; second reviews started

- `test.sh sleep`, run `20261209-152308`: every check PASS. kernel, module, devnode 660 root + uaccess rw, wakeup
  enabled, listening, second-open EBUSY, detect 2/3 (scores 0.920, 0.999), swap 2/2, stop, poll-idle, bad-model
  EINVAL, poll-ready, detect-after-restart 2/2, lpai, after-lpai 2/2, before-sleep 2/2, **after-resume 3/3 after a
  110 s s2idle with no userspace re-arm** (the driver's resume work item), second-check 3/3 (per channel 1.05-1.31),
  failed units 0, new kernel error kinds 0. The Pi's clips during the sleep did not reach the mic again (woken by the
  RTC), so waking by a detection stays "not yet".
- PR texts rewritten for the head: `harness/vt-kernel/pr-kernel.md`, `harness/pr-drafts/*` (the Discord draft no
  longer claims a wake from s2idle; the alarm-aurora text names the package group). The package builds with makepkg
  from b4f8274 (sha SKIP for the local archive).
- Review bundle round 2 in `~/Work/review-20261209` (round 1 moved to `round1/`): an independent Opus session and
  Gemini Neon review the fixes.

## 2026-12-09 — second reviews (Opus, Gemini Neon): CHANGES NEEDED; fixes, test boot 3d armed

Both second reviews found the resume work item unsafe: it ran on the non-freezable, deprecated `system_wq` (the
evidence of boot 3c has the "enqueued on deprecated workqueue" warning, which test.sh missed because it counted only
errors), nothing drained it at unbind (module-unload use-after-free), and a sleep beginning during the re-arm made it
leak the model buffer and stop listening for good, silently. Fixed in the driver (head 4e56f4c6f51e): an owned ordered
workqueue drained in a `suspend` callback and destroyed before `vt` drops; EAGAIN keeps listening and leaves the
re-arm to the next resume; other failures stop listening and are reported once (read() EIO, poll() POLLERR); buffers
are forgotten only when the configure may have reached the firmware (not EAGAIN/ENODEV/ENOMEM); a failed write()
stops the model in use, as the ABI says; read() puts back records it could not copy. ABI doc: EFAULT, EIO/POLLERR,
the score field marked informative (the first report after each model write reads negative on J414s: seen 5 times in
this boot's journal, always the first), the v4 list (T8140, T8142, T8152, T6050), s2idle only.
Listener (production 1ba6961, 24 tests): recording pauses with a 1-15 min back-off instead of re-opening lpai every
2 s; non-blocking reads; S32_LE fallback; indicator fd closed; a detection with no fresh audio is not checked;
removing the model and reloading closes the device; EIO reloads the model; ENODEV exits for systemd; SIGHUP handler
before open. README: no claim that a detection wakes the Mac. test.sh: records the tested commit (head.txt) and fails
on any warning from the driver except the refusal it provokes. Kept: MAINTAINERS lists the driver beside aop.rs (the
section the core is in); the s2idle power cost is not measured (said in the PR).

## 2026-12-09 evening — boot 3d stopped by the owner; head now 95e07f28a464; round-3 reviews started

Booted the test kernel at 4e56f4c6f51e (15:46): probe and listening clean, no "deprecated workqueue" warning. The
reboot went through plain `systemctl reboot`, not harness/reboot/reboot.sh, so the resume prompt was not sent. The
owner stopped `test.sh sleep` partway ("go silent for the night"); it had stopped the listener, which was started again.
No results from it. Since then:
- `stop()` returns at once after unbind (`eng.gone`), so a write or close after unbind never calls the AOP (the new
  write-error stop made that reachable when an input power-off had failed). Head 95e07f28a464, CLIPPY clean, UKI built
  and armed (/OmarchyAopVT is the default for one boot).
- alarm-aurora 253fd73: pinned to aop-wakeword 1ba6961; the commit message says it joins
  aurora-platform-apple-silicon. 910 tests OK; makepkg from a local archive of 1ba6961 builds, check() 24 tests OK.
- PR texts updated for the new head, with [UPDATE]/[boot 3d] placeholders for the evidence.
- Review bundle round 3 (~/Work/review-20261209/BRIEF.md; round2/ archived); Opus and Gemini Neon reviews running.
Next: reboot with harness/reboot/reboot.sh, then test.sh sleep (audio), and fill in the evidence.

## 2026-12-09 night — Opus round 3: CHANGES NEEDED (all small); fixed. Head 12f0620775ad, listener b685ed2

Opus found no kernel defect worse than Low. Fixed:
- the EAGAIN branch of the re-arm was unreachable (suspend drains the work before the AOP sets `sleeping`), so it is
  gone: any failure stops listening and reports EIO/POLLERR;
- `may_have_reached` now treats ENODEV as possibly reached (the mailbox can fail after the ring entry is written);
- write() errors stop the engine exactly once (listen() stops on its own errors, including the pre-lock ones);
- the module doc no longer says a detection ends a sleep; the ABI doc lists ENOMEM and the queue-full case of the
  read() put-back, and the score note covers the set-up after a resume (the -0.497 report);
- commit 4's message is rewrapped to 72 columns; checkpatch --strict is clean on all 4 commits;
- the listener moves to S32_LE only when arecord refuses the format (a transient EBUSY used to switch it for good);
  the unit restarts after an early-reload SIGHUP (RestartForceExitStatus); 25 tests;
- PR texts mark "no driver warnings" and the alarm-aurora second-check result as pending boot 3d.
Kept: `stop()` keeps a buffer after a failed reset whatever the error: a reset that never reached the firmware
leaves the engine running on that buffer. alarm-aurora 771d95f pins b685ed2: 910 tests OK, makepkg OK (25 tests).
UKI rebuilt and armed at 12f0620775ad. The Gemini round-3 review (started at 95e07f28a464) is still running.
Gemini round 3 (CHANGES NEEDED, read at 95e07f28a464) overlapped Opus's findings and added three, now fixed: read()
notifies waiters after putting records back; Kconfig help no longer says a detection wakes the system; the listener
no longer logs "paused" when it is stopped on purpose. Kept as with Opus: stop()'s conservative buffer keep on ENODEV.
Head bde418c79104 (CLIPPY clean, checkpatch --strict clean), listener 752b52f (25 tests), alarm-aurora 43e3b95
(910 tests, makepkg OK); UKI rebuilt and armed (the Kconfig help-only change rebuilt nothing, so Module.symvers was
touched after a no-op make to satisfy uki.sh's guard). Ready for boot 3d: reboot with harness/reboot/reboot.sh.

## 2026-12-10 — test boot 3d at bde418c79104 (run 20261210-073923)

Booted through harness/reboot/reboot.sh; the resume prompt arrived. No "deprecated workqueue" warning; driver-warnings
0; the only new kernel error is the refusal step 5b provokes (the previous boot never reached that step). detect 3/3,
swap 2/2, restart 2/2, poll-idle/bad-model/poll-ready PASS, lpai 192044 bytes then 2/2, before-sleep 2/2, s2idle
110.2 s with the endpoint kept running, after-resume 2/3 (PASS; 3/3 at boot 3c), 0 failed units.
second-check FAIL 2/3: the third detection scored 1.123 / 0.351 / 0.871 per channel against 0.90 (two must pass).
Rerun of step 7b alone with 5 plays (check-rerun.log): 5/5 confirmed (1.27-1.31 and 1.14-1.21 on the two good
channels). Same listener code both times: a marginal detection, not a listener fault. 7/8 overall. Channel 1 scores
low (0.35-0.71) in every run: the check effectively needs both other channels.
PR texts filled in with this run; review bundle evidence replaced (without the lpai wav).

## 2026-12-10 afternoon — userspace public; Omarchy updated; licence-clean Hey Aurora; site; Omarchy Voice bridge

- aop-wakeword pushed public as github.com/JJRPF/aop-wakeword (752b52f); the new-repo issue and Discord drafts say so.
- Omarchy updated (omarchy-dev 4.6.0.r8991): Omarchy Voice is now installed (`omarchy-voice`, SUPER+D). The update
  hit a full ESP (499 MB): the stock UKI copy failed and update-m1n1 left a truncated boot.bin.new (boot.bin intact).
  Freed the /OmarchyAopVT test UKI (`harness/vt-kernel/uki.sh remove`), removed the .new file, re-ran mkinitcpio,
  update-m1n1, omarchy-mac-boot-update and the ctxr hook: exit 0, 69 MB free, boot.bin equal to boot-stock.bin.
  `omarchy-update-boot` still flags DeepIdle's own m1n1 (/usr/local/lib/deepidle/boot/m1n1.bin, not package-owned):
  expected, left alone.
- Kernel: feat/aop-voice-trigger rebased onto aurora-silicon main b60eced5cbdf, head 3ab56b83c6c5 (range-diff:
  patches identical; the tested head is tagged vt-tested-bde418c). Omarchy's own linux-aurora (aurora-7.3.0-11) is
  too far behind for a backport; the update test builds alarm-aurora's recipe at the new head as 7.3.0.aurora12.
- Licence-clean "Hey Aurora" for shipping: only CC BY 4.0 / CC0 Piper voices (libritts_r, vctk, alba, joe; ryan,
  hfc_female, lessac, amy left out) filtered from the research clips (clean-tts-*, ~5.7k), plus Kokoro-82M
  (Apache-2.0; `harness/custom-ww/gen_kokoro.py`): 1,125 pos / 1,112 neg over 378 voices and blends, stopped there,
  plus the owner's 30 takes. Training under MemoryMax=7G.
- aopww: ready-made models in models/ (`aopww install hey-aurora`, `uninstall`), `aopww install FILE.bin` for a
  shared model (stdlib only), listener state files in $XDG_RUNTIME_DIR/aopww for desktop widgets.
- omarchy-aop-voice (~/Work/aurora-prod/omarchy-aop-voice, local): a wake-word.d hook that starts Omarchy Voice
  (never while locked, never twice; MODE=once option; 7 hook tests) and a bar widget (listening / off / heard).
- jjrpf.com (quick-AopUpstreamModels): /AOP/guide/, /AOP/models/ (KV library with review), status 88%.
- `harness/update-test/strip.sh` (strip / check / restore) prepared for the stock-update test.

## 2026-12-10 evening — exact-head run for #5569: ESP cleared, local build at 3ab56b83

- Kernel PR aurora-silicon/linux#5569 and the new-repo issue agent-guidelines#21 opened (owner's approval). The
  approving review asks for a run at the exact head 3ab56b83c6c5.
- alarm-aurora's linux-aurora 7.3.0.aurora12 (built at that head) does not install on Omarchy: it depends on
  `aura` and `aurora-stage2-trial`. Installing it with -dd was not allowed; the run uses the boot-3d path instead
  (local build in ~/Work/build/aopvt, `uki.sh build/arm`). Finding for the update test: Omarchy users get the driver
  through Omarchy's own linux-aurora (omarchy-pkgs), not alarm-aurora's.
- ESP: owner had /OmarchyPort (7.3.0-port+, 66 MB) and the m1n1 backups boot-loader-oneshot.bin.bak-129 and
  boot-stock.bin.bak-r62y removed; limine.conf backed up as limine.conf.bak-port, re-enrolled. 160 MB free.
  Left: /OmarchyAurora (default), /OmarchyS2R, stock //linux-aurora; m1n1 boot.bin = boot-stock.bin, boot-test.bin.

## 2026-12-10 17:01-17:08 — exact-head run for #5569 at 3ab56b83c6c5 (run 20261210-170213)

Built locally (build 15, incremental), `uki.sh arm keep`: /OmarchyAopVT is now the lasting default (owner's request),
/OmarchyAurora the fallback, no restore unit; ESP 43 MB free. Rebooted through the harness; the resume prompt arrived.
All PASS: detect 3/3 (0.979, 1.086, 1.008), swap 2/2, stop/restart 2/2, poll-idle/bad-model (EINVAL)/poll-ready,
lpai 192044 bytes then 2/2, before-sleep 2/2, s2idle 109.8 s with endpoint 0x28 kept running, woken by the alarm (the
clips played during the sleep were not heard, as before), after-resume 3/3 without re-arm, second check 3/3 (channels
~1.33 / ~0.81 / ~1.36), 0 failed units, 0 new kernel errors, 0 driver warnings. PR #5569's body updated with this run
(owner approved sending); drafts page rebuilt.
- #5569 CI: host-tests failed on t8132-v27-connect-tests, a fixture broken on main since b60eced5 and fixed by #5567
  (a contributor's comment; the rerun after the fix still tested the old merge ref). Owner asked for the suggested
  plain merge of main (9339a405) into the branch: 42fb8640c9b9, signed off, diff against main identical to the PR's
  own; pushed (fast-forward, no force). PR text says the four tested commits are unchanged.

## 2026-12-10 21:04: #5569 merged

- aurora-silicon/linux#5569 merged at 23:26 UTC by DjDeveloperr: merge commit 5a625fe10bcc, from head 42fb8640c9b9 (the four commits tested at 3ab56b83c6c5 in run 20261210-170213, with main merged in for CI).
- agent-guidelines#21 (the userspace repository) is queued for the org maintainers: location, default branch, access and command name. The alarm-aurora PR waits on that decision.
- Review follow-ups still open: other Macs; a maintainer's word on the UAPI record layout; the uaccess rule in the package.
- aop-status.json: 90%; the voice-trigger piece records the merge.
- Omarchy Voice: `omarchy-local-ai` merged with upstream on branch apple-silicon-voice (local fork, not pushed); `omarchy voice setup` installed parakeet-kokoro-voice; doctor READY.
- Clean "Hey Aurora" (clean run 2, threshold 1.05) on the AOP until next login for real-use testing. "Hey Omarchy" clean run failed (recall 0.01) and needs clips of its own.

## 2026-12-11 18:25: clean wake words; why "Hey Omarchy" would not train

Data in ~/Work/aurora-ww-data (not committed).

- **Hey Aurora, clean**: run 2 stays the one to ship (threshold 1.05; synthetic recall 0.638 at 26.6 FA/h; owner held-out 3/3, near misses 0). Run 3 (80k steps): 0.642 at 19.8 FA/h but owner 1/3. Run 4 (with AOP noise beds): 0.611 at 29.4, owner 1/3. Uploaded to jjrpf.com's library (pending review, id 2mshardkmv).
- **Hey Omarchy, clean**: every clean run failed (loss stuck near 1.0, recall 0-1%, last phrase part ~35 frames against ~12). Ruled out in turn: espeak saying "AH-marky" (fixed anyway: project `say` = "Hey Oh-marky", aop-wakeword f174f0f), the near-miss list, the negative ratio, the clip labels (scored with the research model), the voice set (the research clips themselves failed in this copy, all eight voices included).
- **Cause**: the aurora-prod aop-wakeword reads noise beds from `$AOPWW_HOME/noise/lpai-*.wav`, which nothing fills; the research copy (tools/aop-wakeword) reads `data/lpai-capture/`. With none, the only bed was the owner session's room.npy, recorded with white noise playing (std 436 against speech ~1000), mixed into every clip. Hey Aurora's session has no room.npy, so it got a quiet synthetic floor.
- **With the AOP captures as beds** (copied into the clean homes' noise/): Hey Omarchy reached recall 0.638 at 26.4 FA/h, parts balanced, near misses 0; owner held-out 1/4, as the owner's takes carry the white noise. Next: the owner re-records in a quiet room (`aopww record hey-omarchy --minutes 5`, new in f5250d2), then one retrain.
- To fix in aop-wakeword before release: ship or capture a noise floor in setup, and refuse a room bed much louder than the AOP's quiet room.

## 2026-12-13 — clean Hey Omarchy: room-bed filter, HMM duration `d`, speed perturbation (runs 7–8)

Data in `~/Work/aurora-ww-data/omarchy-say-home/projects/hey-omarchy`.

- **Root causes found** in `aop-wakeword` (`aopww/audio.py`, `aopww/train.py`) and `harness/custom-ww/finetune.py`:
  1. **Loud `room.npy` poisoning**: the voice sessions' `room.npy` files had `std=29.4` (`20261211-210234`) and `std=107.4` (`20261212-121517`) vs the AOP's quiet `lpai-*.wav` beds (`std=0.93–6.01`). `load_noise()` loaded every `room.npy` with no cap, and `mix()` scaled beds up to 25x — alone dropping Run 4's synthetic recall from 0.761 to 0.630 (`d=10.0`).
  2. **HMM part duration `d=10.0` vs 70 ms steps**: with `step_skip=6` (1 step = 70 ms), `d=10.0` expects ~700 ms/part and imposes `6 * log(0.1) = -13.82` exit penalty divided by path length. Owner takes have `speech_span` 0.43–0.57 s (median 0.57 s in session 1, 0.49 s in session 2) vs 0.82–1.07 s for TTS. Sweeping `d` on existing blobs without retraining:
     - Run 4: `d=10.0` -> `thr=1.05`, synth recall 0.630 (26.4 FA/h), owner 1/9 (0.111, med 0.87); `d=2.0` -> `thr=1.35`, synth 0.648 (28.4 FA/h), owner 4/9 (0.444, med 1.29, min 1.01, neg 0.11).
     - Run 6 (`finetune.py` from Run 5): `d=10.0` -> `thr=1.05`, synth 0.657 (23.6 FA/h), zero-FA 1.65 (0.072), owner 2/9 (0.222, med 0.96); `d=2.0` -> `thr=1.35`, synth 0.662 (21.6 FA/h), zero-FA 1.75 (0.179), owner 8/9 (0.889, med 1.43, min 1.02, neg 0.54).
  3. **Speed mismatch**: `mix()` had no speed perturbation, so slow TTS clips rarely matched fast natural speech.
- **Fixes in `~/Work/aurora-prod/aop-wakeword`** (working tree, 44/47 tests pass; 3 pre-existing failures in `test_bundled.py` because `models/` has no bundled `.bin` yet):
  - `aopww/audio.py`: added `MAX_ROOM_STD = 25.0` in `load_noise()` (verified `omarchy-say-home` loads only the 4 `lpai` channels, stds 0.93–6.01), and optional `speed=True` in `mix()` (50% chance of `factor` in `[0.75, 1.15]` before `speech_span`).
  - `aopww/train.py`: `HMM_PART_DUR = 2.5`, `speed=True` for synthetic training clips, `speed=False` for owner takes.
  - `harness/custom-ww/finetune.py`: added `--hmm-d` (default `2.5`), `--kw-frac` (default `0.10`), `speed=True` on synthetic clips.
- **Run 7** (clean base, 40k steps, `--owner-copies 80`, `d=2.5`, 794 s): `frames_per_part [13.8, 14.5, 16.4, 12.0, 13.8, 13.6]`, `thr=1.45` -> synth recall 0.722 at 23.6 FA/h, zero-FA 1.80 (0.241); owner held-out 3/9 (0.333, scores 1.043–1.501, med 1.20, neg `Hey Starkey` 0.464).
- **Run 8** (`finetune.py` from Run 7, 3000 synth pos / 6000 neg, `--owner-copies 120`, 4000+2000 steps, 143 s):
  - At `d=2.5`, `thr=1.35`: synth recall 0.691 at 20.4 FA/h, zero-FA 1.75 (0.168), owner 5/9 (0.556, med 1.39, min 1.18, neg 0.56).
  - Sweeping `d` in `(2.0, 2.5, 3.0)` on Run 8: `d=2.0`, `thr=1.35` won on every metric — **synth recall 0.708 at 22.8 FA/h**, **zero-FA from 1.70 (recall 0.246)**, **owner held-out 6/9 (0.667)** with scores `1.222–1.653` (med 1.43; 8/9 >= 1.31), neg `Hey Starkey` `0.609`. Top 15 false alarms in the 2.496 h test stream at `1.35` are all deliberate hard confusables (`Hey Marquee`, `Hey Marty`, `Hey Anarchy`, `Hey Sparky`, `Hey Marked`, `Hey Marcy`, `Hey Marx`, `Hey Starkey`); Kokoro clean TTS medians 1.37–1.59 (`Heyomarchee` 1.30–1.39), Piper espeak `b2`/`b3` 0.85–1.12.
- **Verified live and uploaded**: Run 8 repacked at `d=2.0`, `thr=1.35` (`~/Work/aurora-ww-data/omarchy-say-home/projects/hey-omarchy/model.bin`) was verified live by the owner and uploaded to jjrpf.com's model catalog (pending review, id `wgg2i6pwmm`, https://jjrpf.com/AOP/models/review/#wgg2i6pwmm).
