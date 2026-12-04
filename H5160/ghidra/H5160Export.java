// Export requested functions and their callers; default to peripheral-string references.
// @category Govee
import ghidra.app.script.GhidraScript;
import ghidra.app.decompiler.*;
import ghidra.program.model.listing.*;
import ghidra.program.model.symbol.*;
import java.io.*;
import java.util.*;
public class H5160Export extends GhidraScript{
 public void run()throws Exception{
  Set<Function> fs=new LinkedHashSet<>();
  String[] args=getScriptArgs();
  if(args.length>1){for(int i=1;i<args.length;i++){
   long a=Long.parseUnsignedLong(args[i],16);Function f=getFunctionAt(toAddr(a));
   if(f==null){disassemble(toAddr(a));f=createFunction(toAddr(a),null);}if(f!=null)fs.add(f);
  }}else{
   long[] strings={0x9b80aefcL,0x9b80af27L,0x9b80aebdL,0x9b80cfa4L,0x9b810153L,0x9b81013dL,0x9b810087L};
   for(long a:strings)for(Reference r:getReferencesTo(toAddr(a))){Function f=getFunctionContaining(r.getFromAddress());if(f!=null)fs.add(f);}
  }
  Set<Function> all=new LinkedHashSet<>(fs);
  for(Function f:fs)for(Reference r:getReferencesTo(f.getEntryPoint())){Function c=getFunctionContaining(r.getFromAddress());if(c!=null)all.add(c);}
  DecompInterface d=new DecompInterface();d.openProgram(currentProgram);
  try(PrintWriter out=new PrintWriter(args[0])){
   for(Function f:all){out.println("\n/* FUNCTION "+f.getEntryPoint()+" "+f.getName()+" */");
    for(Reference r:getReferencesTo(f.getEntryPoint()))out.println("/* REFERENCE "+r.getFromAddress()+" "+r.getReferenceType()+" */");
    DecompileResults result=d.decompileFunction(f,45,monitor);out.println(result.decompileCompleted()?result.getDecompiledFunction().getC():result.getErrorMessage());
   }
  }
  d.dispose();println("Exported "+all.size()+" functions.");
 }
}
