// @category Govee
import ghidra.app.script.GhidraScript;
import ghidra.program.model.mem.*;
import java.nio.file.*;
import java.io.ByteArrayInputStream;
import java.math.BigInteger;
import java.util.Arrays;
public class H6022RealtekSetup extends GhidraScript {
 void block(String name,long address,byte[] image,int off,int len,boolean execute)throws Exception {
  MemoryBlock b=currentProgram.getMemory().createInitializedBlock(name,toAddr(address),new ByteArrayInputStream(Arrays.copyOfRange(image,off,off+len)),len,monitor,false);
  b.setRead(true);b.setWrite(address<0x20000000L);b.setExecute(execute);
  if(execute)currentProgram.getProgramContext().setValue(currentProgram.getRegister("TMode"),b.getStart(),b.getEnd(),BigInteger.ONE);
 }
 public void run()throws Exception {
  byte[] image=Files.readAllBytes(Path.of(getScriptArgs()[0]));
  String hash=java.util.HexFormat.of().formatHex(java.security.MessageDigest.getInstance("SHA-256").digest(image));
  if(!hash.equals("fa95749476973fe99ecae2de11dae66711006e932fd6fa222b565f1aff0d7a2b"))throw new IllegalArgumentException("Wrong backup");
  int slot=Integer.parseInt(getScriptArgs()[1]);
  if(slot!=1&&slot!=2)throw new IllegalArgumentException("Slot must be 1 or 2");
  for(MemoryBlock b:currentProgram.getMemory().getBlocks())currentProgram.getMemory().removeBlock(b,monitor);
  int ramLen=slot==1?0x5040:0x43cc;
  block("ram_init",0x10000480L,image,slot==1?0xc220:0x1dc220,ramLen,true);
  block("text",0x9b000140L,image,slot==1?0x14140:0x1e4140,slot==1?0x126810:0x1047b8,true);
  block("rodata",0x9b800140L,image,slot==1?0x13c140:0x2ec140,slot==1?0x48d80:0x41cd8,false);
  currentProgram.getMemory().createUninitializedBlock("ram_low",toAddr(0x10000000L),0x480,false);
  currentProgram.getMemory().createUninitializedBlock("bss",toAddr(0x10000480L+ramLen),0x40000-0x480-ramLen,false);
  disassemble(toAddr(0x9b000150L));createFunction(toAddr(0x9b000150L),null);
  for(int i=0;i<64;i+=4){long a=Integer.toUnsignedLong(java.nio.ByteBuffer.wrap(image,(slot==1?0xc220:0x1dc220)+i,4).order(java.nio.ByteOrder.LITTLE_ENDIAN).getInt());
   if((a&1)==1&&a>=0x10000480L&&a<0x10000480L+ramLen){disassemble(toAddr(a&~1L));createFunction(toAddr(a&~1L),null);}}
 }
}
