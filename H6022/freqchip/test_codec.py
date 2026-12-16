import unittest
from codec import *

class CodecTest(unittest.TestCase):
    def test_status_query_known_wire_bytes(self):
        self.assertEqual(frame(0x82).hex(), '55010000000082d8')

    def test_segment_mask_uses_traced_reserved_gap(self):
        cmd, payload = parse_frame(segment_color(0x4001, [255, 0, 0], 2700))
        self.assertEqual(cmd, 0x83)
        self.assertEqual(payload[:14].hex(), '33051501ff00000a8c0000000140')
        self.assertEqual(reduce(xor, payload), 0)
        for mask in (0, 0x8000):
            with self.assertRaises(ValueError): segment_color(mask, [0,0,0])

    def test_checksum_and_truncation_rejected(self):
        raw = brightness(50)
        for bad in (raw[:-1], raw[:-1]+bytes([raw[-1]^1]), raw+b'\0'):
            with self.assertRaises(ValueError): parse_frame(bad)

    def test_five_three_segment_status_pages(self):
        base = bytes([13, 0, 1, 50, 0, 0, 0, 5, 255, 0, 0, 0, 0])
        pages = b''.join(inner(bytes([0xAA, 0xA5, page])+bytes([50,255,0,0])*3) for page in range(1,6))
        decoded = status(frame(0xC1, base+pages))
        self.assertEqual(set(decoded['segments']), set(range(15)))
        self.assertEqual(decoded['segments'][14], {'brightness':50,'rgb':[255,0,0]})
        corrupt = bytearray(pages); corrupt[4] ^= 1
        with self.assertRaises(ValueError): status(frame(0xC1, base+corrupt))

    def test_limits_follow_firmware_validator(self):
        for k in (1,2699,6501):
            with self.assertRaises(ValueError): color([0,0,0], k)
        for k in (0,2700,6500): color([0,0,0], k)
