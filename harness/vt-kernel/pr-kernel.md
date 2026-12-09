Title: soc: apple: aop: add the voice trigger driver (/dev/aop-voicetrigger)

**What:** Exposes the AOP's on-chip wake-word detector as `/dev/aop-voicetrigger`: userspace writes a detection model, reads 32-byte detection records, and a detection can wake the Mac from suspend-to-idle. The AOP listens; the host never gets audio, only "heard it" events, and nothing listens unless a process holds the device open.
**Tested:** J414s (14" MacBook Pro, M2 Pro) at f4866e17c0c6, default cmdline: model loaded, 3/3 played wake words detected, model swap, stop/restart, lpai capture unaffected; 0 failed units, 0 new kernel errors.
**Risk:** one-way door (new UAPI: the device's read/write format, ABI doc included) · Macs whose AOP firmware offers the aop-voicetrigger service; the core reply-matching change touches every non-v4 AOP Mac.
**Not yet:** wake from s2idle by a detection with this driver (the core kept the endpoint running through the sleep, but the test sound did not reach the mic; the same mechanism woke this Mac 2.3 s after a detection in an earlier research build). Other Macs: needs runs on M1/M2/M3 machines with an AOP voice trigger. Deep sleep: the AOP does not hear (not addressed here).

<details><summary>Details</summary>

**Driver.** `aop_voicetrigger` binds by name to the `aop-voicetrigger` service device the AOP core already registers when the firmware announces the service (a new entry in `aop_services.rs`' DEVICES table), so there is no DT node and no per-Mac list.

- `write()`: the whole model in one write (≤ 40960 bytes). The driver resets the engine if it runs, configures it with the model in a 0xa000-byte coherent buffer on the AOP's DMA mapping (the firmware refuses smaller buffers for lack of resources), waits for the configured state, starts it, waits for the running state, and powers on the engine's input on the audio service.
- `read()`: 32-byte records (CLOCK_BOOTTIME ns, AOP trigger time µs, start sample, score as f32 bits, reserved); blocks, or EAGAIN with O_NONBLOCK; 16 kept, oldest dropped.
- `close()`: reset and input power down, so listening needs an open file. One opener (EBUSY).
- The device is 0600 root by default; a distribution adds a udev `uaccess` rule so the user at the seat can open it (like the microphones).
- Documentation/ABI/testing/dev-aop-voicetrigger describes the interface.

**Privacy.** No audio crosses to the host, and there is no capture: the detector runs on the AOP and only reports a detection. This matches macOS, which shows no microphone indicator for "Hey Siri" listening. The capture privacy indicator rules for lpai/hpai are untouched.

**Sleep.** While a model listens and the device may wake the system (`power/wakeup`, default enabled), the core keeps the voice trigger's endpoint running through a sleep and does not send the AP idle notice (on J414s the firmware crashed when told the AP is idle with an endpoint still running). Each detection is a hard wakeup event. `power/wakeup` = disabled restores the old sleep sequence exactly.

**Core changes** (first commit):
- A call's reply is also matched by the request's subtype with bit 7 set (0x23 → 0xa3), the convention the generic replies already follow (0x04/0x84, 0x0a/0x8a, 0x20/0xa0). Without it the voice trigger's start and reset time out. Not on EPIC v4 firmware.
- `epic_command()` (category 0x30 with an inline-argument length), `shared_buffer()`, `service(name)` and `set_sleep_wake()` on the AOP trait, with default bodies so the KUnit fake is unchanged.

**Known limitation.** Ending an lpai capture powers the shared input down on firmware where the two share it; on this kernel the voice trigger kept hearing afterwards (2/2), on an older research build it did not.
</details>

<details><summary>Evidence</summary>

J414s (MacBook Pro 14", M2 Pro, T6020), kernel 7.3.0-aopvt+ built from f4866e17c0c6 (aurora-silicon/linux main 53264f63c34e + 2 commits), LLVM=1, the shipped config plus `CONFIG_APPLE_AOP_VOICETRIGGER=m`, default command line (no test parameters). No SELinux on this install.

| Check | Result |
|---|---|
| probe | `aop_voicetrigger aop_voicetrigger.6.auto: engine state 0x72656479` (ready) |
| device | `/dev/aop-voicetrigger`, uaccess ACL for the seat user; `power/wakeup` enabled |
| load model (40960 bytes) | `listening (40960 byte model)` |
| second open | EBUSY |
| detection, 3 plays of a wake-word clip through the speakers | 3/3, scores 0.917, 0.985, 1.020 |
| model swap while listening, then 2 plays | reloaded, 1/2 |
| close (stop), then plays | no reports; restart, 1/2 |
| lpai capture after stop/start | 192044 bytes (2 s, 3 ch); 2/2 detections after it |
| s2idle 120 s (alarm), clip played from another machine | `Endpoint 0x28 keeps running as a wake source; no AP idle notice`; woke on the alarm: the clip did not reach the mic (0/2 with the Mac awake too) |
| failed units (system + user) | 0 |
| new kernel error kinds vs the previous boot | 0 |

Before the reply-matching fix (same tree otherwise), start and reset timed out: `Endpoint 0x28 dropped a message: category 0x20 subtype 0xa3`, `EPIC call 0x23 ... timed out after 5000 ms`.

Each commit builds on its own; `rustfmt` clean for the new file and the new code.
</details>
