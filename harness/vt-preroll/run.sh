#!/bin/bash
# vt-preroll: does the low-power mic (lpai), opened right after an AOP detection, deliver the phrase itself
# (buffered history) or only what follows? Each detection: 3 s of lpai capture, started at once.
# Usage: run.sh <seconds to watch>   (someone says the wake word a few times meanwhile)
set -u
OUT=${OUT:-$HOME/dev/Aurora-AOP/data/vt-preroll/$(date +%Y%m%d-%H%M%S)}; mkdir -p "$OUT"
END=$(( $(date +%s) + ${1:-300} )); n=0
journalctl -k -f -n0 -o short-precise | while read -r line; do
  [ "$(date +%s)" -gt $END ] && break
  case "$line" in *"aop-voicetrigger report subtype 0xc5"*) ;; *) continue;; esac
  n=$((n+1)); f="$OUT/det-$n.wav"
  arecord -q -D hw:AppleJ414HPAI,1 -f S16_LE -r 16000 -c 3 -d 3 "$f" 2>"$OUT/det-$n.err" &
  echo "$(date +%T.%N | cut -c1-12) detection $n -> $f" | tee -a "$OUT/log"
  echo "$line" >> "$OUT/reports"
  wait
done
