import unittest

from scenes import parse_abstract_areas


class AreaDecoderTests(unittest.TestCase):
    # Independently assembled wire fixture with distinct sentinel values.
    # 6-byte header, one envelope, palette control/count, two RGB colors,
    # two motion descriptors, priority and conditional joint descriptor.
    AREA = bytes.fromhex(
        '32 03 12 34 22 01  ff 20 02 c8 07 09 '
        'c3 fe 05 02  11 22 33 44 55 66 '
        '12 04 fa  13 02 f0  80  01 02 04 03')

    def test_variable_record_and_endianness(self):
        program = bytes([2, len(self.AREA)]) + self.AREA
        # Joint count zero omits the selector byte.
        second = self.AREA[:-4] + bytes.fromhex('00 00 ff')
        decoded = parse_abstract_areas(program + bytes([len(second)]) + second + bytes(12))
        first = decoded[0]
        self.assertEqual(first['partition_count'], 3)
        self.assertEqual(first['partition_start'], 2)
        self.assertEqual(first['pattern_parameter'], 0x1234)
        self.assertEqual(first['brightness_curve'], 2)
        self.assertEqual(first['envelopes'][0]['low_hold'], 9)
        self.assertEqual(first['palette'], ((17, 34, 51), (68, 85, 102)))
        self.assertEqual(first['pattern_motion'], (18, 4, 250))
        self.assertEqual(first['area_motion'], (19, 2, 240))
        self.assertEqual((first['priority'], first['schedule']), (128, 3))
        self.assertEqual(decoded[1]['schedule'], 255)
        self.assertIsNone(decoded[1]['joint_selector'])

    def test_truncation_never_consumes_next_record_or_padding(self):
        for size in range(len(self.AREA)):
            # Advertised record itself is shortened; later bytes cannot fill it.
            with self.assertRaises(ValueError, msg=f'area length {size}'):
                parse_abstract_areas(bytes([1, size]) + self.AREA[:size])
        with self.assertRaises(ValueError):
            parse_abstract_areas(bytes([1, len(self.AREA)]) + self.AREA[:-1])
        with self.assertRaises(ValueError):
            parse_abstract_areas(bytes([11]))


if __name__ == '__main__':
    unittest.main()
