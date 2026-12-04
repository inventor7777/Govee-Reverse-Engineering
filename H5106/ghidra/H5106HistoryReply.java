// Decompile the UART dispatcher, timer helpers, and their identified callers.
// @category Govee
import ghidra.app.script.GhidraScript;
import ghidra.app.decompiler.*;
import ghidra.program.model.listing.*;
import ghidra.program.model.symbol.*;
import java.io.*;
import java.util.*;
public class H5106HistoryReply extends GhidraScript {
 public void run() throws Exception {
  DecompInterface decompiler=new DecompInterface();decompiler.openProgram(currentProgram);
  long[] targets={0x9b020024L};
  Set<Function> functions=new LinkedHashSet<>();
  for(long target:targets){
   Function f=getFunctionAt(toAddr(target));
   if(f==null){disassemble(toAddr(target));f=createFunction(toAddr(target),null);}
   if(f!=null)functions.add(f);
   for(Reference reference:getReferencesTo(toAddr(target))){Function caller=getFunctionContaining(reference.getFromAddress());if(caller!=null)functions.add(caller);}
  }
  for(Reference reference:getReferencesTo(toAddr(0x10009888L))){Function caller=getFunctionContaining(reference.getFromAddress());if(caller!=null)functions.add(caller);}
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
