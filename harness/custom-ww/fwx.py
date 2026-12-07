"""AOP firmware helpers (Mach-O, no symbols): segments, string xrefs (adrp+add), disassembly with notes.
Usage: fwx.py FW segs | str PATTERN | dis VA N"""
import struct, sys, subprocess, re
FW = sys.argv[1]; kc = open(FW, 'rb').read()
segs = []
ncmds = struct.unpack_from('<I', kc, 16)[0]; p = 32
for _ in range(ncmds):
    cmd, csz = struct.unpack_from('<II', kc, p)
    if cmd == 0x19:
        name = kc[p+8:p+24].rstrip(b'\0').decode(); segs.append((name,) + struct.unpack_from('<QQQQ', kc, p+24))
    p += csz
def va2fo(va):
    for n, v, vs, f, fs in segs:
        if v <= va < v + fs: return f + va - v
def fo2va(fo):
    for n, v, vs, f, fs in segs:
        if f <= fo < f + fs: return v + fo - f
def cstr(va):
    fo = va2fo(va)
    if fo is None: return None
    e = kc.find(b'\0', fo); s = kc[fo:e]
    return s.decode('latin1') if 0 < len(s) < 160 and all(32 <= c < 127 or c in (9, 10) for c in s) else None
codesegs = [s for s in segs if s[0] in ('__TEXT', '__ETEXT')]
def xrefs(target_vas):
  out = []
  for _, v0, vs, f0, fs in codesegs:
    regs = {}
    for k in range(0, fs - 4, 4):
        w, = struct.unpack_from('<I', kc, f0 + k); va = v0 + k
        if (w & 0x9f000000) == 0x10000000:  # adr
            imm = (((w >> 5) & 0x7ffff) << 2) | ((w >> 29) & 3)
            if imm & (1 << 20): imm -= 1 << 21
            if va + imm in target_vas: out.append((va, va + imm))
        if (w & 0x9f000000) == 0x90000000:
            rd = w & 31; imm = (((w >> 5) & 0x7ffff) << 2) | ((w >> 29) & 3)
            if imm & (1 << 20): imm -= 1 << 21
            regs[rd] = (va & ~0xfff) + (imm << 12)
        elif (w & 0xffc00000) == 0x91000000:
            rd = w & 31; rn = (w >> 5) & 31; imm = (w >> 10) & 0xfff
            if rn in regs and regs[rn] + imm in target_vas: out.append((va, regs[rn] + imm))
  return out
def dis(start, n):
    fo = va2fo(start); hexs = ' '.join(f'0x{b:02x}' for b in kc[fo:fo+4*n])
    o = subprocess.run(['llvm-mc', '--disassemble', '-triple=aarch64', '-mattr=+v8.5a,+fp-armv8,+neon,+fullfp16'],
                       input=hexs, capture_output=True, text=True).stdout
    lines = [l.strip() for l in o.splitlines() if l.strip() and not l.strip().startswith('.')]
    pages = {}
    for i, l in enumerate(lines):
        va = start + 4*i; note = ''
        m = re.match(r'adrp\s+(x\d+), (-?\d+)', l)
        if m: pages[m.group(1)] = (va & ~0xfff) + int(m.group(2))
        m = re.match(r'add\s+(x\d+), (x\d+), #(\d+)', l)
        if m and m.group(2) in pages:
            t = pages[m.group(2)] + int(m.group(3)); s = cstr(t); note = f'   ; "{s[:70]}"' if s else f'   ; {t:#x}'
        m = re.match(r'(bl|b|b\.\w+|cbn?z\s+\w+,|tbn?z\s+\w+, #\d+,)\s*#(-?\d+)$', l)
        if m: note = f'   ; -> {va + int(m.group(2)):#x}'
        print(f'{va:#x}: {l}{note}')
if __name__ == '__main__':
    cmd = sys.argv[2]
    if cmd == 'str':
        pat = sys.argv[3].encode(); tv = {}
        i = kc.find(pat)
        while i >= 0:
            s = kc.rfind(b'\0', 0, i) + 1; tv[fo2va(s)] = kc[s:kc.find(b'\0', i)][:90]; i = kc.find(pat, i + 1)
        for v, s in tv.items(): print(f'string {v:#x}: {s}')
        for a, t in xrefs(set(tv)): print(f'  xref {a:#x} -> {t:#x}')
    elif cmd == 'dis': dis(int(sys.argv[3], 16), int(sys.argv[4]))
    elif cmd == 'segs': [print(s[0], hex(s[1]), hex(s[2]), hex(s[3]), hex(s[4])) for s in segs]
