Title: soc: apple: aop: add the voice trigger driver (/dev/aop-voicetrigger)

**What:** Exposes the AOP's on-chip wake-word detector as `/dev/aop-voicetrigger`: userspace writes a detection model, then reads (or polls for) 32-byte detection records. The AOP does the listening and sends the host only "heard it" events, never audio. Nothing listens unless a process holds the device open.
**Tested:** J414s (14" MacBook Pro, M2 Pro) at 3ab56b83c6c5, the four commits on main b60eced5cbdf, default cmdline. Current main was merged in afterwards (42fb8640c9b9) only for a CI run with the host-test fix from #5567; the four commits are unchanged.
- model load; detections 3/3, 2/2, 2/2;
- poll, a refused model (EINVAL), model swap, stop/restart, an lpai capture;
- detections after a 110 s s2idle: 3/3, no userspace re-arm (2/3 at the pre-rebase head bde418c79104, the same patches);
- 0 failed units; no kernel errors or warnings from the driver except the refusal the test provokes.
**Risk:** one-way door (new UAPI: the device's write/read/poll interface, ABI doc included) · Macs whose AOP firmware offers the aop-voicetrigger service, except on EPIC v4 firmware, where the driver does not bind. The reply-matching commit touches every non-v4 AOP Mac.
**Not yet:**
- **Waking from s2idle by a detection with this driver:** not shown. The test sound played during the sleep did not reach the mic; an earlier research build woke this Mac 2.3 s after a detection.
- **Other Macs:** needs runs on M1/M2/M3 machines with an AOP voice trigger, including one or more without it, to show the reply matching leaves them alone.
- **Deep sleep:** the AOP does not hear on J414s, and its endpoint stops as before.
- **Power:** what keeping the endpoint running through s2idle costs has not been measured.

<details><summary>Details</summary>

Four commits:

1. **`rust: miscdevice: add poll`.** A `poll` callback for Rust misc devices, mirroring how the ioctl callback reaches the file's private data. Without it, `epoll` on such a device always reports it readable.
2. **`soc: apple: aop: match a reply in its call's own subtype`.**
   - Some services answer a call with the request's subtype with bit 7 set (0x23 → 0xa3, 0x22 → 0xa2). The core dropped such replies as unknown, so the voice trigger's start and configure timed out.
   - Each call slot now records its own reply subtype. A reply is accepted in that subtype only when its echoed tag names that slot, so a late reply to an abandoned call still frees its slot and completes no other call.
   - The generic replies are matched exactly as before. EPIC v4 firmware, which echoes no tag, is untouched.
3. **`soc: apple: aop: commands, shared buffers and wake sources for children`.** New methods on the AOP trait, with default bodies so the KUnit fake is unchanged:
   - `epic_command()` (category 0x30 with an inline-argument length), and `has_epic_commands()`;
   - `shared_buffer()`;
   - `service(name)`;
   - `set_sleep_wake()`: in suspend-to-idle only, the wake source's endpoint keeps running and the AP idle notice is not sent. On J414s the firmware crashed when told the AP was idle with an endpoint running. A firmware-driven suspend stops every endpoint as before.
4. **`soc: apple: aop: add the voice trigger driver`.** `aop_voicetrigger` binds by name to the `aop-voicetrigger` service device the core registers when the firmware announces the service (an entry in `aop_services.rs`), so there is no DT node and no per-Mac list.
   - `write()`: the whole model in one write (≤ 40960 bytes).
     - The driver resets the engine if it runs, configures it with the model in a 0xa000-byte coherent buffer (the firmware refuses smaller buffers), starts it, and powers on its input on the audio service.
     - On any error nothing listens, including the model in use before.
     - A configure that may have reached the firmware (a timeout) leaves its buffer allocated, so the firmware never writes into freed memory; one that failed before the request was queued frees it.
   - `read()`: 32-byte records (CLOCK_BOOTTIME ns, AOP trigger time µs, start sample, score as f32 bits, reserved). It blocks, or returns EAGAIN with O_NONBLOCK. Records it cannot copy stay queued (EFAULT if none could be). 16 records are kept, and the oldest is dropped first. The score field is informative: on J414s the first report after each set-up of the engine (a model write, or the set-up after a resume) reads negative.
   - `poll()`: POLLIN when a record is queued; POLLERR when the engine could not be set up again after a resume (read() then fails once with EIO); POLLERR|POLLHUP once unbound.
   - `close()`: resets the engine and powers its input down. One opener at a time (EBUSY).
   - After a system resume, a work item sets the engine up again with the model it holds. Without that, J414s reported nothing after a 110 s s2idle (after 40 s it still did). It runs on the driver's own ordered workqueue: suspend drains it first, unbind destroys it. A failure stops listening and is reported through read() (EIO, once) and poll() (POLLERR).
   - Engine states are polled every 20 ms against a 2 s wall-clock deadline: no report announces a state change.
   - The misc registration is dropped before the shared state on unbind, and the wakeup capability is undone.
   - `CONFIG_APPLE_AOP_VOICETRIGGER=m` is added to `aurora_defconfig` and `asahi.config`.
   - Documentation/ABI/testing/dev-aop-voicetrigger lists the interface and the `write()` errors.
   - MAINTAINERS: the driver and its ABI doc are listed beside `drivers/soc/apple/aop.rs`, in the section that already holds the AOP core; happy to move them to a section of their own.
   - The device node is root's; a udev `uaccess` rule (shipped by the userspace package) gives the user at the seat access, as for the microphones.

**Privacy.** No audio crosses to the host and nothing is captured: the detector runs on the AOP and only reports a detection, as with "Hey Siri" on macOS. The capture privacy indicator rules for lpai/hpai are untouched. The optional userspace second check (aurora-silicon/aop-wakeword) re-scores a detection on the CPU from an lpai capture. It records only while a model listens, and by default only where the kernel shows the low-power mic's indicator, so it records nothing on J414s unless the user turns it on.

**Sleep.** While a model listens and the device may wake the system (`power/wakeup`, enabled by default), the core keeps the voice trigger's endpoint running through s2idle, and each detection is a hard wakeup event. Setting `power/wakeup` to disabled restores the old sleep sequence exactly.

**Known limitation.** Ending an lpai capture can power the shared input down. This boot heard 2/2 detections after one; an earlier boot heard 0/2 and 1/2, and writing the model again restored it.
</details>

<details><summary>Evidence</summary>

**Setup:** J414s (MacBook Pro 14", M2 Pro, T6020).
- Kernel 7.3.0-aopvt+ built from 3ab56b83c6c5 (aurora-silicon/linux main b60eced5cbdf + the 4 commits above), LLVM=1.
- The shipped config plus `CONFIG_APPLE_AOP_VOICETRIGGER=m`; default command line (no test parameters). No SELinux on this install.
- Results: `harness/vt-kernel/test.sh sleep`, run `20261210-170213` at 3ab56b83c6c5 (the tested commit is recorded in it); the earlier run `20261210-073923` at bde418c79104, before the rebase, gave the same results except where noted.

| Check | Result |
|---|---|
| probe | `aop_voicetrigger aop_voicetrigger.6.auto: engine state 0x72656479` (ready) |
| device | `/dev/aop-voicetrigger`, uaccess ACL for the seat user; `power/wakeup` enabled |
| load model (40960 bytes) | `listening (40960 byte model)` |
| second open | EBUSY |
| detections, 3 plays of a wake-word clip through the speakers | 3/3, scores 0.979, 1.086, 1.008 (threshold 0.90) |
| model swap while listening, then 2 plays | 2/2 |
| close (stop), then plays | no reports; restart, 2/2 |
| poll with nothing queued (1.5 s) | not readable |
| a 100-byte invalid model | EINVAL; the real model then listens again |
| poll while 2 clips play | readable, 1 record |
| lpai capture after stop/start | 192044 bytes (2 s, 3 ch); 2/2 detections after it |
| just before the sleep | 2/2 |
| s2idle 110 s (RTC alarm), clips played from another machine during it | `Endpoint 0x28 keeps running as a wake source; no AP idle notice`; woken by the alarm (the clip did not reach the mic) |
| after the resume, no userspace re-arm | 3/3 (2/3 before the rebase) |
| userspace second check, live | 3/3 confirmed on the CPU (two of three channels above 0.90 each time); before the rebase 7/8, the eighth a marginal detection |
| failed units (system + user) | 0 |
| kernel errors and warnings from the driver | only the refusal the invalid model provokes (`model refused: retcode 0xe00002be`) |

**Before the fixes in this branch:**
- Before the reply matching (same tree otherwise), start and reset timed out: `Endpoint 0x28 dropped a message: category 0x20 subtype 0xa3`, `EPIC call 0x23 ... timed out after 5000 ms`.
- Before the resume re-arm (build 772e2634b1a2): after a 110 s s2idle, 0/3, and still 0/2 minutes later. The firmware's one report after the resume was the last detection from before the sleep, 134 s late. After a 40 s s2idle, 3/3.

**Build checks:** every commit builds on its own with `CLIPPY=1` and adds no warnings. `rustfmt` is clean for the new file and the new code. The core's KUnit tests were not run.
</details>
