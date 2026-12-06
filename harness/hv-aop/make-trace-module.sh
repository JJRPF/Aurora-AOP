#!/bin/bash
# Build hv/trace_aop_vt.py in an Aura proxyclient tree: Aura's hv/trace_aop.py plus trace_aop_vt.inc.py inserted before
# the tracer is started: the voice-trigger (0x28), wakehint (0x25) and audio (0x27) endpoints VERBOSE (indirect-call
# buffers such as the model blob are read when sent), and the 42-bit DVA fix for dart-aop (see the .inc file).
# Every ring message is dumped raw either way (===TX/RX DATA===, TX with a backtrace); decode offline with replay.
#   make-trace-module.sh <aura>/proxyclient [inc file]
set -eu
P=${1:?proxyclient dir}; INC=${2:-$(dirname "$0")/trace_aop_vt.inc.py}
S=$P/hv/trace_aop.py; D=$P/hv/trace_aop_vt.py
grep -q '^dart_aop_tracer = DARTTracer' "$S" || { echo "unexpected trace_aop.py layout"; exit 1; }
awk -v inc="$INC" '/^dart_aop_tracer = DARTTracer/ && !done {while ((getline l < inc) > 0) print l; done=1} {print}' "$S" > "$D"
python3 -m py_compile "$D" && echo "wrote $D"
