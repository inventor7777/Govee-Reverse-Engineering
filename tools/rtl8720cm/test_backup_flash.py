import unittest
from unittest.mock import Mock, patch
from backup_flash import verified_block


class VerifiedBlockTest(unittest.TestCase):
    def test_discards_data_from_failed_hash_check(self):
        def corrupt():
            yield b'bad!'
            raise ValueError('ROM hash mismatch')
        reader = Mock()
        reader.memory_read.side_effect = [corrupt(), iter([b'good'])]
        with patch('backup_flash.time.sleep'):
            self.assertEqual(verified_block(reader, 0, 4), b'good')
        reader.link.assert_called_once()

    def test_bounded_retries_on_short_blocks(self):
        reader = Mock()
        reader.memory_read.side_effect = lambda *a, **kw: iter([b'x'])
        with patch('backup_flash.time.sleep'), self.assertRaises(ValueError):
            verified_block(reader, 0, 4, attempts=2)
        self.assertEqual(reader.memory_read.call_count, 2)
