# hv-aop: trace macOS driving the AOP voice trigger (step 1c)
- `make-trace-module.sh <aura>/proxyclient`: writes `hv/trace_aop_vt.py` (Aura's `trace_aop.py`, plus wakehint VERBOSE;
  aop-audio and aop-voicetrigger are VERBOSE upstream). All ring messages are dumped raw (TX with a backtrace).
- `hv-run-aop.sh [kernelcache] [tag]` on the Pi: waits for Aura on USB, runs the guest (default 13.5 22G74) under the
  hypervisor with that tracer, no sleep job, then reboots the Mac (back to Linux). Output `~/aop-voice/hv/<date>-<tag>/`.
- Before: Linux `sudo asahi-bless --next --set-boot macOS135 --yes` (DeepIdle `harness/hv/bless.sh next macOS135`) and a reboot.
- Phrases: `~/aop-voice/say.py` (pi-voice), logged with the same clock as console.txt.
- Decode: `python3 hv/trace_aop.py <console.txt>` replays a trace offline.
