# Aurora-AOP: decode voice-trigger, wakehint and audio calls (and read their indirect buffers) live
for _c in (VoiceTriggerEp, WakeHintEp, AudioEp):
    _c.VERBOSE = True

# Aurora-AOP: dart-aop on T6020 is a DART 8110 with 42-bit IOVAs (four-level tables), but ASCTracer.ioread/iowrite
# mask DVAs to 36 bits, so 0x10000024000 (the syslog buffer) was read as 0x24000 and every syslog message raised in a
# SYNC tracer, stalling the guest (run 135-vt1). Pass 42 bits, and turn a failed read into one log line, not the shell.
_AOP_VA_MASK = (1 << 42) - 1
def _aop_ioread(self, dva, size):
    try:
        return self.dart.ioread(self.stream, dva & _AOP_VA_MASK, size)
    except Exception as e:
        self.log(f"[aurora-aop] ioread {dva:#x}+{size:#x} failed: {e}; zeros returned")
        return bytes(size)
def _aop_iowrite(self, dva, data):
    return self.dart.iowrite(self.stream, dva & _AOP_VA_MASK, data)
AOPTracer.ioread = _aop_ioread
AOPTracer.iowrite = _aop_iowrite

# Aurora-AOP: Aura's trace_aop.py sniffer still reads BLOCK_SIZE, renamed BLOCK_STEP in fw/afk/rbep.py; the wptr lives at
# block_size * 2 (rbep.AFKRingBuf.get_wptr). Without this every EPIC message raised (run 135-vt2).
def _sniffer_get_wptr(self):
    return struct.unpack("<I", self.read_buf(self.block_size * 2, 4))[0]
AFKRingBufSniffer.get_wptr = _sniffer_get_wptr

# Aurora-AOP: never let an AOP message-handler error enter the debug shell (each one stalls the guest; runs 135-vt1/vt2
# never left the boot logo). Log it, rate-limited, and carry on.
import time as _time, traceback as _tb
_aop_err = {"n": 0, "t": 0.0}
_orig_handle_msg = AOPTracer.handle_msg
def _safe_handle_msg(self, direction, r0, r1):
    try:
        return _orig_handle_msg(self, direction, r0, r1)
    except Exception as e:
        _aop_err["n"] += 1
        now = _time.time()
        if _aop_err["n"] <= 5 or now - _aop_err["t"] > 10:
            _aop_err["t"] = now
            self.log(f"[aurora-aop] handler error #{_aop_err['n']} ep {r1.EP:#x} {r0.value:#018x}: {e!r}")
            if _aop_err["n"] <= 3:
                self.log("".join(_tb.format_exc()))
AOPTracer.handle_msg = _safe_handle_msg

# Aurora-AOP: end a run with a clean reboot from inside the hypervisor session. The Pi creates AOP_REBOOT_FLAG and sends
# SIGINT; the hypervisor stops the guest and opens its shell, and this hook reboots instead (tools/reboot.py cannot
# reach Aura once run_guest is gone: run 135-vt2 left the Mac at the boot logo for hours).
import os as _os, types as _types
_REBOOT_FLAG = _os.environ.get("AOP_REBOOT_FLAG", "/tmp/aop-hv-reboot")
_orig_run_shell = type(hv).run_shell
def _run_shell(self, *a, **k):
    if _os.path.exists(_REBOOT_FLAG):
        _os.unlink(_REBOOT_FLAG)
        print("[aurora-aop] reboot requested by the run script")
        self.reboot()
    return _orig_run_shell(self, *a, **k)
hv.run_shell = _types.MethodType(_run_shell, hv)

# Aurora-AOP: trace_aop.py still names EPICSubHeaderVer2 (EPICSubHeaderV2 in m1n1/fw/afk/epic.py; run 135-vt3). Its live
# EPIC decode is stale in other places too (sub.type format, sub.timestamp); the raw dumps are decoded offline instead
# (epic-decode.py), so this only stops the handler errors.
EPICSubHeaderVer2 = EPICSubHeaderV2

