// Ghidra headless script: decompile every function overlapping [start, end) and print C to stdout.
// Args: start end (hex VAs) outfile [entry ...]: extra hex entries become functions first. Used on the AOP firmware (local only).
import ghidra.app.script.GhidraScript;
import ghidra.app.decompiler.*;
import ghidra.program.model.listing.*;
import ghidra.program.model.address.*;
public class DecompRange extends GhidraScript {
  public void run() throws Exception {
    String[] a = getScriptArgs();
    Address s = toAddr(Long.parseLong(a[0], 16)), e = toAddr(Long.parseLong(a[1], 16));
    for (int i = 3; i < a.length; i++) {
      Address ep = toAddr(Long.parseLong(a[i], 16));
      if (getFunctionAt(ep) == null) { disassemble(ep); createFunction(ep, null); }
    }
    java.io.PrintWriter out = new java.io.PrintWriter(a[2]);
    DecompInterface di = new DecompInterface(); boolean ok = di.openProgram(currentProgram);
    out.println("// openProgram " + ok + " msg: " + di.getLastMessage());
    FunctionIterator it = currentProgram.getFunctionManager().getFunctions(s, true);
    while (it.hasNext()) {
      Function f = it.next();
      if (f.getEntryPoint().compareTo(e) >= 0) break;
      DecompileResults r = di.decompileFunction(f, 120, monitor);
      out.println("//==== " + f.getName() + " @ " + f.getEntryPoint());
      out.println(r.decompileCompleted() ? r.getDecompiledFunction().getC() : "// failed: " + r.getErrorMessage() + " | last: " + di.getLastMessage());
    }
    out.close();
  }
}
