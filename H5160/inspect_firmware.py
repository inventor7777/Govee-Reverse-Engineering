"""Read-only Thumb disassembly of the verified H5160 backup; addresses VA:length."""
from pathlib import Path
import hashlib,struct,sys
from capstone import Cs,CS_ARCH_ARM,CS_MODE_THUMB
from capstone.arm import ARM_INS_LDR,ARM_OP_MEM,ARM_REG_PC
b=(Path(__file__).parent / "private" / 'h5160-full-backup-20261103-160136.bin').read_bytes()
assert hashlib.sha256(b).hexdigest()=='b7f0220685cea0f612fe2f760cc07265b5f171982ab5509bc72beea5b0f90082'
base=0xec000 if '--slot2' in sys.argv else 0xc000
code=base+0x8120
length,va=struct.unpack_from('<II',b,code)
ro=(code+32+length+0x3fff)&~0x3fff
# Section headers use the next 0x120 position within the flash page.
ro+=0x120
rlen,rva=struct.unpack_from('<II',b,ro)
segments=[(0x10000480,base+0x220,struct.unpack_from('<I',b,base+0x200)[0]),(va,code+32,length),(rva,ro+32,rlen)]
assert b[code+32:code+40]==b'AmebaZII' and rva==0x9b800140
cs=Cs(CS_ARCH_ARM,CS_MODE_THUMB);cs.detail=True

def off(a):
 for v,f,n in segments:
  if v<=a<v+n:return f+a-v
 raise ValueError(hex(a))
def read(a,n):return b[off(a):off(a)+n]
def u32(a):return struct.unpack('<I',read(a,4))[0]
def dis(a,n):
 for i in cs.disasm(read(a,n),a):
  extra=''
  if i.id==ARM_INS_LDR and len(i.operands)>1 and i.operands[1].type==ARM_OP_MEM and i.operands[1].mem.base==ARM_REG_PC:
   try:
    value=u32(((i.address+4)&~3)+i.operands[1].mem.disp);extra=f' ; {value:#x}'
    try:
     s=read(value,120).split(b'\0')[0]
     if s and all(32<=x<127 or x in (10,13) for x in s):extra+=' '+repr(s.decode())
    except ValueError:pass
   except ValueError:pass
  print(f'{i.address:08x}: {i.mnemonic:9} {i.op_str}{extra}')
if __name__=='__main__':
 for arg in sys.argv[1:]:
  if arg.startswith('--'):continue
  a,_,n=arg.partition(':');dis(int(a,16),int(n,16) if n else 128)
