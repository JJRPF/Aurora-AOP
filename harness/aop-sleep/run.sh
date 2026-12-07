#!/bin/bash
# AOP sleep test: does the armed wake word hear, and wake the Mac, while Linux is suspended?
#   [VT_SLEEP=bits] harness/aop-sleep/run.sh [SLEEP_S=240] [MODE=deep]
# VT_SLEEP (patch 0006, debugfs aop-voicetrigger/sleep; 0 = stock): 1 a detection is a wakeup event, 2 the voice
# trigger's endpoint is not stopped, 4 a deep sleep keeps DRAM up for the always-on side, 8 no AP idle notice.
# The Pi (core-node) plays "Hey Aurora" clips through the JLab headphones over the Mac's mic (left grille) during the
# sleep; a PMU-RTC alarm (rtc1) ends the sleep if nothing else does. Logs: data/aop-sleep/<stamp>/.
# Before: the clips must fire with the Mac awake (calibration). After: harness/aop-sleep/report.py <dir>.
set -u
SLEEP_S=${1:-240}; MODE=${2:-deep}; VT_SLEEP=${VT_SLEEP:-}
VTS=/sys/kernel/debug/aop-voicetrigger/sleep
REPO=$(cd "$(dirname "$0")/../.." && pwd); STAMP=$(date +%Y%m%d-%H%M%S); OUT=${OUTROOT:-$REPO/data/aop-sleep}/$STAMP; mkdir -p $OUT
PI="ssh -o BatchMode=yes -o IdentitiesOnly=yes -o ConnectTimeout=8 -i $HOME/.ssh/corenode_ed25519 jjrpfister@192.168.1.112"
SINK=bluez_output.58_75_12_05_92_25.1
PLAYS=${PLAYS:-"p2 p3 p2 p4 p2"}; FIRST=${FIRST:-60}; GAP=${GAP:-20}
echo "$STAMP mode=$MODE sleep=${SLEEP_S}s plays='$PLAYS' first=${FIRST}s gap=${GAP}s vt_sleep=${VT_SLEEP:-unset}" | tee $OUT/params.txt
if [ -n "$VT_SLEEP" ]; then
  echo "$VT_SLEEP" | sudo -n tee $VTS >/dev/null || { echo "cannot set $VTS (patch 0006 not loaded?)"; exit 1; }
  sudo -n cat $VTS > $OUT/vt_sleep.txt
fi
aopww status --json > $OUT/before.json
cat /sys/power/mem_sleep > $OUT/mem_sleep.txt
timeout 30 $PI "~/deepidle/mac-guard.sh hold 1200 >/dev/null 2>&1; ~/deepidle/pi-watch.sh start aop-sleep-$STAMP 2>&1 | tail -1" 2>/dev/null
# the Pi's schedule, on its own clock (the same as the Mac's to the second, checked before the run)
timeout 30 $PI "nohup bash -c 'sleep $FIRST; for c in $PLAYS; do echo \"\$(date +%s.%N) \$c\" >> ~/aop-voice/sleep-$STAMP.log; pw-play --target $SINK ~/aop-voice/clips/\$c.wav; sleep $GAP; done; echo \"\$(date +%s.%N) end\" >> ~/aop-voice/sleep-$STAMP.log' >/dev/null 2>&1 &" 2>/dev/null
T0=$(date +%s.%N); echo "$T0" > $OUT/t_start
[ "$MODE" = deep ] || echo s2idle | sudo -n tee /sys/power/mem_sleep >/dev/null
sudo -n rtcwake -d rtc1 -m no -s $SLEEP_S > $OUT/rtcwake.txt 2>&1
date +%s.%N > $OUT/t_suspend
sudo -n systemctl suspend --check-inhibitors=no   # owner-approved 2026-12-07: the test sleep (alarm-ended) overrides block inhibitors such as Omarchy Headless Mode
# wait for the resume
for i in $(seq 1 $(( SLEEP_S + 300 ))); do
  journalctl -k --since "@${T0%.*}" -o cat | grep -q "PM: suspend exit" && break; sleep 1
done
date +%s.%N > $OUT/t_back
[ "$MODE" = deep ] || echo deep | sudo -n tee /sys/power/mem_sleep >/dev/null
sleep 5
[ -n "$VT_SLEEP" ] && echo 0 | sudo -n tee $VTS >/dev/null
journalctl -k --since "@${T0%.*}" -o short-unix > $OUT/kernel.log
journalctl --since "@${T0%.*}" -o short-unix -u systemd-suspend -u systemd-logind > $OUT/suspend-units.log 2>&1
cat /sys/power/pm_wakeup_irq > $OUT/pm_wakeup_irq.txt 2>&1
sudo -n cat /sys/kernel/debug/wakeup_sources > $OUT/wakeup_sources.txt 2>&1
sudo -n cat /sys/kernel/debug/suspend_stats > $OUT/suspend_stats.txt 2>&1
aopww status --json > $OUT/after.json
sleep $(( FIRST + GAP * 6 > SLEEP_S ? FIRST + GAP * 6 - SLEEP_S : 0 ))
timeout 30 scp -q -o BatchMode=yes -o IdentitiesOnly=yes -i ~/.ssh/corenode_ed25519 \
  jjrpfister@192.168.1.112:aop-voice/sleep-$STAMP.log $OUT/pi-plays.log
echo "$OUT"
