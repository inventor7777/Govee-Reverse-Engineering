"""Offline helpers for the H6022 1.00.14 static protocol map; no device I/O."""
from functools import reduce
from operator import xor

from codec import command, frame, inner, parse_frame


def cylinder_buffer_index(position):
    """Map uploaded grid position to RGB-buffer position (01025918)."""
    if not isinstance(position, int) or not 0 <= position < 132:
        raise ValueError('Cylinder position must be 0..131')
    y, x = divmod(position, 12)
    return x * 11 + 10 - y


def motion_threshold(sensitivity):
    if not isinstance(sensitivity, int) or not 0 <= sensitivity <= 100:
        raise ValueError('Sensitivity must be 0..100')
    return 30 + 4 * ((100 - sensitivity) // 5)


def night_configuration(enabled, start, end, sensitivity=70, brightness=20):
    """Encode 3330. Times are (hour, minute); equal times disable the window."""
    motion_threshold(sensitivity)
    for time in (start, end):
        if len(time) != 2 or not 0 <= time[0] < 24 or not 0 <= time[1] < 60:
            raise ValueError('Expected (hour0..23, minute0..59)')
    if not 0 <= brightness <= 100:
        raise ValueError('Brightness must be 0..100')
    return command(bytes([0x33, 0x30, bool(enabled), *start, *end,
                          sensitivity, brightness]))


def parse_activation(raw):
    """Return the raw 4A event value; 01 00 is the traced night activation."""
    opcode, data = parse_frame(raw)
    if opcode != 0x4A or len(data) != 2 or data[1] != 0:
        raise ValueError('Expected outer4A with event and zero reserved byte')
    return data[0]


def fragment_a3(logical):
    """Return inner blocks for [subcommand, data...], using a bounded buffer.

    The SDK uses a shared reassembly buffer. This helper conservatively limits
    padded content to508 bytes (30 fragments); individual command limits apply
    independently. It does not validate scene/effect semantics.
    """
    logical = bytes(logical)
    if not logical or len(logical) > 508:
        raise ValueError('Logical A3 payload must contain 1..508 bytes')
    count = max(2, 1 + (max(0, len(logical) - 15) + 16) // 17)
    blocks = [inner(bytes([0xA3, 0, 1, count]) + logical[:15])]
    for index in range(1, count):
        sequence = 0xFF if index == count - 1 else index
        at = 15 + (index - 1) * 17
        blocks.append(inner(bytes([0xA3, sequence]) + logical[at:at + 17]))
    return blocks


def reassemble_a3(blocks):
    """Check the complete ordered sequence and return logical bytes + padding.

    Actual data length belongs to the subcommand format. Do not strip trailing
    zeros: black RGB values and little-endian numbers can end with zero bytes.
    """
    blocks = list(blocks)
    if not 2 <= len(blocks) <= 30:
        raise ValueError('Expected 2..30 A3 fragments')
    for block in blocks:
        if len(block) != 20 or block[0] != 0xA3 or reduce(xor, block):
            raise ValueError('Invalid A3 framing/checksum')
    if blocks[0][1] != 0 or blocks[0][3] != len(blocks):
        raise ValueError('Invalid A3 start/count')
    for index, block in enumerate(blocks[1:], 1):
        expected = 0xFF if index == len(blocks) - 1 else index
        if block[1] != expected:
            raise ValueError('Missing, duplicated or reordered A3 fragment')
    return blocks[0][4:19] + b''.join(b[2:19] for b in blocks[1:])


def a3_frames(logical):
    """One outer83 frame per fragment, preserving upload order."""
    return [frame(0x83, block) for block in fragment_a3(logical)]
