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
# ROUNDS=<n> (0 = until the end) ends the run SETTLE s (default 30) after the last round.
# Phrases through the headphones on the Mac's mic: after SPEAK_AFTER s (time to set up Siri), every SPEAK_EVERY s,
# "Hey Siri" x3 then one control phrase. SPEAK=0 disables. Logged to ~/aop-voice/said.log (same clock as console.txt).
speaker=""
if [ "${SPEAK:-1}" = 1 ]; then
    ( sleep ${SPEAK_AFTER:-360}; n=0
      while [ "${ROUNDS:-0}" = 0 ] || [ $n -lt "${ROUNDS:-0}" ]; do n=$((n + 1))
          "$HOME/aop-voice/say.py" "Hey Siri" --repeat 3 --gap 10 --tag "$TAG-r$n-heysiri" >> "$OUT/said.txt" 2>&1
          sleep 10
          "$HOME/aop-voice/say.py" "Hey, what time is it?" --tag "$TAG-r$n-control" >> "$OUT/said.txt" 2>&1
          [ "${ROUNDS:-0}" != 0 ] && [ $n -ge "${ROUNDS:-0}" ] && break
          sleep ${SPEAK_EVERY:-180}
      done
      sleep ${SETTLE:-30}; touch "$OUT/speech.done" ) &
    speaker=$!
fi
# End of run: ask the live hypervisor session to reboot the Mac (flag + SIGINT, see trace_aop_vt.inc.py); only if that
# fails, kill run_guest and try tools/reboot.py.
export AOP_REBOOT_FLAG=$OUT/reboot.flag; rm -f "$AOP_REBOOT_FLAG"
python3 -u tools/run_guest.py -l "$OUT/hv.log" -m hv/trace_aop_vt.py "$KC" -- \
    "debug=0x14e serial=3 apcie=0xfffffffe -enable-kprintf-spam wdt=-1 clpc=0" \
    < /dev/null > >(while IFS= read -r l; do printf '%(%T)T %s\n' -1 "$l"; done > "$OUT/console.txt") 2>&1 &
guest=$!
for _ in $(seq ${RUNTIME:-1800}); do kill -0 $guest 2>/dev/null || break; [ -e "$OUT/speech.done" ] && break; sleep 1; done
rebooted=0
if kill -0 $guest 2>/dev/null; then
    echo "$(date '+%F %T') $([ -e "$OUT/speech.done" ] && echo "phrases done" || echo "runtime over"): reboot through the hypervisor" | tee -a "$OUT/run.txt"
    touch "$AOP_REBOOT_FLAG"; kill -INT $guest
    for _ in $(seq 60); do kill -0 $guest 2>/dev/null || break; sleep 1; done
    if kill -0 $guest 2>/dev/null; then kill $guest; sleep 2; kill -9 $guest 2>/dev/null
    elif grep -q "aurora-aop\] reboot requested" "$OUT/console.txt"; then rebooted=1; echo "rebooted the Mac (hypervisor)" | tee -a "$OUT/run.txt"; fi
else
    wait $guest; echo "run_guest exited by itself: $?" | tee -a "$OUT/run.txt"
fi
[ -n "$speaker" ] && { pkill -P $speaker 2>/dev/null; kill $speaker 2>/dev/null; } || true
sleep 2
if [ $rebooted = 0 ] && [ -e "$DEV" ]; then
    timeout 60 python3 tools/reboot.py >> "$OUT/run.txt" 2>&1 && echo "rebooted the Mac" | tee -a "$OUT/run.txt" \
        || echo "reboot via proxy failed: the Mac needs the power key" | tee -a "$OUT/run.txt"
fi
echo "$(date '+%F %T') done" | tee -a "$OUT/run.txt"
