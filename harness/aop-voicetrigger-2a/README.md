# 2a: macOS's configure + start, replayed from Linux

Question: with nothing but the 8-byte configure and a start (trace 135-vt3), does the AOP's own first pass detect
"Hey Siri" under Linux, that is, is the model already in the firmware?

Patch: `patches/0002-aop-voicetrigger-replay.patch` (on top of `0001-aop-log-unhandled-epic-services.patch`):
- when the AOP announces `aop-voicetrigger`, a work item sends, 2 s later and 0.5 s apart: get state, configure (0x100),
  get state, start, get state x2 (`aop-voicetrigger tx ...` in the kernel log);
- every entry on that channel is logged raw (`aop-voicetrigger rx type T len N: [..]`) instead of being decoded as EPIC.

Build: the running kernel (`7.3.0-port+ #1 Sat Dec 5 22:52`) was built by the S2R work in `~/Work/src/row-main`
(branch fix/apple-sio-crashed-sleep), not `~/Work/src/linux-port`; its `aop.ko` is the stock driver (the T2 logging
module was replaced then). So the module is built there: apply 0001 + 0002, `make LLVM=1 drivers/soc/apple/aop.ko`,
strip, revert the tree. 135 undefined symbols, all in `/proc/kallsyms`. (Building rebuilt row-main's Rust crate objects
`rust/*.o`; same symbols, but a later full make there will relink vmlinux.)

Files (`data/aop-voicetrigger-2a/`): `aop.ko.2a` (sha256 8c8541cc...), `aop.ko.installed-20261205-2258` (the module
installed now, sha256 df16f928..., = row-main's stock build).

Install (needs the owner's go; reboots):
    sudo install -m644 data/aop-voicetrigger-2a/aop.ko.2a /lib/modules/7.3.0-port+/kernel/drivers/soc/apple/aop.ko
    sudo depmod 7.3.0-port+
    sudo bash ~/dev/Aurora-DeepIdle/GH-5-S2R-DjNaeemPaths/harness/usbtest/stage-main-uki.sh build   # then: install
    reboot
After the boot: `journalctl -k -b | grep -E 'aop-voicetrigger|AOP service'`, then say "Hey Siri" near the Mac and look
for `rx type 0 len 56` lines (trigger packets: event number at byte 8, start/end sample at 0x20/0x24).
Rollback: install `aop.ko.installed-20261205-2258` the same way, depmod, `stage-main-uki.sh rollback` (or build + install).
Risk: the replay sends raw entries the stock driver never sends; if the firmware rejects or crashes on them, the AOP's
other services (ALS, lid angle, lpai mic) may be down for that boot. The rollback restores them.

## Result 2026-12-06 17:12: the AOP firmware crashed on the first request (rolled back)
- The announce arrived (`aop-voicetrigger on endpoint 0x28 channel 0x1000000e`), 2 s later the first get state was
  written (24-byte payload, QE type 0) and acked by the doorbell; the AOP then crashed:
  `RTKit: co-processor has crashed`, `assert: [EndpointAdapter.cpp:109] <0x1010734> 0x18` (0x18 = our payload length),
  RTKit-2062.141.1.debug, mac14jaop AppleSPUFirmwareBuilder-427.100.4. Log: `data/aop-voicetrigger-2a/20261206-1712-boot/`.
- After the crash the configure got ENODEV; lpai capture (hw:0,1) gone, aop-wake failed, IIO las ENODEV.
- Rolled back at 17:2x (files only, effective next boot): stock module df16f928 reinstalled + depmod,
  `stage-main-uki.sh rollback` -> UKI 37b05e59, its initramfs checked to carry df16f928.
- Likely cause: the trace's ring dumps do not show whole entries. Linux decodes the 0x28 service announce as an EPIC
  message (>= 92 bytes), but the trace shows that same first RX entry as 40 bytes with a cut name (`aop-voic` + other
  bytes), so the 24-byte "requests" replayed here are probably fragments of larger (EPIC-framed?) messages. To settle
  before any new replay: dump each entry's raw queue header (magic, size, channel, type) and the full payload, plus the
  ring's bufsize/block size, in the next macOS trace; and/or read the kext's send path (AppleSPUAppInterface).

## v2 (patch 0003, replaces 0002): EPIC calls, a debugfs call file, reports logged
Why: every service in the 135-vt3 trace shows the same short framing (16-byte header + body), including aop-audio,
which Linux drives with EPIC: macOS 13.5 negotiates another framing than Linux. The bodies match Aura's EPIC calls
(m1n1/fw/aop/ipc.py): `[0, key]` = GetProperty (subtype 0xa; key 1 IS_READY -> retcode + FourCC state), wakehint `[0]`
returned a HID descriptor = GetHIDDescriptor (subtype 1). So under Linux the voice-trigger service takes EPIC calls; the
subtypes of macOS's configure (`[0, 0, 0x100, 0]`) and start (`[0]`) are not in the trace and have to be found.
- At announce + 2 s: GetProperty(IS_READY) via `epic_call_ret` (as aop_las), logged.
- `/sys/kernel/debug/aop-voicetrigger/call` (root): write `<subtype hex> <reply len> <u32 hex>...` -> one call, logged
  as `aop-voicetrigger call subtype .. [..] -> retcode .. reply ..`. Example: `echo "a 8 0 1" > .../call`.
- Reports (category REPORT) on the channel: logged as `aop-voicetrigger report subtype .. len ..: [..]`.
- The raw (non-EPIC) writes of v1 are gone. Module `aop.ko.2a-v2` sha256 e5bd4f5b..., 143 symbols resolved.
User side (`harness/aop-vt/`): `aop-vt-listen` (user service) follows the kernel log and runs `aop-wake-action`
(notification "Heard" + `omarchy-hook wake-word "" aop-hey-siri`) per report, 2 s apart. The CPU stand-in `aop-wake`
(openWakeWord "hey jarvis") is disabled (owner, 2026-12-06).

## v3 (patch 0004): works, state `runn`
- configure is an EPIC COMMAND (category 0x30) 0x22 with `{retcode, rxbuf 0, txbuf DVA, rxlen 0, txlen}`; the model is
  the en-US `rtblob_1_0.bin` zero-padded to 0xa000 (unpadded: 0xe00002be). start = 0x23 [0]. Replies 0xa2/0xa3.
- Install: aop.ko.2a-v3 + depmod + `stage-main-uki.sh build && install`; model at /var/lib/aurora-aop/vt-model.bin
  (local only); `harness/aop-vt/aop-vt-arm` -> /usr/local/bin, `aop-vt-arm.service` (system), `aop-vt-mic.service` and
  `aop-vt-listen.service` (user).
- Rollback: as above (stock module aop.ko.installed-20261205-2258), and `systemctl disable aop-vt-arm`,
  `systemctl --user disable --now aop-vt-mic aop-vt-listen`.
