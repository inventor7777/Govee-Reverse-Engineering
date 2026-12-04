// Map the already verified H7122 full-flash backup into its stock slot-1 addresses.
// @category Govee
import ghidra.app.script.GhidraScript;
import ghidra.program.model.mem.*;
import ghidra.program.model.address.*;
import ghidra.program.model.symbol.SourceType;
import java.nio.file.*;
import java.io.ByteArrayInputStream;
import java.math.BigInteger;
import java.util.Arrays;
public class H7122Setup extends GhidraScript {
  private void block(String name,long address,byte[] image,int offset,int length,boolean execute) throws Exception {
    MemoryBlock b=currentProgram.getMemory().createInitializedBlock(name,toAddr(address),new ByteArrayInputStream(Arrays.copyOfRange(image,offset,offset+length)),length,monitor,false);
    b.setRead(true);b.setWrite(address<0x20000000L);b.setExecute(execute);
  }
  public void run() throws Exception {
    byte[] image=Files.readAllBytes(Path.of(getScriptArgs()[0]));
    String hash=java.util.HexFormat.of().formatHex(java.security.MessageDigest.getInstance("SHA-256").digest(image));
    if(!hash.equals("c755bc714e63f21301521896a61e1099340d71779865daf7fa5d9806f6743694"))throw new IllegalArgumentException("Wrong firmware backup");
    for(MemoryBlock b:currentProgram.getMemory().getBlocks())currentProgram.getMemory().removeBlock(b,monitor);
    block("ram_init",0x10000480L,image,0xc220,0x4028,true);
    block("text",0x9b000140L,image,0x14140,0x9d618,true);
    block("rodata",0x9b800140L,image,0xb4140,0x30f08,false);
    currentProgram.getMemory().createUninitializedBlock("ram_low",toAddr(0x10000000L),0x480,false);
    currentProgram.getMemory().createUninitializedBlock("bss",toAddr(0x100044a8L),0x3bb58,false);
    for(MemoryBlock b:currentProgram.getMemory().getBlocks())if(b.isExecute())currentProgram.getProgramContext().setValue(currentProgram.getRegister("TMode"),b.getStart(),b.getEnd(),BigInteger.ONE);
    long[] entries={0x9b0260e0L,0x9b0261bcL,0x9b026224L,0x9b0262f4L,0x9b02633cL,0x9b02635cL,0x9b02644cL,0x9b02645cL,0x9b0266c4L,0x9b02687cL,0x9b028178L,0x9b028864L,0x9b0236f8L,0x9b023ad0L,0x9b020c18L,0x9b0299d4L,0x9b022a18L};
    for(long entry:entries){disassemble(toAddr(entry));createFunction(toAddr(entry),null);}
    println("Mapped verified stock slot 1; seeded UART and timer paths.");
  }
}
