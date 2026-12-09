Repo: aurora-silicon/alarm-aurora (branch feat/aurora-aop-wakeword; after aurora-silicon/aop-wakeword exists and the kernel PR has merged)
Title: aurora-aop-wakeword: package the AOP wake word

**What:** Adds `aurora-aop-wakeword`, built from aurora-silicon/aop-wakeword: the session listener for the kernel's `/dev/aop-voicetrigger` (enabled by user preset; it listens only once the user installs a wake word) and `aopww`, which makes wake words. Not added to the default image.
**Tested:** J414s: the package builds from the pinned commit (`make check` passes in `check()`), installs the listener, unit, udev rule and license; the repository's tests pass (910). On the Mac: the listener at the same commit held the model, 3/3 detections, second check 3/3.
**Risk:** two-way door · Macs with the AOP voice trigger (the unit is skipped without the device).
**Not yet:** the source checksum (set once the repo exists: `updpkgsums`).

<details><summary>Details</summary>

- Pinned in `sources.json` and tracked in `tracking.json` (manual merges), like aurora-kbd-light.
- optdepends: python-numpy and alsa-utils for the second check; libnotify for the "Heard" notification; uv and pipewire for making wake words.
</details>
