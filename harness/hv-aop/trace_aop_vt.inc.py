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

