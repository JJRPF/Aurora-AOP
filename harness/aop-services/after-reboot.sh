#!/usr/bin/env bash
# T2, after booting the UKI with the patched aop.ko: collect the AOP's announced services.
# Usage: after-reboot.sh   Output: data/aop-services/<timestamp>/
set -u
OUT="$(dirname "$0")/../../data/aop-services/$(date +%Y%m%d-%H%M%S)"; mkdir -p "$OUT"
{ echo "date: $(date -Is)"; uname -a; echo "aop.ko sha256: $(sha256sum /lib/modules/$(uname -r)/kernel/drivers/soc/apple/aop.ko | cut -c1-64)"
  echo "--- lsmod"; lsmod | grep -E '^(aop|snd_soc_aop|aop_als|aop_las)'
  echo "--- cards"; cat /proc/asound/cards; } > "$OUT/env.txt" 2>&1
journalctl -k -b --no-pager -o short-monotonic | grep -iE 'aop' > "$OUT/kernel-aop.txt"
grep -E 'AOP service' "$OUT/kernel-aop.txt" | tee "$OUT/services.txt"
[ -s "$OUT/services.txt" ] || echo "no 'AOP service' lines: is the patched module loaded? see env.txt and kernel-aop.txt"
