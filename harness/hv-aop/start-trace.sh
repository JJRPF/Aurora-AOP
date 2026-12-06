#!/bin/bash
# Linux side of a voice-trigger trace: start the Pi's run, boot <volume> once (Aura -> hypervisor via the Pi),
# arm the resume hook with PROMPT, reboot. The Pi reboots the Mac back to the default (Omarchy) when the run ends.
#   [ROUNDS=n SETTLE=s SPEAK_AFTER=s SPEAK_EVERY=s DELAY=s] start-trace.sh <volume> <tag> <prompt file> [runtime s]
set -eu
VOL=${1:?volume}; TAG=${2:?tag}; P=${3:?prompt}; RT=${4:-1800}
H=$(cd "$(dirname "$0")/.." && pwd)
K="-o BatchMode=yes -o IdentitiesOnly=yes -i $HOME/.ssh/corenode_ed25519"
ssh $K jjrpfister@192.168.1.112 "bluetoothctl info 58:75:12:05:92:25 | grep -q 'Connected: yes'" \
    || notify-send -u critical aop "JLab headphones not connected to the Pi; tracing anyway"
ssh $K jjrpfister@192.168.1.112 "cd ~/aop-voice && WAIT=900 RUNTIME=$RT SPEAK_AFTER=${SPEAK_AFTER:-360} SPEAK_EVERY=${SPEAK_EVERY:-180} ROUNDS=${ROUNDS:-0} SETTLE=${SETTLE:-30} setsid -f bash ./hv-run-aop.sh '' $TAG > hv-run-$TAG.log 2>&1 < /dev/null"
sleep 2
ssh $K jjrpfister@192.168.1.112 "pgrep -f '[h]v-run-aop.sh' >/dev/null" || { echo "Pi run did not start"; exit 1; }
sudo -n asahi-bless --next --set-boot "$VOL" --yes
echo "next boot: $(sudo -n asahi-bless --get-boot --next 2>&1)"
bash "$H/reboot/reboot.sh" "$P" ${DELAY:-15}
