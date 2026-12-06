#!/usr/bin/env bash
# T1: does the AOP "lpai" (Low-Power Microphone) PCM capture real audio, and in what format?
# Userspace capture only: no module reload, no kernel change, no register writes by us.
# The snd-soc-aop driver itself configures the AOP when the PCM opens (normal driver use).
# Usage: run.sh [seconds]   Output: data/lpai-capture/<timestamp>/
set -u
SECS=${1:-5}
OUT="$(dirname "$0")/../../data/lpai-capture/$(date +%Y%m%d-%H%M%S)"
mkdir -p "$OUT"
{
  echo "date: $(date -Is)"; echo "kernel: $(uname -r)"
  echo "--- cards"; cat /proc/asound/cards
  echo "--- hw params of lpai (card 0 dev 1)"; arecord -D hw:0,1 --dump-hw-params -d 1 /dev/null 2>&1
  echo "--- pipewire holders of hpai"; fuser -v /dev/snd/pcmC0D0c 2>&1
} > "$OUT/env.txt" 2>&1
# Format discovery comes from the dump above; try the common formats until one opens.
# The driver offers only S16_LE, 3 ch, 16 kHz (T1, 2026-12-05); the loop is kept in case that changes.
for fmt in S16_LE S32_LE; do for ch in 3 1 2; do
  f="$OUT/lpai-${fmt}-${ch}ch.wav"
  if arecord -D hw:0,1 -f "$fmt" -c "$ch" -r 16000 -d "$SECS" "$f" >"$OUT/arecord-${fmt}-${ch}.log" 2>&1; then
    echo "OK $fmt ${ch}ch 16k" | tee -a "$OUT/result.txt"
    python3 "$(dirname "$0")/analyse.py" "$f" 2>&1 | tee -a "$OUT/result.txt"
    exit 0
  fi
done; done
echo "no format opened; see arecord-*.log and env.txt" | tee -a "$OUT/result.txt"; exit 1
