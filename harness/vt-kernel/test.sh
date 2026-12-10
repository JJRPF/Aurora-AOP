#!/bin/bash
# vt-kernel: the aop_voicetrigger driver on hardware, run as jjr on the test kernel (uki.sh arm, then a reboot).
#   harness/vt-kernel/test.sh [sleep]     results in data/vt-kernel/<stamp>/ (summary.txt: one line per check)
# Detections are played through the Mac's speakers (a "Hey Aurora" clip, ~/.local/state/aurora-aop/vt-kernel/p2.wav,
# which fires 2/2 on the research kernel); with "sleep", an s2idle sleep (PMU-RTC alarm after 120 s) during which the
# Pi plays the clip through its headphones, which must lie over the Mac's left grille.
set -u
REPO=$(cd "$(dirname "$0")/../.." && pwd); STAMP=$(date +%Y%m%d-%H%M%S); OUT=$REPO/data/vt-kernel/$STAMP; mkdir -p $OUT
CLIP=$HOME/.local/state/aurora-aop/vt-kernel/p2.wav
AOPWW=$REPO/tools/aop-wakeword/bin/aopww
PI="ssh -o BatchMode=yes -o IdentitiesOnly=yes -o ConnectTimeout=8 -i $HOME/.ssh/corenode_ed25519 jjrpfister@192.168.1.112"
SINK=bluez_output.58_75_12_05_92_25.1
S=$OUT/summary.txt
res() { echo "$1 $2${3:+: $3}" | tee -a $S; }
dets_since() {  # new detections the listener logged since unix time $1
	journalctl --user -u aop-wakeword --since "@${1%.*}" -o cat | grep -c '^detection '
}
play() {        # $1 = times; through the Mac's speakers at 0.6, then the old volume
	local old; old=$(wpctl get-volume @DEFAULT_AUDIO_SINK@ | awk '{print $2}')
	wpctl set-volume @DEFAULT_AUDIO_SINK@ 0.6
	for _ in $(seq 1 "$1"); do pw-play "$CLIP"; sleep 4; done
	wpctl set-volume @DEFAULT_AUDIO_SINK@ "$old"
}
klog() { journalctl -k --since "@${1%.*}" -o short-precise | grep -iE "aop_voicetrigger|voicetrigger|apple_aop" ; }

uname -r > $OUT/uname.txt
{ git -C ~/Work/src/aop-vt log -1 --format='%H %s'; modinfo -F srcversion aop_voicetrigger; } > $OUT/head.txt 2>&1
# A packaged kernel (alarm-aurora's linux-aurora PKGBUILD, built at a pinned commit) also counts: record the pin.
PKGB=${AOP_VT_PKGBUILD:-$HOME/Work/build/pkg-linux-aurora/PKGBUILD}
case $(uname -r) in
	*-aopvt*) res PASS kernel "$(uname -r)";;
	*-ARCH) modinfo aop_voicetrigger >/dev/null 2>&1 || { res FAIL kernel "$(uname -r) has no aop_voicetrigger"; exit 1; }
		{ pacman -Q linux-aurora; grep -m1 '^_commit=' "$PKGB"; } >> $OUT/head.txt 2>&1
		res PASS kernel "$(uname -r) ($(pacman -Q linux-aurora 2>/dev/null), $(grep -m1 '^_commit=' "$PKGB" | cut -c1-20))";;
	*) res FAIL kernel "$(uname -r) is not the test kernel"; exit 1;;
esac
T=$(date +%s.%N)
journalctl -k -b -o short-precise | grep -iE "aop_voicetrigger|voicetrigger" > $OUT/probe.log
lsmod | grep -q '^aop_voicetrigger' && res PASS module loaded || res FAIL module "not loaded"
[ -c /dev/aop-voicetrigger ] && res PASS devnode "$(stat -c '%a %U' /dev/aop-voicetrigger)" || res FAIL devnode missing
getfacl -p /dev/aop-voicetrigger 2>/dev/null > $OUT/acl.txt
grep -q "^user:$USER:rw" $OUT/acl.txt && res PASS uaccess "$USER has rw" || res FAIL uaccess "$(tr '\n' ' ' < $OUT/acl.txt)"
W=$(ls /sys/bus/platform/devices/ | grep -m1 aop_voicetrigger)
[ -n "$W" ] && res PASS wakeup "$(cat /sys/bus/platform/devices/$W/power/wakeup)" || res FAIL wakeup "no platform device"

# 1. the session service holds the device with the installed model
systemctl --user is-active -q aop-wakeword || systemctl --user start aop-wakeword
sleep 2
journalctl --user -u aop-wakeword -b -o cat > $OUT/listener-boot.log
grep -q "^listening for" $OUT/listener-boot.log && res PASS listening "$(grep '^listening for' $OUT/listener-boot.log | tail -1)" \
	|| res FAIL listening "$(tail -2 $OUT/listener-boot.log | tr '\n' ' ')"

# 2. one opener at a time
python3 -c "
import os, errno
try:
    os.open('/dev/aop-voicetrigger', os.O_RDWR); print('opened')
except OSError as e:
    print(errno.errorcode[e.errno])" > $OUT/second-open.txt
[ "$(cat $OUT/second-open.txt)" = EBUSY ] && res PASS second-open EBUSY || res FAIL second-open "$(cat $OUT/second-open.txt)"

# 3. detections
T=$(date +%s.%N); play 3; sleep 2
N=$(dets_since $T); [ "$N" -ge 2 ] && res PASS detect "$N/3 plays" || res FAIL detect "$N/3 plays"
journalctl --user -u aop-wakeword --since "@${T%.*}" -o short-precise > $OUT/detect.log

# 4. a model swap while listening (SIGHUP: the same model written again), then detections again
T=$(date +%s.%N); systemctl --user reload aop-wakeword; sleep 3
journalctl --user -u aop-wakeword --since "@${T%.*}" -o cat | grep -q "^listening for" && res PASS swap reloaded || res FAIL swap "no listening line"
T=$(date +%s.%N); play 2; sleep 2
N=$(dets_since $T); [ "$N" -ge 1 ] && res PASS detect-after-swap "$N/2" || res FAIL detect-after-swap "$N/2"

# 5. closing stops listening: nothing is reported while the service is stopped; restarting arms again
T=$(date +%s.%N); systemctl --user stop aop-wakeword; sleep 2
klog $T > $OUT/stop.log
grep -qiE "warn|err|fail" $OUT/stop.log && res FAIL stop "$(grep -iE 'warn|err|fail' $OUT/stop.log | head -2 | tr '\n' ' ')" || res PASS stop "no warning"
T=$(date +%s.%N); play 2; sleep 2
journalctl -k --since "@${T%.*}" -o cat > $OUT/stopped-kernel.log
res INFO stopped "kernel log lines while stopped: $(wc -l < $OUT/stopped-kernel.log)"
# 5b. the device directly: poll() with nothing to read, a refused model, then poll() waking on a detection
MODEL=$(ls -1 ${XDG_RUNTIME_DIR:-/run/user/$(id -u)}/aopww/active.bin $HOME/.local/share/aopww/active.bin 2>/dev/null | head -1)
( sleep 4; play 2 ) &
python3 - "$MODEL" > $OUT/direct.txt 2>&1 <<'PY'
import errno, os, select, struct, sys
fd = os.open("/dev/aop-voicetrigger", os.O_RDWR | os.O_NONBLOCK)
model = open(sys.argv[1], "rb").read()
os.write(fd, model)
r, _, _ = select.select([fd], [], [], 1.5)
print("poll-idle", "PASS" if not r else "FAIL readable with nothing queued")
try:
    os.write(fd, b"\0" * 100); print("bad-model FAIL taken")
except OSError as e:
    print("bad-model", "PASS EINVAL" if e.errno == errno.EINVAL else "FAIL " + errno.errorcode[e.errno])
os.write(fd, model)
r, _, _ = select.select([fd], [], [], 14)
n = len(os.read(fd, 32 * 16)) // 32 if r else 0
print("poll-ready", f"PASS {n} record(s)" if n else "FAIL no detection within 14 s")
PY
wait
while read -r k v; do res ${v%% *} $k "${v#* }"; done < $OUT/direct.txt
systemctl --user start aop-wakeword; sleep 3
journalctl --user -u aop-wakeword --since "@${T%.*}" -o cat | grep -m1 "second check" > $OUT/check-mode.txt
res INFO check-mode "$(cat $OUT/check-mode.txt)"
T=$(date +%s.%N); play 2; sleep 2
N=$(dets_since $T); [ "$N" -ge 1 ] && res PASS detect-after-restart "$N/2" || res FAIL detect-after-restart "$N/2"

# 6. the low-power microphone after the voice trigger's input was powered down and up
LPAI=$(arecord -l | awk '/\[lpai|lpai \[/ {sub(":","",$2); print "hw:"$2","substr($8,1,1); exit}')
arecord -q -D "${LPAI:-hw:0,1}" -f S16_LE -r 16000 -c 3 -d 2 $OUT/lpai.wav 2> $OUT/lpai.err
[ "$(stat -c %s $OUT/lpai.wav 2>/dev/null || echo 0)" -gt 100000 ] && res PASS lpai "$(stat -c %s $OUT/lpai.wav) bytes" || res FAIL lpai "$(cat $OUT/lpai.err)"
# closing lpai powers the shared 'lai ' input down (aop_lpai); reload gives it back to the voice trigger
T=$(date +%s.%N); play 2; sleep 2; N=$(dets_since $T)
res INFO after-lpai "$N/2 detections after an lpai capture (0 = the input stayed off)"
systemctl --user reload aop-wakeword; sleep 3

# 7. sleep: a detection ends an s2idle sleep (the Pi plays; the alarm ends it otherwise)
if [ "${1:-}" = sleep ]; then
	T=$(date +%s.%N); play 2; sleep 2; N=$(dets_since $T)
	[ "$N" -ge 1 ] && res PASS before-sleep "$N/2" || res FAIL before-sleep "$N/2"
	T0=$(date +%s.%N)
	timeout 30 $PI "~/deepidle/mac-guard.sh hold 900 >/dev/null 2>&1; nohup bash -c 'sleep 45; for c in p2 p2 p2; do echo \"\$(date +%s.%N) \$c\" >> ~/aop-voice/vtk-$STAMP.log; pw-play --target $SINK ~/aop-voice/clips/\$c.wav; sleep 15; done' >/dev/null 2>&1 &" 2>/dev/null \
		|| res INFO sleep "Pi not reachable"
	cat /sys/power/mem_sleep > $OUT/mem_sleep.txt
	grep -q '\[s2idle\]' /sys/power/mem_sleep || echo s2idle | sudo -n tee /sys/power/mem_sleep >/dev/null
	sudo -n rtcwake -d rtc1 -m no -s 120 > $OUT/rtcwake.txt 2>&1 || sudo -n rtcwake -m no -s 120 >> $OUT/rtcwake.txt 2>&1
	sleep 10
	TS=$(date +%s.%N)
	sudo -n systemctl suspend --check-inhibitors=no
	for _ in $(seq 1 400); do journalctl -k --since "@${T0%.*}" -o cat | grep -q "PM: suspend exit" && break; sleep 1; done
	TB=$(date +%s.%N)
	journalctl -k --since "@${T0%.*}" -o short-unix > $OUT/sleep-kernel.log
	cat /sys/power/pm_wakeup_irq > $OUT/pm_wakeup_irq.txt 2>&1
	sudo -n cat /sys/kernel/debug/wakeup_sources > $OUT/wakeup_sources.txt 2>&1
	sleep 50
	timeout 30 scp -q -o BatchMode=yes -o IdentitiesOnly=yes -i ~/.ssh/corenode_ed25519 \
		jjrpfister@192.168.1.112:aop-voice/vtk-$STAMP.log $OUT/pi-plays.log 2>/dev/null
	ENTRY=$(grep -m1 "PM: suspend entry" $OUT/sleep-kernel.log | awk '{print $1}')
	EXIT=$(grep -m1 "PM: suspend exit" $OUT/sleep-kernel.log | awk '{print $1}')
	FIRSTPLAY=$(head -1 $OUT/pi-plays.log 2>/dev/null | awk '{print $1}')
	res INFO sleep "entry ${ENTRY:-?} exit ${EXIT:-?} first-play ${FIRSTPLAY:-?} (slept $(python3 -c "print(round(${EXIT:-0}-${ENTRY:-0},1))" 2>/dev/null)s; alarm at 120 s)"
	grep -iE "aop_voicetrigger|keeps running as a wake source|Endpoint 0x28" $OUT/sleep-kernel.log > $OUT/sleep-aop.log
	journalctl --user -u aop-wakeword --since "@${T0%.*}" -o short-unix > $OUT/sleep-listener.log
	N=$(grep -c ' detection ' $OUT/sleep-listener.log); res INFO sleep-detections "$N while asleep or right after"
	# after the resume, with no re-arm from userspace: the driver sets the engine up again itself
	T=$(date +%s.%N); play 3; sleep 2; N=$(dets_since $T)
	[ "$N" -ge 2 ] && res PASS after-resume "$N/3 detections, no userspace re-arm" || res FAIL after-resume "$N/3 detections, no userspace re-arm"
	journalctl -k --since "@${T0%.*}" -o cat | grep -E "VoiceTrig|aop_voicetrigger" > $OUT/after-resume-fw.log
fi

# 7b. the second check, live: the listener from this checkout (numpy from the research venv), recording lpai
VPY=$REPO/harness/custom-ww/.venv/bin/python
if [ -x "$VPY" ]; then
	systemctl --user stop aop-wakeword; sleep 1
	AOP_WAKEWORD_CHECK=on AOP_WAKEWORD_ACTION=/bin/true timeout 45 $VPY -u $REPO/tools/aop-wakeword/system/aop-wakeword-listen > $OUT/check.log 2>&1 &
	sleep 12; play 3; sleep 8; wait
	systemctl --user start aop-wakeword; sleep 2
	D=$(grep -c '^detection ' $OUT/check.log); P=$(grep -c '^second-check pass' $OUT/check.log)
	[ "$D" -ge 1 ] && [ "$P" = "$D" ] && res PASS second-check "$P/$D detections confirmed on the CPU" \
		|| res FAIL second-check "$P/$D confirmed ($(grep -m1 'second check' $OUT/check.log))"
fi

# 8. regression: failed units and kernel errors of this boot against the previous boot's
systemctl --failed --no-legend > $OUT/failed-units.txt
systemctl --user --failed --no-legend > $OUT/failed-user-units.txt
NF=$(cat $OUT/failed-units.txt $OUT/failed-user-units.txt | grep -c .)
[ "$NF" = 0 ] && res PASS failed-units 0 || res FAIL failed-units "$NF: $(cat $OUT/failed-units.txt $OUT/failed-user-units.txt | awk '{print $1}' | tr '\n' ' ')"
norm() { sed -E 's/^[^:]*: //; s/[0-9a-f]{8,}/X/g; s/[0-9]+/N/g' | sort -u; }
journalctl -k -b 0 -p err -o short | norm > $OUT/kerr-this.txt
journalctl -k -b -1 -p err -o short | norm > $OUT/kerr-prev.txt
comm -23 $OUT/kerr-this.txt $OUT/kerr-prev.txt > $OUT/kerr-new.txt
NE=$(grep -c . $OUT/kerr-new.txt)
[ "$NE" = 0 ] && res PASS kernel-errors "0 new" || res INFO kernel-errors "$NE kinds not in the previous boot (see kerr-new.txt)"
# the drivers' own warnings: any but the refusal step 5b provokes fails
journalctl -k -b 0 -p warning -o cat | grep -E "aop_voicetrigger|\[aop_voicetrigger\]" \
	| grep -v "model refused" > $OUT/kwarn-driver.txt
NW=$(grep -c . $OUT/kwarn-driver.txt)
[ "$NW" = 0 ] && res PASS driver-warnings 0 || res FAIL driver-warnings "$NW (see kwarn-driver.txt)"
$AOPWW --json status > $OUT/status.json 2>&1
echo "$OUT"
