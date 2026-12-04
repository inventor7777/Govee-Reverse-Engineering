"""Offline H7131 command/pin checks against the hash-pinned vendor image."""
import contextlib
import json
import struct
from pathlib import Path
import inspect_firmware as fw
root=Path(__file__).resolve().parent / "private"
raw=fw.read(0x9b80f6cc,120)
table=[]
for i in range(20):
    command,tx,reply=struct.unpack_from('<HHH',raw,i*6)
    table.append({'index':i,'command':f'0x{command:02X}','tx_payload_length':tx,'reply_metadata':reply})
assert table[1]['reply_metadata']==14 and table[2]['tx_payload_length']==14
assert table[16]['command']=='0x09' and all(r['command']!='0x08' for r in table)
assert [0x9b02997a+v*2 for v in fw.read(0x9b02997a,5)]==[0x9b029980]*3+[0x9b0299a0,0x9b0299ba]
assert [fw.u32(0x100008a0+i*0x74) for i in range(3)]==[2,11,3]
(root/'command-table.json').write_text(json.dumps(table,indent=2)+'\n')
with (root/'analysis-disassembly.txt').open('w') as output,contextlib.redirect_stdout(output):
    for address,size,label in [
        (0x9b0398fc,0x70,'UART init: PA14/13,9600,8N1'),
        (0x9b029b68,0x150,'TX frame builder'),
        (0x9b0298e0,0x60,'Additive checksum'),
        (0x9b02915c,0x9e,'Status field logger'),
        (0x9b029234,0x68,'Warning bit logger'),
        (0x9b02a122,0xa0,'14 byte full status copy'),
        (0x9b02996c,0x70,'Panel mode decoder; TBB bytes are data'),
        (0x9b02a8b0,0x50,'Oscillation bit6'),
        (0x9b02a966,0x50,'Child lock bit7'),
        (0x9b02a9e2,0x30,'Display auto off bit5'),
        (0x9b029648,0x70,'Timer normal BE16 transmit'),
        (0x9b029474,0x1c,'Target4000..8600 check'),
        (0x9b02e728,0x90,'Wi-Fi Auto service start'),
        (0x9b02e7b8,0x30,'Auto shutdown reduces output to1'),
        (0x9b02eeaa,0xe0,'Auto reached target; output0 when sufficiently above target'),
        (0x9b02a31c,0x10,'Full status light event invokes toggle'),
        (0x9b02e1dc,0x100,'Night light0/1/2 off/on/toggle'),
        (0x9b02fa2c,0x44,'PWM initialized from pin table'),
        (0x9b02fa70,0x70,'RGB PWM output'),
    ]:
        print('\n###',label)
        fw.dis(address,size)
print('Table, mode branches and PWM pin self-checks passed')
