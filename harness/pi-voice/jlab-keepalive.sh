#!/bin/bash
# Keep the JLab Studio Pro (on the Mac's mic, played from the Pi) connected and awake: reconnect when it drops,
# and stream continuous -70 dBFS noise to it so it never idles into auto-off. Pi user service jlab-keepalive.
MAC=${JLAB_MAC:-58:75:12:05:92:25}
SINK="bluez_output.${MAC//:/_}.1"
LOG=$HOME/aop-voice/keepalive.log
log() { echo "$(date '+%F %T') $*" >> "$LOG"; }
[ -f $HOME/aop-voice/hiss.wav ] || $HOME/aop-voice/venv/bin/python - <<'PY'
import wave, os, random, struct
p = os.path.expanduser("~/aop-voice/hiss.wav"); a = 32768 * 10 ** (-70 / 20)
with wave.open(p, "wb") as w:
    w.setnchannels(2); w.setsampwidth(2); w.setframerate(48000)
    w.writeframes(b"".join(struct.pack("<hh", int(random.gauss(0, a)), int(random.gauss(0, a))) for _ in range(48000 * 10)))
PY
player=""
while true; do
    if ! bluetoothctl info "$MAC" 2>/dev/null | grep -q "Connected: yes"; then
        [ -n "$player" ] && kill $player 2>/dev/null; player=""
        timeout 20 bluetoothctl connect "$MAC" >/dev/null 2>&1 && log "connected" || { sleep 15; continue; }
        sleep 3
    fi
    if [ -z "$player" ] || ! kill -0 $player 2>/dev/null; then
        # loop the 10 s hiss forever on the headphone sink
        ( while true; do pw-play --target "$SINK" $HOME/aop-voice/hiss.wav || exit 1; done ) &
        player=$!; log "keepalive stream started on $SINK"
    fi
    sleep 10
done
