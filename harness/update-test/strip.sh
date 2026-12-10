#!/bin/bash
# update-test: take this Mac back to stock Aurora Omarchy for the wake word, reversibly.
#   sudo bash strip.sh strip      move every wake-word file (research harness, /usr/local install, user units,
#                                 aopww's home) into $BK, remove the /OmarchyAopVT test kernel entry, and make
#                                 the stock linux-aurora entry (//linux-aurora) the default
#   sudo bash strip.sh check      what is left (expect nothing), the default entry, the running kernel
#   sudo bash strip.sh restore    put everything back from $BK and the default back to /OmarchyAurora
# Kept: the aop-resume post-boot hook (the reboot harness), data/ and ~/Work, other projects' kernels.
set -eu
[ "$(id -u)" = 0 ] || { echo "run with sudo"; exit 1; }
U=jjr; UH=/home/$U; BK=/var/lib/aurora-aop-strip; ESP=/boot/efi; CONF=$ESP/limine.conf
SYS=(/usr/local/bin/aop-vt-arm /usr/local/bin/aop-vt-call /usr/local/bin/aop-wakeword-listen
     /usr/local/bin/aop-wake-action /usr/local/lib/aop-wakeword /etc/systemd/user/aop-wakeword.service
     /etc/systemd/system/aop-vt-arm.service /etc/udev/rules.d/70-aop-voicetrigger.rules /var/lib/aurora-aop)
USR=($UH/.local/bin/aop-vt-call $UH/.local/bin/aopww $UH/.local/bin/aop-vt-listen $UH/.local/bin/aop-wake-action
     $UH/.config/systemd/user/aop-wake.service $UH/.config/systemd/user/aop-vt-mic.service
     $UH/.config/systemd/user/aopww-boot-check.service $UH/.config/systemd/user/aop-vt-listen.service
     $UH/.config/systemd/user/graphical-session.target.wants/aop-vt-listen.service
     $UH/.config/systemd/user/graphical-session.target.wants/aop-wakeword.service
     $UH/.local/share/aopww)
ucmd() { runuser -u $U -- env XDG_RUNTIME_DIR=/run/user/$(id -u $U) "$@"; }
default_to() {  # limine numbers every /entry line (sub-entries too) from 1 in file order
	local n; n=$(awk -v n="$1" '/^[ \t]*\/+/ { i++; s=$0; sub(/^[ \t]*\/+\+?/, "", s); sub(/[ \t]+$/, "", s); if (s == n) { print i; exit } }' $CONF)
	[ -n "$n" ] || { echo "no limine entry named $1"; exit 1; }
	sed -i "s/^default_entry:.*/default_entry: $n/" $CONF
	limine-enroll-config >/dev/null
	echo "default_entry $n ($1)"
}
left() {
	for p in "${SYS[@]}" "${USR[@]}"; do [ -e "$p" ] || [ -L "$p" ] && echo "  left: $p"; done
	find /usr/local /etc/systemd /etc/udev $UH/.config/systemd $UH/.local/bin \( -iname '*aop-v*' -o -iname '*wakeword*' \
		-o -iname '*aopww*' -o -iname 'aop-wake*' \) 2>/dev/null | sed 's/^/  found: /'
	ls -d /usr/lib/modules/*aopvt* 2>/dev/null | sed 's/^/  modules: /' || true
	true
}
case "${1:-}" in
strip)
	mkdir -p $BK
	ucmd systemctl --user stop aop-wakeword.service aop-vt-listen.service aop-wake.service aop-vt-mic.service 2>/dev/null || true
	systemctl disable --now aop-vt-arm.service 2>/dev/null || true
	for p in "${SYS[@]}" "${USR[@]}"; do
		[ -e "$p" ] || [ -L "$p" ] || continue
		mkdir -p "$BK$(dirname "$p")"; mv "$p" "$BK$p"; echo "moved $p"
	done
	systemctl daemon-reload; ucmd systemctl --user daemon-reload; udevadm control --reload
	if [ -x /home/$U/dev/Aurora-AOP/harness/vt-kernel/uki.sh ] && grep -q '^/OmarchyAopVT' $CONF; then
		bash /home/$U/dev/Aurora-AOP/harness/vt-kernel/uki.sh remove
	fi
	default_to linux-aurora
	echo "$(date '+%F %T') stripped on $(uname -r)" >> $BK/log
	left
	;;
check)
	echo "running $(uname -r); $(grep '^default_entry' $CONF)"
	[ -d /usr/lib/modules/7.3.0-aopvt+ ] && [ "$(uname -r)" != 7.3.0-aopvt+ ] && rm -rf /usr/lib/modules/7.3.0-aopvt+ \
		&& echo "removed the 7.3.0-aopvt+ modules"
	left
	lsmod | grep -E 'aop_voicetrigger' || echo "  aop_voicetrigger not loaded"
	ls -l /dev/aop-voicetrigger 2>/dev/null || echo "  no /dev/aop-voicetrigger"
	;;
restore)
	[ -d $BK ] || { echo "nothing to restore"; exit 1; }
	for p in "${SYS[@]}" "${USR[@]}"; do   # whole items back, owners and modes as they were
		[ -e "$BK$p" ] || [ -L "$BK$p" ] || continue
		if [ -e "$p" ] || [ -L "$p" ]; then echo "kept the current $p (its old copy stays in $BK)"; continue; fi
		mv "$BK$p" "$p"; echo "restored $p"
	done
	systemctl enable aop-vt-arm.service 2>/dev/null || true
	systemctl daemon-reload; ucmd systemctl --user daemon-reload; udevadm control --reload
	default_to OmarchyAurora
	echo "$(date '+%F %T') restored on $(uname -r)" >> $BK/log
	;;
*) echo "usage: $0 strip|check|restore"; exit 1 ;;
esac
