// Ghidra headless script: decompile every function overlapping [start, end) and print C to stdout.
// Args: start end (hex VAs). Used on the AOP firmware (local only).
import ghidra.app.script.GhidraScript;
import ghidra.app.decompiler.*;
import ghidra.program.model.listing.*;
import ghidra.program.model.address.*;
public class DecompRange extends GhidraScript {
  public void run() throws Exception {
    String[] a = getScriptArgs();
    Address s = toAddr(Long.parseLong(a[0], 16)), e = toAddr(Long.parseLong(a[1], 16));
    DecompInterface di = new DecompInterface(); di.openProgram(currentProgram);
    FunctionIterator it = currentProgram.getFunctionManager().getFunctions(s, true);
    while (it.hasNext()) {
      Function f = it.next();
      if (f.getEntryPoint().compareTo(e) >= 0) break;
      DecompileResults r = di.decompileFunction(f, 120, monitor);
      println("//==== " + f.getName() + " @ " + f.getEntryPoint());
      println(r.decompileCompleted() ? r.getDecompiledFunction().getC() : "// failed: " + r.getErrorMessage());
    }
  }
}
