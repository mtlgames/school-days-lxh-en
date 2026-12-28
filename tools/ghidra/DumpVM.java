// Ghidra headless post-script: decompile the 256 script opcode handlers (table at 0x206ec8) into arg 0.
import ghidra.app.decompiler.DecompInterface;
import ghidra.app.script.GhidraScript;
import java.io.PrintWriter;
import java.util.TreeMap;
import java.util.ArrayList;

public class DumpVM extends GhidraScript {
    @Override
    public void run() throws Exception {
        var mem = currentProgram.getMemory();
        var ops = new TreeMap<Long, ArrayList<String>>();
        for (int i = 0; i < 256; i++) {
            long a = mem.getInt(toAddr(0x206ec8L + i * 4)) & 0xffffffffL;
            ops.computeIfAbsent(a, k -> new ArrayList<>()).add(String.format("%02x", i));
        }
        for (long a : ops.keySet()) {
            var f = getFunctionContaining(toAddr(a));
            if (f != null && f.getEntryPoint().getOffset() != a) removeFunction(f);
            disassemble(toAddr(a));
            if (getFunctionAt(toAddr(a)) == null) createFunction(toAddr(a), null);
        }
        DecompInterface dec = new DecompInterface();
        dec.openProgram(currentProgram);
        try (PrintWriter out = new PrintWriter(getScriptArgs()[0], "UTF-8")) {
            for (var e : ops.entrySet()) {
                var f = getFunctionAt(toAddr(e.getKey()));
                out.println("// ==== " + Long.toHexString(e.getKey()) + " ops " + String.join(" ", e.getValue()));
                var r = f == null ? null : dec.decompileFunction(f, 60, monitor);
                out.println(r == null || r.getDecompiledFunction() == null ? "// failed" : r.getDecompiledFunction().getC());
            }
        }
    }
}
