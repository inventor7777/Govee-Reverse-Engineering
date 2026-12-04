// @category Govee
import ghidra.app.script.GhidraScript;
import ghidra.app.decompiler.*;
import ghidra.program.model.listing.*;
import java.io.*;
public class H7111Export extends GhidraScript {
 public void run()throws Exception {
  DecompInterface d=new DecompInterface();d.openProgram(currentProgram);
  int n=0;
  try(PrintWriter out=new PrintWriter(getScriptArgs()[0])) {
   FunctionIterator it=currentProgram.getFunctionManager().getFunctions(true);
   while(it.hasNext()){
    Function f=it.next();long a=f.getEntryPoint().getOffset();
    if(a<0x9b01f000L||a>0x9b030000L)continue;
    DecompileResults r=d.decompileFunction(f,25,monitor);
    out.println("\n/* FUNCTION "+f.getEntryPoint()+" */");
    out.println(r.decompileCompleted()?r.getDecompiledFunction().getC():r.getErrorMessage());n++;
   }
  }
  d.dispose();println("Exported "+n+" functions");
 }
}
