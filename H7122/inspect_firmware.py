# Run with the existing Capstone Python environment; arguments are VA:length in hex.
# Add --slot2 for the second stock image. Read-only; never accesses the device.
from pathlib import Path
from capstone import *
from capstone.arm import *
import struct,sys
b=(Path(__file__).parent / "private" / 'h7122-full-backup-20261028-204837.bin').read_bytes()
segments=[(0x10000480,0xc220,0x4028),(0x9b000140,0x14140,0x9d618),(0x9b800140,0xb4140,0x30f08)]
if '--slot2' in sys.argv:
 sys.argv.remove('--slot2')
 segments=[(0x10000480,0xec220,0x4148),(0x9b000140,0xf4140,0x9a460),(0x9b800140,0x190140,0x2fec0)]
cs=Cs(CS_ARCH_ARM,CS_MODE_THUMB); cs.detail=True

def off(a):
 for va,f,n in segments:
  if va<=a<va+n:return a-va+f
 raise ValueError(hex(a))
def read(a,n):return b[off(a):off(a)+n]
def u32(a):return struct.unpack('<I',read(a,4))[0]
def desc(a):
 try:
  x=read(a,100).split(b'\0')[0]
  if x and all(32<=v<127 or v in (10,13) for v in x):return repr(x.decode())
 except ValueError:pass
 return ''
def dis(a,n):
 print('\nFUNCTION',hex(a),'file',hex(off(a)))
 for i in cs.disasm(read(a,n),a):
  extra=''
  if i.id==ARM_INS_LDR and len(i.operands)>1 and i.operands[1].type==ARM_OP_MEM and i.operands[1].mem.base==ARM_REG_PC:
   loc=((i.address+4)&~3)+i.operands[1].mem.disp
   try:
    value=u32(loc);extra=f' ; [{loc:#x}] = {value:#x} '+desc(value)
   except ValueError:pass
  print(f'{i.address:08x}: {i.mnemonic:9} {i.op_str}{extra}')
# Guard the image and address translation before interpreting instructions.
import hashlib
assert len(b)==2097152
assert hashlib.sha256(b).hexdigest()=='c755bc714e63f21301521896a61e1099340d71779865daf7fa5d9806f6743694'
assert read(0x9b000140,8)==b'AmebaZII'
assert b'\x55\x23' in read(0x9b02576e if segments[1][1]==0xf4140 else 0x9b026774,4)
if __name__=='__main__':
 for a in sys.argv[1:]:
  addr,_,n=a.partition(':');dis(int(addr,16),int(n,16) if n else 128)
