import io
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch
from probe_bootloader import dump_flash, enable_reads, exact, handshake, read_flash, read_request, wait_for


class Port(io.BytesIO):
    def __init__(self, response):
        super().__init__(response)
        self.sent = []

    def write(self, data):
        self.sent.append(data)


class ProbeTest(unittest.TestCase):
    def test_handshake_retries_each_banner(self):
        port = Port(b"noisefreqchipfreqchipok")
        handshake(port, 1)
        self.assertEqual(port.sent, [b"FR801HOK", b"FR801HOK"])

    def test_flash_request_and_ack(self):
        request = read_request(0x1234, 256)
        self.assertEqual(request, bytes.fromhex("08 34 12 00 00 00 01"))
        port = Port(b"noise" + b"\x09" + request[1:] + bytes(range(256)))
        wait_for(port, b"\x09" + request[1:], 1)
        self.assertEqual(exact(port, 256), bytes(range(256)))

    def test_bounds_and_truncation(self):
        for offset, size in ((-1, 1), (0, 0), (0, 257), (0xFFFFF, 2)):
            with self.assertRaises(ValueError):
                read_request(offset, size)
        with self.assertRaises(TimeoutError):
            exact(Port(b"short"), 32)
        with self.assertRaises(TimeoutError):
            wait_for(Port(b"wrong"), b"ok", .001)

    def test_read_enable_and_flash_reply(self):
        port = Port(b"\x07" + bytes(6))
        enable_reads(port)
        self.assertEqual(port.sent, [bytes.fromhex("06 00 00 00 00 05 00") + b"MAGIC"])
        port = Port(bytes.fromhex("09 00 00 00 00 04 00") + b"test")
        self.assertEqual(read_flash(port, 0, 4), b"test")
        self.assertEqual(port.sent, [bytes.fromhex("08 00 00 00 00 04 00")])

    def test_verified_dump_and_no_overwrite(self):
        with tempfile.TemporaryDirectory() as folder:
            destination = Path(folder) / "backup.bin"
            with patch("probe_bootloader.read_flash", return_value=b"x" * 256) as read, patch("builtins.print"):
                dump_flash(None, destination)
            self.assertEqual(read.call_count, 8192)
            self.assertEqual(destination.read_bytes(), b"x" * 0x100000)
            with self.assertRaises(FileExistsError):
                dump_flash(None, destination)
            self.assertFalse(destination.with_suffix(".bin.partial").exists())

    def test_mismatch_keeps_partial_only(self):
        with tempfile.TemporaryDirectory() as folder:
            destination = Path(folder) / "backup.bin"
            with patch("probe_bootloader.read_flash", side_effect=[b"x" * 256, b"y" * 256]):
                with self.assertRaises(ValueError):
                    dump_flash(None, destination)
            self.assertFalse(destination.exists())
            self.assertTrue(destination.with_suffix(".bin.partial").exists())


if __name__ == "__main__":
    unittest.main()
