#!/bin/bash
# Install aop-wake for this user: venv with openWakeWord (uv), the daemon, its action and the user service.
set -eu
H=$(cd "$(dirname "$0")" && pwd); D=$HOME/.local/share/aop-wake
mkdir -p $D $HOME/.config/aop-wake $HOME/.config/systemd/user
[ -x $D/venv/bin/python ] || uv venv -q --python 3.12 $D/venv
VIRTUAL_ENV=$D/venv uv pip install -q 'openwakeword==0.4.0' onnxruntime numpy
install -m755 $H/aop-wake.py $H/aop-wake-action $D/
[ -e $HOME/.config/aop-wake/env ] || cp $H/aop-wake.env $HOME/.config/aop-wake/env
cp $H/aop-wake.service $HOME/.config/systemd/user/
systemctl --user daemon-reload
echo "installed; start with: systemctl --user enable --now aop-wake"
