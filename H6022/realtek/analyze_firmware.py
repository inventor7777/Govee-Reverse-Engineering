"""Extract the verified H6022 Realtek image layout without exporting keys."""
import argparse
import hashlib
import json
import struct
from pathlib import Path

SHA256 = 'fa95749476973fe99ecae2de11dae66711006e932fd6fa222b565f1aff0d7a2b'

def analyze(data):
    if hashlib.sha256(data).hexdigest() != SHA256:
        raise ValueError('Not the verified H6022 Realtek backup')
    u32 = lambda offset: struct.unpack_from('<I', data, offset)[0]
    parts = []
    for index in range(data[0xc4] + 1):
        offset, length, kind = struct.unpack_from('<IIB', data, 0xe0 + index * 64)
        part = dict(type=kind, offset=offset, length=length, images=[])
        parts.append(part)
        if kind not in (5, 6):
            continue
        image = offset + 0xe0
        while True:
            serial = u32(image+20)
            record = dict(offset=image, type=data[image+8], serial=serial, sections=[])
            if data[image+8] == 2:
                record['software_version'] = f'{serial % 100000 // 10000}.{serial % 10000 // 100:02d}.{serial % 100:02d}'
            part['images'].append(record)
            section = image + 0xc0
            while True:
                size = u32(section+0x60)
                assert section+0x80+size <= offset+length
                record['sections'].append(dict(offset=section+0x80, length=size,
                    base=u32(section+0x64), entry=u32(section+0x68),
                    type=data[section+8], sce=data[section+9]))
                next_section = u32(section+4)
                if next_section == 0xffffffff:
                    break
                section += next_section
            next_image = u32(image+4)
            if next_image == 0xffffffff:
                break
            image += next_image
    def cstring(offset, limit):
        return data[offset:offset+limit].split(b'\0', 1)[0].decode('ascii')
    return dict(sha256=SHA256, size=len(data), partitions=parts,
        cached_controller=dict(sku=cstring(0x3b202a,12),
            hardware_version=cstring(0x3b2036,12), software_version=cstring(0x3b2042,12)),
        active_realtek_slot='not established from flash alone')

if __name__ == '__main__':
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('backup', type=Path)
    p.add_argument('output', type=Path, help='New JSON file under private/')
    args = p.parse_args()
    result = analyze(args.backup.read_bytes())
    with args.output.open('x') as output:
        output.write(json.dumps(result, indent=2)+'\n')
