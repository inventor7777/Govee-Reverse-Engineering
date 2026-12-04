// Map verified H5160 stock slot 1 and this unit's captured revision-3 ROM.
// @category Govee
import ghidra.app.script.GhidraScript;
import ghidra.program.model.mem.*;
import java.nio.file.*;
import java.io.ByteArrayInputStream;
import java.math.BigInteger;
import java.util.Arrays;
public class H5160Setup extends GhidraScript {
 private void block(String name,long address,byte[] image,int offset,int length,boolean execute)throws Exception{
  MemoryBlock b=currentProgram.getMemory().createInitializedBlock(name,toAddr(address),new ByteArrayInputStream(Arrays.copyOfRange(image,offset,offset+length)),length,monitor,false);
  b.setRead(true);b.setWrite(address>=0x10000000L&&address<0x20000000L);b.setExecute(execute);
  if(execute)currentProgram.getProgramContext().setValue(currentProgram.getRegister("TMode"),b.getStart(),b.getEnd(),BigInteger.ONE);
 }
 public void run()throws Exception{
  byte[] image=Files.readAllBytes(Path.of(getScriptArgs()[0]));
  String hash=java.util.HexFormat.of().formatHex(java.security.MessageDigest.getInstance("SHA-256").digest(image));
  if(!hash.equals("b7f0220685cea0f612fe2f760cc07265b5f171982ab5509bc72beea5b0f90082"))throw new IllegalArgumentException("Wrong backup");
  for(MemoryBlock b:currentProgram.getMemory().getBlocks())currentProgram.getMemory().removeBlock(b,monitor);
  block("ram_init",0x10000480L,image,0xc220,0x40a8,true);
  block("text",0x9b000140L,image,0x14140,0x8e148,true);
  block("rodata",0x9b800140L,image,0xa4140,0x2bcc0,false);
  byte[] rom=Files.readAllBytes(Path.of(getScriptArgs()[1]));
  if(rom.length!=0x60000)throw new IllegalArgumentException("Wrong ROM size");
  block("rom",0,rom,0,rom.length,true);
  currentProgram.getMemory().createUninitializedBlock("ram_low",toAddr(0x10000000L),0x480,false);
  currentProgram.getMemory().createUninitializedBlock("bss",toAddr(0x10004528L),0x3bad8,false);
  long[] entries={0x100004f0L,0x10001800L,0x1000211cL,0x9b000150L};
  for(long a:entries){disassemble(toAddr(a));createFunction(toAddr(a),null);}
  println("Mapped verified H5160 slot 1 and ROM.");
 }
}
