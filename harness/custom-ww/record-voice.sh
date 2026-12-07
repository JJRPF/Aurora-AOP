#!/bin/bash
# record-voice.sh: record the owner's voice for the "Hey Aurora" model: 30 short timed takes, prompts on screen.
# Takes go to ~/Work/aurora-ww-data/owner-<time>/ (local only, never committed): take-NN.wav + prompts.tsv.
# The wake listener is paused while recording (the AOP keeps detecting and logging, so each take also tests the
# model that is armed) and resumed at the end.
set -u
OUT=${1:-$HOME/Work/aurora-ww-data/owner-$(date +%Y%m%d-%H%M%S)}
SRC=${AOP_REC_SOURCE:-omarchy_asahi_mic}
mkdir -p "$OUT"

pos=("Hey Aurora|normal voice" "Hey Aurora|normal voice" "Hey Aurora|normal voice" "Hey Aurora|normal voice"
     "Hey Aurora|normal voice" "Hey Aurora|normal voice" "Hey Aurora|quietly" "Hey Aurora|quietly"
     "Hey Aurora|a bit louder" "Hey Aurora|a bit louder" "Hey Aurora|quickly" "Hey Aurora|quickly"
     "Hey Aurora|slowly" "Hey Aurora|slowly" "Hey Aurora|turned away from the laptop"
     "Hey Aurora|turned away from the laptop" "Hey Aurora|from about 2 m away" "Hey Aurora|from about 2 m away"
     "Hey Aurora|casually, as if mid-task" "Hey Aurora|casually, as if mid-task")
neg=("Hey Laura|normal voice" "Hey Ora|normal voice" "Aurora|normal voice" "Hey Nora|normal voice"
     "Hey Siri|normal voice" "Hey there|normal voice" "Okay, let's get started|normal voice"
     "What's the weather like today?|normal voice" "I'm going to make some coffee|normal voice"
     "Hey, are you there?|normal voice")
mapfile -t takes < <( { for p in "${pos[@]}"; do echo "pos|$p"; done; for n in "${neg[@]}"; do echo "neg|$n"; done; } | shuf )

clear
cat <<EOF
Recording your voice for "Hey Aurora": ${#takes[@]} takes, about 3 minutes.

Each take: the phrase and how to say it appear, then "SPEAK NOW" for 3 seconds.
Say exactly the phrase shown, once. Some takes are NOT "Hey Aurora": say those as shown too.
Stay quiet between takes. Ctrl-C stops (takes already recorded are kept).

Saving to $OUT
EOF
read -rp "Press Enter to start... "
systemctl --user stop aop-vt-listen 2>/dev/null
trap 'systemctl --user start aop-vt-listen 2>/dev/null' EXIT
printf "take\tkind\ttext\tstyle\tstart_unix\n" > "$OUT/prompts.tsv"
i=0
for t in "${takes[@]}"; do
  i=$((i + 1)); IFS='|' read -r kind text style <<< "$t"
  clear
  printf "\n  Take %d of %d\n\n  Say:   \e[1m%s\e[0m\n  How:   %s\n\n" "$i" "${#takes[@]}" "$text" "$style"
  sleep 2
  f=$(printf "%s/take-%02d.wav" "$OUT" "$i")
  start=$(date +%s.%N)
  timeout 4.2 pw-record --target "$SRC" --rate 16000 --channels 1 --format s16 "$f" 2>/dev/null &
  sleep 0.5
  printf "  \e[1;32m>>> SPEAK NOW <<<\e[0m\n"
  wait
  printf "%d\t%s\t%s\t%s\t%s\n" "$i" "$kind" "$text" "$style" "$start" >> "$OUT/prompts.tsv"
  printf "  done\n"; sleep 0.8
done
clear
echo "All ${#takes[@]} takes recorded in $OUT. Thank you! You can close this window."
