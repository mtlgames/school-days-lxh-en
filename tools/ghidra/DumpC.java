// Ghidra headless post-script: decompile every function into one C file (arg 0). See docs/re/README.md.
import ghidra.app.decompiler.DecompInterface;
import ghidra.app.script.GhidraScript;
import ghidra.program.model.listing.Function;
import java.io.PrintWriter;

public class DumpC extends GhidraScript {
    @Override
    public void run() throws Exception {
        // auto-analysis misses most functions of a symbol-less PS2 ELF: seed one at every jal target in the code
        var mem = currentProgram.getMemory();
        for (long a = 0x100000L; a < 0x200000L && !monitor.isCancelled(); a += 4) {
            int w;
            try {
                w = mem.getInt(toAddr(a));
            } catch (Exception e) {
                continue;
            }
            if ((w >>> 26) != 3) continue;
            var t = toAddr((w & 0x03ffffffL) << 2);
            if (t.getOffset() >= 0x100000L && t.getOffset() < 0x200000L && getFunctionAt(t) == null) {
                disassemble(t);
                createFunction(t, null);
            }
        }
        // and at every function pointer stored in the data segment (handler tables)
        for (long a = 0x200400L; a < 0x24e440L && !monitor.isCancelled(); a += 4) {
            var t = toAddr(mem.getInt(toAddr(a)) & 0xffffffffL);
            long o = t.getOffset();
            if (o >= 0x100000L && o < 0x200000L && o % 8 == 0 && getFunctionContaining(t) == null) {
                disassemble(t);
                createFunction(t, null);
            }
        }
        analyzeChanges(currentProgram);
        DecompInterface dec = new DecompInterface();
        dec.openProgram(currentProgram);
        try (PrintWriter out = new PrintWriter(getScriptArgs()[0], "UTF-8")) {
            for (Function f : currentProgram.getFunctionManager().getFunctions(true)) {
                var r = dec.decompileFunction(f, 60, monitor);
                out.println("// ==== " + f.getEntryPoint());
                out.println(r.getDecompiledFunction() == null ? "// failed" : r.getDecompiledFunction().getC());
            }
        }
    }
}
