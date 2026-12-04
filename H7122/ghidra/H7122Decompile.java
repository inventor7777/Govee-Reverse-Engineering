// Decompile the UART dispatcher, timer helpers, and their identified callers.
// @category Govee
import ghidra.app.script.GhidraScript;
import ghidra.app.decompiler.*;
import ghidra.program.model.listing.*;
import ghidra.program.model.symbol.*;
import java.io.*;
import java.util.*;
public class H7122Decompile extends GhidraScript {
 public void run() throws Exception {
  DecompInterface decompiler=new DecompInterface();decompiler.openProgram(currentProgram);
  long[] targets={0x9b0260e0L,0x9b026224L,0x9b0262f4L,0x9b02633cL,0x9b02635cL,0x9b02644cL,0x9b02645cL,0x9b0266c4L,0x9b02687cL,0x9b028178L,0x9b028864L,0x9b0236f8L,0x9b023ad0L,0x9b020c18L,0x9b0299d4L,0x9b029998L,0x9b023618L,0x9b023624L,0x9b023b14L,0x9b023b2cL,0x9b022860L,0x9b023b20L,0x9b022a18L};
  Set<Function> functions=new LinkedHashSet<>();
  for(long target:targets){
   Function f=getFunctionAt(toAddr(target));
   if(f==null){disassemble(toAddr(target));f=createFunction(toAddr(target),null);}
   if(f!=null)functions.add(f);
   for(Reference reference:getReferencesTo(toAddr(target))){Function caller=getFunctionContaining(reference.getFromAddress());if(caller!=null)functions.add(caller);}
  }
  try(PrintWriter out=new PrintWriter(getScriptArgs()[0])){
   for(Function f:functions){
    out.println("\n/* FUNCTION "+f.getEntryPoint()+" "+f.getName()+" */");
    DecompileResults result=decompiler.decompileFunction(f,45,monitor);
    out.println(result.decompileCompleted()?result.getDecompiledFunction().getC():result.getErrorMessage());
   }
  }
  decompiler.dispose();println("Saved "+functions.size()+" decompiled functions.");
 }
}
