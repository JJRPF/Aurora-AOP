#!/bin/bash
# SPDX-License-Identifier: MIT
# setup.sh [--system]: the aopww Python environment and Piper voices; with --system, the AOP scripts and services.
set -eu
T=$(cd "$(dirname "$0")" && pwd)
H=${AOPWW_HOME:-$HOME/.local/share/aopww}
V=${AOPWW_VOICES:-$H/voices}
mkdir -p "$H" "$V" "$HOME/.local/bin"

if [ ! -x "$H/venv/bin/python" ]; then
  command -v uv >/dev/null || { echo "setup: needs uv (pacman -S uv)" >&2; exit 1; }
  uv venv -q --python 3.12 "$H/venv"
fi
VIRTUAL_ENV=$H/venv uv pip install -q --index-strategy unsafe-best-match \
  --extra-index-url https://download.pytorch.org/whl/cpu numpy scipy soundfile torch piper-tts textual
# A checkout gets its own command; an installed package already has /usr/bin/aopww.
[ "$(command -v aopww)" = /usr/bin/aopww ] || ln -sf "$T/bin/aopww" "$HOME/.local/bin/aopww"

# Piper voices: eight English voices, several of them multi-speaker (hundreds of speakers in all)
BASE=https://huggingface.co/rhasspy/piper-voices/resolve/main/en
for v in en_US/amy/medium en_US/joe/medium en_US/lessac/medium en_US/ryan/medium en_US/hfc_female/medium \
         en_US/libritts_r/medium en_GB/alba/medium en_GB/vctk/medium; do
  n=$(echo "$v" | awk -F/ '{print $1"-"$2"-"$3}')
  for ext in onnx onnx.json; do
    [ -s "$V/$n.$ext" ] || { echo "downloading $n.$ext"; curl -sfL -o "$V/$n.$ext.part" "$BASE/$v/$n.$ext" &&
                             mv "$V/$n.$ext.part" "$V/$n.$ext"; }
  done
done

if [ "${1:-}" = --system ] && { [ -e /dev/aop-voicetrigger ] || modinfo aop_voicetrigger >/dev/null 2>&1; }; then
  # The kernel's /dev/aop-voicetrigger: the session service holds the model, no root at run time.
  if [ -f "$T/Makefile" ]; then              # a checkout; a package has installed these already
    sudo make -s -C "$T" install-runtime
    sudo udevadm control --reload
    sudo udevadm trigger --action=change --subsystem-match=misc --sysname-match=aop-voicetrigger
  fi
  sudo systemctl disable --now aop-vt-arm.service 2>/dev/null || true
  systemctl --user disable --now aop-vt-listen.service 2>/dev/null || true
  systemctl --user daemon-reload
  systemctl --user enable --now aop-wakeword.service
  echo "system: aop-wakeword (session) installed; aopww install NAME gives it a model"
elif [ "${1:-}" = --system ]; then
  # The research kernel's debugfs (patches/): root arms the model at boot.
  S=$T/system
  sudo install -m755 "$S/aop-vt-arm" "$S/aop-vt-call" /usr/local/bin/
  sudo install -m644 "$S/aop-vt-arm.service" /etc/systemd/system/
  sudo install -d -m755 /var/lib/aurora-aop
  sudo systemctl daemon-reload
  sudo systemctl enable aop-vt-arm.service
  install -m755 "$S/aop-vt-listen" "$S/aop-wake-action" "$HOME/.local/bin/"
  install -Dm644 "$S/aop-vt-listen.service" "$HOME/.config/systemd/user/aop-vt-listen.service"
  systemctl --user daemon-reload
  systemctl --user enable --now aop-vt-listen.service
  systemctl --user restart aop-vt-listen.service
  echo "system: aop-vt-arm (boot) and aop-vt-listen (session) installed"
fi
echo "setup: ok ($H)"
