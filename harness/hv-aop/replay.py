#!/usr/bin/env python3
# Decode a trace_aop_vt console offline with Aura's AOPTracer.replay (run from <aura>/proxyclient):
#   python3 replay.py console.txt > decoded.txt
# Strips the run script's "HH:MM:SS " prefix, aliases EPICSubHeaderVer2 (renamed EPICSubHeaderV2 in m1n1/fw/afk/epic.py),
# and runs only the class part of hv/trace_aop.py (the rest needs a live hypervisor).
import io, re, sys
sys.path.insert(0, ".")
src = open("hv/trace_aop.py").read()
src = src[:src.index('if __name__ == "__main__":')]
src = src.replace("Type {sub.type:#x}", "Type {sub.type}")   # sub.type is an EnumIntegerString now
ns = {"__name__": "aop_replay"}
exec(compile(src, "hv/trace_aop.py", "exec"), ns)
ns["EPICSubHeaderVer2"] = ns["EPICSubHeaderV2"]
for c in ("VoiceTriggerEp", "WakeHintEp", "AudioEp"):
    ns[c].VERBOSE = True
stamp = re.compile(r"^\d\d:\d\d:\d\d ")
text = "".join(stamp.sub("", l) for l in open(sys.argv[1], errors="replace"))
ns["AOPTracer"].replay(io.StringIO(text), passthru="--passthru" in sys.argv)
