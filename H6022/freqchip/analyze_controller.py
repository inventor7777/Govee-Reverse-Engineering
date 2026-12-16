"""Reproduce H6022 image/dispatch/board/effect inventories from the verified dump."""
import argparse
import hashlib
import json
from pathlib import Path
import struct

EXPECTED_SHA256 = '8954a2eb9a6166544da9f8d6ad7d2533541bc530ab038eac285e1579f8a086a5'
BASE = 0x01000000


def inventory(raw, images=('primary', 'secondary')):
    if len(raw) != 0x100000 or hashlib.sha256(raw).hexdigest() != EXPECTED_SHA256:
        raise ValueError('Unexpected H6022 controller backup')
    report = {'sha256': EXPECTED_SHA256, 'active_slot': 'not established', 'images': {}}
    for name, slot, registry in [('primary', 0, 0x404d4), ('secondary', 0x69000, 0x41e14)]:
        if name not in images:
            continue
        image = raw[slot:slot+0x69000]
        def string(ptr):
            if not BASE <= ptr < BASE + len(image): raise ValueError('Invalid string pointer')
            return image[ptr-BASE:].split(b'\0', 1)[0].decode('ascii')
        dispatch = {}
        for j in range(4):
            family, table, count = struct.unpack_from('<III', image, registry+j*12)
            dispatch[f'{family:02X}'] = [
                {'command': f'{c:02X}', 'handler': f'{h&~1:08X}'}
                for c,h in (struct.unpack_from('<II',image,table-BASE+k*8) for k in range(count))]
        # Identify effect tables by the ab_music registry record, not string position alone.
        matches = []
        for at in range(0x3c000, len(image)-16, 4):
            ptr, identifier, kind, callback = struct.unpack_from('<IIII', image, at)
            if identifier == 255 and kind in (1,2) and BASE <= ptr < BASE+len(image):
                try:
                    if string(ptr) == 'ab_music': matches.append(at)
                except (UnicodeError,ValueError): pass
        if len(matches) != 1: raise ValueError('Ambiguous music registry')
        music_start = matches[0]
        music = []
        for at in range(music_start, len(image)-16, 16):
            ptr, identifier, kind, callback = struct.unpack_from('<IIII', image, at)
            if identifier > 255 or kind not in (1,2): break
            operations = struct.unpack_from('<III', image, callback-BASE)
            music.append({'name':string(ptr),'id':identifier,'kind_raw':kind,
                          'ops_table':f'{callback:08X}',
                          'operations':[f'{p&~1:08X}' for p in operations]})
        diy_start = music_start - 12*16
        diy = []
        for at in range(diy_start,music_start,16):
            ptr, identifier, callback, extra = struct.unpack_from('<IIII', image, at)
            diy.append({'name':string(ptr),'id':identifier,'callback':f'{callback&~1:08X}'})
        scenes = []
        at = diy_start - 12
        while at > 0x3c000:
            ptr, identifier, callback = struct.unpack_from('<III', image, at)
            if not (BASE <= ptr < BASE+len(image) and identifier < 65536 and BASE < callback < BASE+0x3f000 and callback & 1): break
            try: title = string(ptr)
            except (UnicodeError,ValueError): break
            scenes.insert(0,{'name':title,'id':identifier,'callback':f'{callback&~1:08X}'})
            at -= 12
        board_records = []
        for at in range(0x3c000,len(image)-32,4):
            if image[at:at+8] == b'H6022\0\0\0':
                board_records.append({'address':f'{BASE+at:08X}','sku':'H6022',
                                      'logical_segments':image[at+16],
                                      'led_positions':struct.unpack_from('<H',image,at+14)[0],
                                      'record_hex':image[at:at+32].hex()})
        copies = []
        for at in range(0x3c000,len(image)-12,4):
            src,start,end=struct.unpack_from('<III',image,at)
            if BASE < src < BASE+len(image) and 0x20000000 <= start < end <= 0x2000c400:
                copies.append({'table':f'{BASE+at:08X}','source':f'{src:08X}','destination':f'{start:08X}','length':end-start})
        report['images'][name] = {'raw_offset':slot,'registry':f'{BASE+registry:08X}',
            'header_words':[f'{v:08X}' for v in struct.unpack_from('<24I',image)],
            'startup_copies':copies,'board_records':board_records,'dispatch':dispatch,
            'legacy_scenes':scenes,'DIY_effects':diy,'music_effects':music}
    return report


if __name__ == '__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('dump',type=Path);p.add_argument('output',type=Path)
    p.add_argument('--image', choices=['primary','secondary'], help='Analyze only the selected application')
    args=p.parse_args()
    result=inventory(args.dump.read_bytes(), (args.image,) if args.image else ('primary','secondary'))
    with args.output.open('x') as output: json.dump(result,output,indent=2);output.write('\n')
    for name,image in result['images'].items():
        print(name, sum(map(len,image['dispatch'].values())), 'commands;',len(image['legacy_scenes']), 'legacy scenes;',len(image['DIY_effects']),'DIY;',len(image['music_effects']),'music')
