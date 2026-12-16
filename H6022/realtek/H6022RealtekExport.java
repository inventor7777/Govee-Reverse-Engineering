// @category Govee
import ghidra.app.script.GhidraScript;
import ghidra.app.decompiler.*;
import ghidra.program.model.listing.*;
import ghidra.program.model.symbol.*;
import java.io.*;
import java.util.*;
public class H6022RealtekExport extends GhidraScript {
 public void run()throws Exception {
  String folder=getScriptArgs()[0];
  Set<Function> targets=new LinkedHashSet<>();
  try(PrintWriter out=new PrintWriter(folder+"/string-xrefs.tsv")){
   DataIterator it=currentProgram.getListing().getDefinedData(true);
   while(it.hasNext()){
    Data data=it.next();if(!data.hasStringValue())continue;
    String v=String.valueOf(data.getValue()).replace("\n","\\n").replace("\r","\\r");
    for(Reference r:getReferencesTo(data.getAddress())){
     Function f=getFunctionContaining(r.getFromAddress());
     out.println(data.getAddress()+"\t"+r.getFromAddress()+"\t"+(f==null?"-":f.getEntryPoint())+"\t"+v);
     if(f!=null&&v.matches("(?i).*(govee_uart|govee_bleuart|uart_protocol|ble_uart|uart recv|uart send|invalid uart|ota.*(start|finish|ble)|ble.*ota|firmware index|set_dev_color|set_dev_light).*"))targets.add(f);
    }
   }
  }
  Set<Function> expanded=new LinkedHashSet<>(targets);
  for(Function f:targets){expanded.addAll(f.getCallingFunctions(monitor));expanded.addAll(f.getCalledFunctions(monitor));}
  DecompInterface d=new DecompInterface();d.openProgram(currentProgram);
  try(PrintWriter out=new PrintWriter(folder+"/uart-decompiled.c")){
   for(Function f:expanded){out.println("\n/* FUNCTION "+f.getEntryPoint()+" */");DecompileResults r=d.decompileFunction(f,25,monitor);out.println(r.decompileCompleted()?r.getDecompiledFunction().getC():r.getErrorMessage());}
  }
  try(PrintWriter out=new PrintWriter(folder+"/functions.tsv")){
   FunctionIterator it=currentProgram.getFunctionManager().getFunctions(true);
   while(it.hasNext()){Function f=it.next();out.println(f.getEntryPoint()+"\t"+f.getBody().getNumAddresses());}
  }
  d.dispose();println("Exported "+expanded.size()+" functions.");
 }
}
