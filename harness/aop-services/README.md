# aop-services (T2)
Question: which EPIC services does the M2 Pro's AOP firmware announce? `aop.rs register_service()` binds only
`aop-audio`, `las` and `als`; every other announced name is dropped silently. If a voice-trigger service is announced
it appears here under its real name and endpoint.
Method: `patches/0001-aop-log-unhandled-epic-services.patch` logs each unhandled announcement with `dev_info!`.
Build the `aop` module out of tree, unload and reload it (or reboot), read `journalctl -k | grep 'unhandled AOP service'`.
**Needs your go-ahead: it replaces a loaded kernel module.** Patch is NOT compiled or tested (Rust-for-Linux build
not attempted); `self.dev` in `register_service` is assumed from other uses in the file.
Not run yet.

2026-12-05: the patch was rebased on the live source (`~/Work/src/linux-port`, `register_service()` in `aop.rs`, names in `aop_services.rs`); `patch --dry-run -p1` applies, not compiled.
Risk of the reload: unloading `aop` needs `snd_soc_aop` free (PipeWire holds it), and `remove()` keeps the AOP down until reboot if the firmware does not acknowledge the shutdown. Plan it as a reboot test: build, install the module, reboot, read `journalctl -k -b | grep 'AOP service'`.

2026-12-05 21:15 installed for the reboot:
- Built `aop.ko` from `~/Work/src/linux-port` with the patch (then reverted the tree), checked all 124 undefined symbols against `/proc/kallsyms`, installed stripped to `/lib/modules/7.3.0-port+` (sha256 c68e8421...). Original: `data/aop-services/backup/aop.ko.orig-20261205-1813` (sha256 53f9976f...).
- `aop` is in the default UKI's initramfs, so the UKI was rebuilt with Aurora-DeepIdle `harness/usbtest/stage-main-uki.sh build` + `install` (same kernel and cmdline, verified): UKI a16daaea, previous d272cb52 in `/var/lib/deepidle/esp-backup`.
- After the reboot: `harness/aop-services/after-reboot.sh`.
- Rollback: `sudo install -m644 data/aop-services/backup/aop.ko.orig-20261205-1813 /lib/modules/7.3.0-port+/kernel/drivers/soc/apple/aop.ko && sudo depmod 7.3.0-port+`, then `sudo bash .../stage-main-uki.sh rollback` (old UKI and hash back). Other limine entries were not touched.

2026-12-05 21:18 T2 result (`data/aop-services/20261205-212024/`): unbound services `wakehint` 0x25 ch 0x10000001, `cma` 0x2c ch 0x1000000c, `SPUApp` 0x20 ch 0x10000000,
`aop-voicetrigger` 0x28 ch 0x1000000e. Health OK (drivers, lpai capture, IIO als/las). The patched module stays installed.
