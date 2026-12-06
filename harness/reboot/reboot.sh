#!/bin/bash
# Reboot for a test and come back to this Claude conversation (run as jjr, not root).
#   harness/reboot/reboot.sh PROMPT_FILE [DELAY_SECONDS]
# Copies PROMPT_FILE to ~/.local/state/aurora-aop/prompt.txt, arms the post-boot hook aop-resume with the repo
# dir and the session id (CLAUDE_SID, else the newest conversation of this repo), then reboots after DELAY
# (default 20 s) through a transient systemd unit with sudo. Owner's standing permission: 2026-12-05.
set -eu
[ "$(id -u)" != 0 ] || { echo "run as jjr, not root"; exit 1; }
P=${1:?prompt file}; D=${2:-20}; [ -s "$P" ] || { echo "empty prompt file"; exit 1; }
REPO=$(cd "$(dirname "$0")/../.." && pwd)
SID=${CLAUDE_SID:-$(basename "$(ls -t $HOME/.claude/projects/-home-jjr-dev-Aurora-AOP/*.jsonl | head -1)" .jsonl)}
[ -x $HOME/.config/omarchy/hooks/post-boot.d/aop-resume ] || { echo "aop-resume hook not installed"; exit 1; }
cmp -s "$REPO/harness/reboot/aop-resume" $HOME/.config/omarchy/hooks/post-boot.d/aop-resume || { echo "installed aop-resume differs from the repo copy"; exit 1; }
[ -e $HOME/.local/state/deepidle/resume ] && { echo "DeepIdle's resume hook is armed too: pause it first"; exit 1; }
S=$HOME/.local/state/aurora-aop; mkdir -p $S
cp "$P" $S/prompt.txt; printf '%s\n%s\n' "$REPO" "$SID" > $S/resume; sync
echo "$(date '+%F %T') reboot.sh: armed for $SID, rebooting in $D s" >> $S/resume.log
sudo -n /usr/bin/systemd-run --unit=aop-reboot-$(date +%H%M%S) --on-active=$D /usr/bin/systemctl reboot
echo "reboot in $D s (session $SID)"
