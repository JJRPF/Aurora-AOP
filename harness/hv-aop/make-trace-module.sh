#!/bin/bash
# Build hv/trace_aop_vt.py in an Aura proxyclient tree: Aura's hv/trace_aop.py with the voice-trigger (0x28),
# wakehint (0x25) and audio (0x27) endpoints VERBOSE, so indirect-call buffers (the model blob) are read when sent.
# Every ring message is dumped raw either way (===TX/RX DATA===, TX with a backtrace); decode offline with replay.
#   make-trace-module.sh <aura>/proxyclient
set -eu
P=${1:?proxyclient dir}; S=$P/hv/trace_aop.py; D=$P/hv/trace_aop_vt.py
grep -q '^dart_aop_tracer = DARTTracer' "$S" || { echo "unexpected trace_aop.py layout"; exit 1; }
awk '/^dart_aop_tracer = DARTTracer/ && !done {print "# Aurora-AOP: decode voice-trigger, wakehint and audio calls (and read their indirect buffers) live"; print "for _c in (VoiceTriggerEp, WakeHintEp, AudioEp):"; print "    _c.VERBOSE = True"; print ""; done=1} {print}' "$S" > "$D"
python3 -m py_compile "$D" && echo "wrote $D"
