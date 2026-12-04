# Run with the existing Capstone Python environment; arguments are VA:length in hex.
# Slot 1 contains the H5127 radar/PIR logic and matches the supplied boot capture.
# Read-only; never accesses the device.
from pathlib import Path
from capstone import *
from capstone.arm import *
import struct,sys
b=(Path(__file__).parent / "private" / 'h5127-full-backup-20261031-121430.bin').read_bytes()
segments=[(0x10000480,0xc220,0x2a00),(0x9b000140,0x10140,0x8e708),(0x9b800140,0xa0140,0x28b00)]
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
assert hashlib.sha256(b).hexdigest()=='b22f5f31734ff4814e56f61edadb5631edf2913a34276bc886db19ded9db468d'
assert read(0x9b000140,8)==b'AmebaZII'
if __name__=='__main__':
 for a in sys.argv[1:]:
  addr,_,n=a.partition(':');dis(int(addr,16),int(n,16) if n else 128)
