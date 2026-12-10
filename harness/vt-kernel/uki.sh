#!/bin/bash
# vt-kernel: boot the aop_voicetrigger kernel (~/Work/src/aop-vt, built in ~/Work/build/aopvt) for one test, then
# come back to the default entry (/OmarchyAurora) by itself.
#   sudo bash uki.sh build     modules_install + depmod, initramfs, UKI with the default UKI's cmdline (verified)
#   sudo bash uki.sh arm       UKI on the ESP, limine entry /OmarchyAopVT made the default, restore unit enabled
#   sudo bash uki.sh arm keep  the same, but it stays the default (no restore unit); /OmarchyAurora is the fallback
#   sudo bash uki.sh restore   default back to /OmarchyAurora (the restore unit runs this on the next boot)
#   sudo bash uki.sh remove    restore + delete the entry, the UKI and the test kernel's modules
# The restore unit runs in the first boot that reaches multi-user, whatever kernel booted, so one test boot
# is all /OmarchyAopVT ever gets. A test kernel that never reaches userspace is left at the limine menu by hand:
# pick "OmarchyAurora" there.
set -eu
[ "$(id -u)" = 0 ] || { echo "run with sudo"; exit 1; }
SRC=/home/jjr/Work/src/aop-vt; OBJ=/home/jjr/Work/build/aopvt
ESP=/boot/efi; CONF=$ESP/limine.conf; NAME=OmarchyAopVT
OUT=$ESP/EFI/Linux/omarchy_linux-aurora-aopvt.efi; LIVE=$ESP/EFI/Linux/omarchy_linux-aurora-main.efi
B=/var/lib/aurora-aop/vt-kernel; BAK=$B/limine-backup; UNIT=/etc/systemd/system/aopvt-restore-default.service
mkdir -p $B $BAK
die() { echo "vt-kernel: $*"; exit 1; }
krel() {
	KREL=$(cat $OBJ/include/config/kernel.release)
	case $KREL in *-aopvt*) ;; *) die "kernel.release is $KREL: not the -aopvt build (would clash with the running modules)";; esac
}
default_to() {  # limine numbers every /entry line from 1 in file order (limine-default.sh)
	local n; n=$(awk -v n="$1" '/^[ \t]*\/+/ { i++; s=$0; sub(/^[ \t]*\/+\+?/, "", s); sub(/[ \t]+$/, "", s); if (s == n) { print i; exit } }' $CONF)
	[ -n "$n" ] || die "no limine entry named $1"
	sed -i "s/^default_entry:.*/default_entry: $n/" $CONF
	limine-enroll-config >/dev/null
	echo "default_entry $n ($1)"
}
drop_entry() {
	python3 - $CONF $NAME <<'PY'
import re, sys
p, n = sys.argv[1:]
t = re.sub(r'(?m)^/%s\n(?:[ #].*\n)*?# --- %s end\n\n?' % (n, n), '', open(p).read())
open(p, 'w').write(t)
PY
}

case "${1:-}" in
build)
	krel; D=$B/build; rm -rf $D; mkdir -p $D
	[ -s $OBJ/arch/arm64/boot/Image ] || die "no Image: build the kernel first"
	# a failed build leaves the last outputs: modpost's Module.symvers, written as a build of Image and modules
	# ends (a module-only change relinks no Image), must be newer than every file this branch changes
	NEWEST=$( (git -C $SRC diff --name-only as/main; git -C $SRC ls-files -m) | sort -u | sed "s|^|$SRC/|" \
		| xargs -r stat -c %Y 2>/dev/null | sort -n | tail -1)
	[ $(stat -c %Y $OBJ/Module.symvers) -ge ${NEWEST:-0} ] || die "the build is older than the source: rebuild"
	strings $OBJ/arch/arm64/boot/Image | grep -m1 "Linux version $KREL" > $D/kver || die "Image is not $KREL"
	make -C $SRC O=$OBJ LLVM=1 -j6 modules_install INSTALL_MOD_STRIP=1 > $D/modules_install.log 2>&1 || die "modules_install failed"
	depmod "$KREL"
	modinfo -k "$KREL" aop_voicetrigger > $D/modinfo 2>&1 || die "aop_voicetrigger not installed for $KREL"
	objcopy -O binary --only-section=.cmdline $LIVE $D/cmdline.raw
	tr -d '\0' < $D/cmdline.raw | sed 's/[[:space:]]*$//' > $D/cmdline
	grep -q 'root=UUID=' $D/cmdline || die "no root= in the default UKI's cmdline"
	mkinitcpio -k "$KREL" -g $D/initramfs.img > $D/mkinitcpio.log 2>&1 || true
	grep -E "==> ERROR" $D/mkinitcpio.log | grep -v mt7932_fullmac && die "mkinitcpio errors (see $D/mkinitcpio.log)" || true
	[ -s $D/initramfs.img ] || die "initramfs failed"
	ukify build --linux $OBJ/arch/arm64/boot/Image --initrd $D/initramfs.img --cmdline "$(cat $D/cmdline)" \
		--uname "$KREL" --output $D/aopvt.efi > $D/ukify.log 2>&1 || die "ukify failed (see $D/ukify.log)"
	objcopy -O binary --only-section=.cmdline $D/aopvt.efi $D/check.cmdline
	[ "$(tr -d '\0' < $D/check.cmdline | sed 's/[[:space:]]*$//')" = "$(cat $D/cmdline)" ] || die "cmdline changed in the UKI"
	b2sum $D/aopvt.efi | cut -d' ' -f1 > $D/aopvt.efi.b2
	echo "built $D/aopvt.efi ($(du -h $D/aopvt.efi | cut -f1)), $(cut -c1-60 $D/kver)"
	;;
arm)
	krel; D=$B/build; [ -s $D/aopvt.efi.b2 ] || die "no verified build"
	[ "$(b2sum $D/aopvt.efi | cut -d' ' -f1)" = "$(cat $D/aopvt.efi.b2)" ] || die "build changed since verification"
	OLD=$(stat -c %s $OUT 2>/dev/null || echo 0)
	[ $(( $(stat -c %s $D/aopvt.efi) + 1048576 )) -lt $(( $(df --output=avail -B1 $ESP | tail -1) + OLD )) ] || die "UKI too big for the ESP"
	cp -a $CONF $BAK/limine.conf.$(date +%Y%m%d-%H%M%S)
	rm -f $OUT; cp $D/aopvt.efi $OUT && sync -f $OUT
	H=$(b2sum $OUT | cut -d' ' -f1); [ "$H" = "$(cat $D/aopvt.efi.b2)" ] || die "copy to the ESP corrupted"
	drop_entry
	KEEP=${2:-}
	python3 - $CONF $NAME "$H" "$KREL" "$KEEP" <<'PY'
import sys
p, n, h, k, keep = sys.argv[1:]
L = open(p).read().split('\n')
i = next(j for j, l in enumerate(L) if l.startswith('/'))
what = 'the default; /OmarchyAurora is the fallback' if keep == 'keep' else 'one boot'
L[i:i] = ['/' + n, f'  comment: AOP voice trigger test kernel ({k}), {what}', '  protocol: efi',
          f'  path: boot():/EFI/Linux/omarchy_linux-aurora-aopvt.efi#{h}', f'# --- {n} end', '']
open(p, 'w').write('\n'.join(L))
PY
	install -Dm755 "$0" /usr/local/sbin/aopvt-uki
	if [ "$KEEP" = keep ]; then
		systemctl disable aopvt-restore-default.service 2>/dev/null || true
		rm -f $UNIT; systemctl daemon-reload
	else
	cat > $UNIT <<EOF
[Unit]
Description=Aurora-AOP vt-kernel: one test boot only, the default entry goes back to /OmarchyAurora
RequiresMountsFor=/boot/efi

[Service]
Type=oneshot
ExecStart=/usr/local/sbin/aopvt-uki restore

[Install]
WantedBy=multi-user.target
EOF
	systemctl daemon-reload; systemctl enable aopvt-restore-default.service
	fi
	default_to $NAME
	grep -n -A4 "^/$NAME" $CONF
	;;
restore)
	default_to OmarchyAurora
	systemctl disable aopvt-restore-default.service 2>/dev/null || true
	echo "$(date '+%F %T') restored the default on $(uname -r)" >> $B/restore.log
	;;
remove)
	krel
	drop_entry      # first: limine numbers entries by position
	default_to OmarchyAurora
	systemctl disable aopvt-restore-default.service 2>/dev/null || true
	rm -f $OUT $UNIT /usr/local/sbin/aopvt-uki; systemctl daemon-reload
	[ "$(uname -r)" = "$KREL" ] || rm -rf /usr/lib/modules/$KREL
	echo "removed /$NAME, its UKI and the $KREL modules"
	;;
*) echo "usage: $0 build|arm|restore|remove"; exit 1 ;;
esac
