import unittest

from codec import inner, parse_frame
from extended import (a3_frames, cylinder_buffer_index, fragment_a3,
                      motion_threshold, night_configuration, parse_activation,
                      reassemble_a3)


class ExtendedProtocolTests(unittest.TestCase):
    def test_grid_corners_and_bijection(self):
        # Direct coordinates from the 11-by-12 renderer, not optical orientation.
        self.assertEqual([cylinder_buffer_index(p) for p in (0, 11, 120, 131)],
                         [10, 131, 0, 121])
        self.assertEqual(set(map(cylinder_buffer_index, range(132))), set(range(132)))
        for bad in (-1, 132):
            with self.assertRaises(ValueError):
                cylinder_buffer_index(bad)

    def test_motion_wire_and_threshold(self):
        opcode, block = parse_frame(night_configuration(True, (23, 0), (7, 0)))
        self.assertEqual(opcode, 0x83)
        self.assertEqual(block, inner(bytes.fromhex('33 30 01 17 00 07 00 46 14')))
        self.assertEqual([motion_threshold(x) for x in (0, 70, 96, 99, 100)],
                         [110, 54, 30, 30, 30])
        with self.assertRaises(ValueError):
            night_configuration(True, (24, 0), (7, 0))

    def test_sensor_report_fixture(self):
        # 01015034 emits event13(value1); 0100AE2C emits outer4A [01,00].
        self.assertEqual(parse_activation(bytes.fromhex('55 01 02 00 00 00 4a 01 00 a3')), 1)

    def test_minimal_fragment_fixture(self):
        blocks = fragment_a3(bytes.fromhex('58 5a'))
        self.assertEqual(blocks[0], bytes.fromhex('a3 00 01 02 58 5a') + bytes(13) + b'\xa2')
        self.assertEqual(blocks[1], b'\xa3\xff' + bytes(17) + b'\x5c')
        self.assertEqual(reassemble_a3(blocks), b'\x58\x5a' + bytes(30))

    def test_multifragment_boundaries_and_failures(self):
        for size in (1, 15, 16, 32, 33, 422, 508):
            payload = bytes((x % 256 for x in range(size)))
            blocks = fragment_a3(payload)
            self.assertEqual(reassemble_a3(blocks)[:size], payload)
            self.assertEqual([parse_frame(f)[1] for f in a3_frames(payload)], blocks)
        blocks = fragment_a3(bytes(range(70)))
        for damaged in (blocks[:-1], [blocks[0], blocks[2], blocks[1], *blocks[3:]]):
            with self.assertRaises(ValueError):
                reassemble_a3(damaged)
        blocks[-1] = blocks[-1][:-1] + bytes([blocks[-1][-1] ^ 1])
        with self.assertRaises(ValueError):
            reassemble_a3(blocks)
        with self.assertRaises(ValueError):
            fragment_a3(bytes(509))


if __name__ == '__main__':
    unittest.main()
