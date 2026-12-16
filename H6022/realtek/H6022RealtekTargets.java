// @category Govee
import ghidra.app.script.GhidraScript;
import ghidra.app.decompiler.*;
import ghidra.program.model.listing.*;
import ghidra.program.model.symbol.*;
import java.io.*;
import java.util.*;
public class H6022RealtekTargets extends GhidraScript {
 public void run() throws Exception {
  String[] args=getScriptArgs();
  Set<Function> functions=new LinkedHashSet<>();
  for(int i=1;i<args.length;i++){
   long a=Long.parseLong(args[i],16)&~1L;
   Function f=getFunctionAt(toAddr(a));
   if(f==null){disassemble(toAddr(a));f=createFunction(toAddr(a),null);}
   if(f!=null)functions.add(f);
  }
  Set<Function> expanded=new LinkedHashSet<>(functions);
  for(Function f:functions)expanded.addAll(f.getCalledFunctions(monitor));
  DecompInterface d=new DecompInterface();d.openProgram(currentProgram);
  try(PrintWriter out=new PrintWriter(args[0])){
   for(Function f:expanded){
    out.println("\n/* FUNCTION "+f.getEntryPoint()+" "+f.getName()+" */");
    DecompileResults r=d.decompileFunction(f,30,monitor);
    out.println(r.decompileCompleted()?r.getDecompiledFunction().getC():r.getErrorMessage());
    for(Reference ref:getReferencesTo(f.getEntryPoint()))out.println("// XREF "+ref.getFromAddress()+" "+ref.getReferenceType());
   }
  }
  d.dispose();println("Exported "+expanded.size()+" functions.");
 }
}
