#!/bin/bash
# Pi side of an AOP voice-trigger trace (Aurora-AOP step 1c): run a macOS guest under Aura's hypervisor with the AOP
# tracer (trace_aop_vt.py), no sleep job. The Mac must be booting Aura on that volume (Linux:
# DeepIdle harness/hv/bless.sh next macOS135, then reboot), the Pi's USB-A cabled to the Mac's DFU port.
#   hv-run-aop.sh [kernelcache] [tag]     default kernelcache: 13.5 (22G74)
# RUNTIME=<s> caps the run (default 1800). Output: ~/aop-voice/hv/<date>-<tag>/ (console.txt, hv.log, run.txt).
# Phrases said during the run are logged by say.py to ~/aop-voice/said.log, same clock as console.txt.
set -eu
KC=$(readlink -f "${1:-$HOME/deepidle/hv/kernelcache-13.5-22G74.macho}"); TAG=${2:-vt}
AURA=$HOME/deepidle/aura; OUT=$HOME/aop-voice/hv/$(date +%Y%m%d-%H%M%S)-$TAG; DEV=${M1N1DEVICE:-/dev/m1n1}
mkdir -p "$OUT"
[ -f "$AURA/proxyclient/hv/trace_aop_vt.py" ] || bash "$HOME/aop-voice/make-trace-module.sh" "$AURA/proxyclient"
echo "$(date '+%F %T') waiting for $DEV (Aura proxy)" | tee "$OUT/run.txt"
for _ in $(seq ${WAIT:-300}); do [ -e "$DEV" ] && break; sleep 1; done
[ -e "$DEV" ] || { echo "no $DEV after ${WAIT:-300} s: Aura did not come up on USB" | tee -a "$OUT/run.txt"; exit 1; }
cd "$AURA/proxyclient"
echo "$(date '+%F %T') starting the guest: $(basename "$KC")" | tee -a "$OUT/run.txt"
# Phrases through the headphones on the Mac's mic: after SPEAK_AFTER s (time to set up Siri), every SPEAK_EVERY s,
# "Hey Siri" x3 then one control phrase. SPEAK=0 disables. Logged to ~/aop-voice/said.log (same clock as console.txt).
speaker=""
if [ "${SPEAK:-1}" = 1 ]; then
    ( sleep ${SPEAK_AFTER:-360}; n=0
      while true; do n=$((n + 1))
          "$HOME/aop-voice/say.py" "Hey Siri" --repeat 3 --gap 10 --tag "$TAG-r$n-heysiri" >> "$OUT/said.txt" 2>&1
          sleep 10
          "$HOME/aop-voice/say.py" "Hey, what time is it?" --tag "$TAG-r$n-control" >> "$OUT/said.txt" 2>&1
          sleep ${SPEAK_EVERY:-180}
      done ) &
    speaker=$!
fi
timeout ${RUNTIME:-1800} python3 -u tools/run_guest.py -l "$OUT/hv.log" -m hv/trace_aop_vt.py "$KC" -- \
    "debug=0x14e serial=3 apcie=0xfffffffe -enable-kprintf-spam wdt=-1 clpc=0" \
    < /dev/null 2>&1 | while IFS= read -r l; do printf '%(%T)T %s\n' -1 "$l"; done > "$OUT/console.txt"
rc=${PIPESTATUS[0]}; [ "$rc" = 0 ] || echo "run_guest exit $rc" | tee -a "$OUT/run.txt"
[ -n "$speaker" ] && { pkill -P $speaker 2>/dev/null; kill $speaker 2>/dev/null; }
sleep 2
if [ -e "$DEV" ]; then
    timeout 60 python3 tools/reboot.py >> "$OUT/run.txt" 2>&1 && echo "rebooted the Mac" | tee -a "$OUT/run.txt" \
        || echo "reboot via proxy failed: the Mac needs the power key" | tee -a "$OUT/run.txt"
fi
echo "$(date '+%F %T') done" | tee -a "$OUT/run.txt"
