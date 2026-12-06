#!/usr/bin/env python3
# Decode the EPIC ring dumps (===RX/TX DATA=== blocks) of a trace_aop_vt console, without Aura: header layouts from
# Aura m1n1/fw/afk/epic.py (EPICHeader 24 B, EPICSubHeaderV2 24 B).
#   epic-decode.py dumps.txt [epid ...] [--full]     (40 = 0x28 voice trigger, 37 = 0x25 wakehint, 39 = 0x27 audio)
import re, struct, sys
args = [a for a in sys.argv[1:] if not a.startswith("--")]; full = "--full" in sys.argv
path, eps = args[0], {int(a) for a in args[1:]}
CAT = {0: "REPORT", 0x10: "NOTIFY", 0x20: "REPLY", 0x30: "COMMAND"}
TYP = {0: "NOTIFY", 3: "COMMAND", 4: "REPLY", 8: "NOTIFY_ACK"}
SUB = {0x30: "ANNOUNCE", 0x32: "TEARDOWN", 0xa0: "RETCODE_WITH_PAYLOAD", 0xc0: "STD_SERVICE", 0x84: "RETCODE", 0x8a: "STRING"}
hdr_re = re.compile(r"^(\d\d:\d\d:\d\d) .*\[(\w+)\] ===(RX|TX) DATA=== epid=(\d+)")
hex_re = re.compile(r"^\d\d:\d\d:\d\d ([0-9a-f]{8})  ((?:[0-9a-f]{2} ?)+)")
def blocks():
    cur = None
    for l in open(path, errors="replace"):
        m = hdr_re.match(l)
        if m: cur = [m.group(1), m.group(2), m.group(3), int(m.group(4)), bytearray()]; continue
        if cur is None: continue
        if "===END DATA===" in l: yield cur; cur = None; continue
        h = hex_re.match(l)
        if h: cur[4] += bytes.fromhex(h.group(2).replace(" ", ""))
def show(b):
    s = b.hex(" ")
    a = "".join(chr(c) if 32 <= c < 127 else "." for c in b)
    return s, a
for t, ep, d, epid, data in blocks():
    if eps and epid not in eps: continue
    arrow = ">" if d == "TX" else "<"
    if len(data) < 48:
        print(f"{t} {ep} {arrow} short {data.hex(' ')}"); continue
    ch, typ, ver, seq, _pad, _unk, ts = struct.unpack_from("<IIBHBIQ", data, 0)
    ln, sver, cat, sub, sseq, sunk, _p, inl = struct.unpack_from("<IBBHHHQI", data, 24)
    pl = bytes(data[48:])
    print(f"{t} {ep} {arrow} ch {ch:#x} {TYP.get(typ, typ)} seq {seq} | len {ln} {CAT.get(cat, hex(cat))} "
          f"{SUB.get(sub, hex(sub))} sseq {sseq} unk {sunk:#x} inline {inl:#x} | {len(pl)} B")
    if pl:
        s, a = show(pl if full else pl[:64])
        print(f"      {s}{' ...' if len(pl) > 64 and not full else ''}\n      |{a}|")
