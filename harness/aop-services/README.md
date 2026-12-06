# aop-services (T2)
Question: which EPIC services does the M2 Pro's AOP firmware announce? `aop.rs register_service()` binds only
`aop-audio`, `las` and `als`; every other announced name is dropped silently. If a voice-trigger service is announced
it appears here under its real name and endpoint.
Method: `patches/0001-aop-log-unhandled-epic-services.patch` logs each unhandled announcement with `dev_info!`.
Build the `aop` module out of tree, unload and reload it (or reboot), read `journalctl -k | grep 'unhandled AOP service'`.
**Needs your go-ahead: it replaces a loaded kernel module.** Patch is NOT compiled or tested (Rust-for-Linux build
not attempted); `self.dev` in `register_service` is assumed from other uses in the file.
Not run yet.
