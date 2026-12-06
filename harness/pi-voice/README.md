# pi-voice: speak test phrases into the Mac's mic from the Pi
The JLab Studio Pro headphones lie over the Mac's microphones, connected by Bluetooth to the Pi (`core-node`), so phrases
can be played while the Mac runs macOS under the hypervisor (Linux down).
- `jlab-keepalive.sh` + `jlab-keepalive.service` (Pi user service, lingering): reconnects the headphones and streams
  -70 dBFS noise so they never auto-off. Log: `~/aop-voice/keepalive.log`.
- `say.py "Hey Siri" --repeat 5 --gap 8 --tag <run>`: Piper TTS (local, `en_US-lessac-medium`, `en_GB-alan-medium`), played
  to the headphones; each play logged to `~/aop-voice/said.log` with the Pi's clock, the same clock as `hv-run.sh`'s console.
- Deploy: copy both scripts to `~/aop-voice/` on the Pi, the unit to `~/.config/systemd/user/`; Piper in `~/aop-voice/venv`.
