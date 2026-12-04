// Map the already verified H5106 full-flash backup into its stock slot-1 addresses.
// @category Govee
import ghidra.app.script.GhidraScript;
import ghidra.program.model.mem.*;
import ghidra.program.model.address.*;
import ghidra.program.model.symbol.SourceType;
import java.nio.file.*;
import java.io.ByteArrayInputStream;
import java.math.BigInteger;
import java.util.Arrays;
public class H5106Setup extends GhidraScript {
  private void block(String name,long address,byte[] image,int offset,int length,boolean execute) throws Exception {
    MemoryBlock b=currentProgram.getMemory().createInitializedBlock(name,toAddr(address),new ByteArrayInputStream(Arrays.copyOfRange(image,offset,offset+length)),length,monitor,false);
    b.setRead(true);b.setWrite(address<0x20000000L);b.setExecute(execute);
  }
  public void run() throws Exception {
    byte[] image=Files.readAllBytes(Path.of(getScriptArgs()[0]));
    String hash=java.util.HexFormat.of().formatHex(java.security.MessageDigest.getInstance("SHA-256").digest(image));
    if(!hash.equals("0f518ef0f89d9ba53087b6786e5504e280c18ccad98f45e02979af7c814c4182"))throw new IllegalArgumentException("Wrong firmware backup");
    for(MemoryBlock b:currentProgram.getMemory().getBlocks())currentProgram.getMemory().removeBlock(b,monitor);
    block("ram_init",0x10000480L,image,0xc220,0x3b74,true);
    block("text",0x9b000140L,image,0x10140,0x68818,true);
    block("rodata",0x9b800140L,image,0x7c140,0x26580,false);
    currentProgram.getMemory().createUninitializedBlock("ram_low",toAddr(0x10000000L),0x480,false);
    currentProgram.getMemory().createUninitializedBlock("bss",toAddr(0x10003ff4L),0x3c00c,false);
    for(MemoryBlock b:currentProgram.getMemory().getBlocks())if(b.isExecute())currentProgram.getProgramContext().setValue(currentProgram.getRegister("TMode"),b.getStart(),b.getEnd(),BigInteger.ONE);
    long[] entries={0x9b01ed1cL,0x9b01eb94L,0x9b01f9f8L,0x9b01faf8L};
    for(long entry:entries){disassemble(toAddr(entry));createFunction(toAddr(entry),null);}
    println("Mapped verified stock slot 1; seeded UART status and transport paths.");
  }
}
