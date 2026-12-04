// @category Govee
import ghidra.app.script.GhidraScript;
import ghidra.program.model.mem.*;
import java.nio.file.*;
import java.io.ByteArrayInputStream;
import java.math.BigInteger;
import java.util.Arrays;
public class H7111Setup extends GhidraScript {
 void block(String name,long address,byte[] image,int off,int len,boolean execute)throws Exception {
  MemoryBlock b=currentProgram.getMemory().createInitializedBlock(name,toAddr(address),new ByteArrayInputStream(Arrays.copyOfRange(image,off,off+len)),len,monitor,false);
  b.setRead(true);b.setWrite(address<0x20000000L);b.setExecute(execute);
 }
 public void run()throws Exception {
  byte[] image=Files.readAllBytes(Path.of(getScriptArgs()[0]));
  String hash=java.util.HexFormat.of().formatHex(java.security.MessageDigest.getInstance("SHA-256").digest(image));
  if(!hash.equals("3694ab1b96fcc7c42fb5b6069cf0e948abca68a369168a095b530dfbe9a33bf0"))throw new IllegalArgumentException("Wrong image");
  for(MemoryBlock b:currentProgram.getMemory().getBlocks())currentProgram.getMemory().removeBlock(b,monitor);
  block("ram_init",0x10000480L,image,0x220,0x28e0,true);
  block("text",0x9b000140L,image,0x4140,0x93cb0,true);
  block("rodata",0x9b800140L,image,0x98140,0x2cea8,false);
  currentProgram.getMemory().createUninitializedBlock("bss",toAddr(0x10002d60L),0x3d2a0,false);
  for(MemoryBlock b:currentProgram.getMemory().getBlocks())if(b.isExecute())currentProgram.getProgramContext().setValue(currentProgram.getRegister("TMode"),b.getStart(),b.getEnd(),BigInteger.ONE);
  for(String line:Files.readAllLines(Path.of(getScriptArgs()[1]))){long entry=Long.decode(line);disassemble(toAddr(entry));createFunction(toAddr(entry),null);}
 }
}
