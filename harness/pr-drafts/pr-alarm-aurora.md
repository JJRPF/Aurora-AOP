Repo: aurora-silicon/alarm-aurora (branch feat/aurora-aop-wakeword; after aurora-silicon/aop-wakeword exists and the kernel PR has merged)
Title: aurora-aop-wakeword: package the AOP wake word

**What:** Adds `aurora-aop-wakeword`, built from aurora-silicon/aop-wakeword:
- the session listener for the kernel's `/dev/aop-voicetrigger`, enabled by user preset. It listens only once the user installs a wake word; without one nothing listens or records.
- `aopww`, which makes wake words.

It joins `aurora-platform-apple-silicon` like aurora-kbd-light, so images that install that group get it.
**Tested:** J414s:
- **Build:** with the pinned commit (752b52f) as a local archive, since the repo does not exist yet, the package builds with makepkg, its `check()` passes (aop-wakeword's `make check`, 25 tests), and it installs the listener, unit, udev rule and license. alarm-aurora's own tests pass (910).
- **On the Mac,** with the listener at that commit and the kernel PR's head:
  - it held the model, with detections 2/3, 2/2 and 3/3 after a 110 s s2idle [UPDATE from boot 3d];
  - with `AOP_WAKEWORD_CHECK=on`, the second check confirmed 3/3 [UPDATE from boot 3d: last shown with b4f8274];
  - in the default `auto` mode it records nothing on J414s, which has no kernel indicator for that mic.
**Risk:** two-way door · Macs with the AOP voice trigger (the unit is skipped without the device).
**Not yet:** the source checksum (set once the repo exists: `updpkgsums`).

<details><summary>Details</summary>

- Pinned in `sources.json` and tracked in `tracking.json` (manual merges), like aurora-kbd-light.
- `post_install` reloads the udev rules before triggering the device, so the seat user gets access without a reboot.
- optdepends: python-numpy and alsa-utils for the second check; libnotify for the "Heard" notification; uv and pipewire for making wake words.
</details>
