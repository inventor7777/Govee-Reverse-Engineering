"""Offline H6022 UART framing and statically traced basic-light commands; no I/O."""
from functools import reduce
from operator import xor
import struct

SEGMENTS = 15
ALL_SEGMENTS = (1 << SEGMENTS) - 1


def frame(command, payload=b''):
    if not 0 <= command <= 255 or len(payload) > 512:
        raise ValueError('Invalid outer command/payload')
    raw = b'\x55\x01' + struct.pack('<I', len(payload)) + bytes([command]) + payload
    return raw + bytes([sum(raw) & 255])


def parse_frame(raw):
    if len(raw) < 8 or raw[:2] != b'\x55\x01':
        raise ValueError('Invalid header')
    size = struct.unpack_from('<I', raw, 2)[0]
    if len(raw) != size + 8 or sum(raw[:-1]) & 255 != raw[-1]:
        raise ValueError('Invalid length/checksum')
    return raw[6], raw[7:-1]


def inner(prefix):
    if not 2 <= len(prefix) <= 19:
        raise ValueError('Invalid inner command length')
    raw = prefix.ljust(19, b'\0')
    return raw + bytes([reduce(xor, raw)])


def command(prefix):
    return frame(0x83, inner(prefix))


def _mask(mask):
    if not 1 <= mask <= ALL_SEGMENTS:
        raise ValueError('Mask must select H6022 segments 0..14')
    return mask.to_bytes(2, 'little')


def _color(rgb, kelvin):
    if len(rgb) != 3 or any(not 0 <= c <= 255 for c in rgb):
        raise ValueError('Expected three RGB bytes')
    if kelvin != 0 and not 2700 <= kelvin <= 6500:
        raise ValueError('Kelvin must be zero or 2700..6500')
    return bytes(rgb) + kelvin.to_bytes(2, 'big')


def power(enabled):
    return frame(0x86, bytes([bool(enabled)]))


def brightness(percent):
    if not 0 <= percent <= 100:
        raise ValueError('Brightness outside 0..100')
    return frame(0x87, bytes([percent]))


def color(rgb, kelvin=0):
    return frame(0x88, _color(rgb, kelvin))


def segment_color(mask, rgb, kelvin=0):
    return command(b'\x33\x05\x15\x01' + _color(rgb, kelvin) + b'\0\0\0' + _mask(mask))


def segment_brightness(mask, percent):
    if not 0 <= percent <= 100:
        raise ValueError('Brightness outside 0..100')
    return command(b'\x33\x05\x15\x02' + bytes([percent]) + _mask(mask))


def scene(identifier):
    if not 0 <= identifier <= 65535:
        raise ValueError('Scene ID outside 16 bits')
    return command(b'\x33\x05\x04' + identifier.to_bytes(2, 'little'))


def status(raw):
    cmd, payload = parse_frame(raw)
    if cmd != 0xC1 or len(payload) < 13 or payload[0] != 13 or (len(payload) - 13) % 20:
        raise ValueError('Invalid C1 layout')
    blocks = [payload[i:i+20] for i in range(13, len(payload), 20)]
    segments = {}
    for block in blocks:
        if block[0] != 0xAA or reduce(xor, block):
            raise ValueError('Invalid status block')
        if block[1] == 0xA5:
            page = block[2]
            if not 1 <= page <= 5:
                raise ValueError('Invalid segment status page')
            for slot in range(3):
                at = 3 + 4 * slot
                segments[(page-1)*3+slot] = {'brightness': block[at], 'rgb': list(block[at+1:at+4])}
    return {'power': payload[2], 'brightness': payload[3], 'base_mode': payload[7],
            'rgb': list(payload[8:11]), 'kelvin': int.from_bytes(payload[11:13], 'big'),
            'segments': segments, 'blocks': [b.hex() for b in blocks]}
