"""Offline tests. No serial port is opened, including the UF2 decoder tests."""
from contextlib import redirect_stdout
from io import BytesIO, StringIO
import json
from pathlib import Path
import sys
import tempfile
from types import SimpleNamespace
import unittest
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import rtl8720cf as tool
from ltchiptool import Family
from uf2tool.models import UF2
from uf2tool.models.enums import Tag
from uf2tool.models.partition import Partition, PartitionTable


LAYOUT = {"part_table": (0, 4096), "boot": (0x4000, 32768),
          "ota1": (0xC000, 0xE0000), "ota2": (0xEC000, 0xE0000)}
PARTS = {0: b"T" * 704, 0x4000: b"B" * 32672,
         0xC000: b"A" * 9001, 0xEC000: b"\xff" * 4096}
IMAGE = {"sha256": "test", "board": "generic-rtl8720cf-2mb-896k"}
CHIP = {"register_400001f0": 0x40000533, "flash_interface": 1}


class FakeROM:
    def __init__(self):
        self.flash = bytearray(b"\xa5" * tool.FLASH_SIZE)
        self.writes = []
        self.fail_offset = None
        self.corrupt_offset = None
        self.s = SimpleNamespace(write_timeout=None)

    def link(self):
        pass

    def register_read(self, address):
        return 0x40000533 if address == 0x400001F0 else 1 << 5

    def close(self):
        pass

    def memory_read(self, offset, length, **kwargs):
        yield bytes(self.flash[offset:offset + length])

    def flash_read_hash(self, offset, length):
        return bytes.fromhex(tool.digest(self.flash[offset:offset + length]))

    def memory_write(self, offset, stream, **kwargs):
        data = stream.read()
        self.writes.append(offset)
        if offset == self.fail_offset:
            self.flash[offset:offset + 512] = b"\x00" * 512
            raise TimeoutError("Simulated power loss")
        self.flash[offset:offset + len(data)] = data
        if offset == self.corrupt_offset:
            self.flash[offset] ^= 1


def make_uf2(path, board=IMAGE["board"], layout=LAYOUT, overlap=False):
    output = BytesIO()
    uf2 = UF2(output)
    uf2.family = Family.get(name="realtek-ambz2")
    uf2.tags = {Tag.OTA_FORMAT_2: b"\x02", Tag.BOARD: board.encode()}
    table = PartitionTable(partitions=[Partition(name=name, flash_name="flash0",
                            offset=offset, length=length)
                            for name, (offset, length) in layout.items()])
    uf2.tags[Tag.FAL_PTABLE] = table.pack(name_len=16)
    for name in ("ota1", "boot", "part_table", "ota2"):
        info = {Tag.OTA_PART_INFO: b"\x00\x00\x10" + name.encode() + b"\x00"}
        if name == "ota1":
            # Valid LibreTiny pattern: erased placeholder, then real header.
            uf2.store(0, b"\xff" * 4096, info)
            uf2.store(4096, PARTS[0xC000][4096:], {})
            uf2.store(0, PARTS[0xC000][:4096], info)
            if overlap:
                uf2.store(0, b"X" * 256, info)
        else:
            uf2.store(0, PARTS[LAYOUT[name][0]], info)
    uf2.write()
    path.write_bytes(output.getvalue())


class FlasherTest(unittest.TestCase):
    def test_probe_mac_prefers_efuse_without_reading_flash(self):
        rom = FakeROM()
        with patch.object(tool, "efuse_mac", return_value="D4:AD:FC:3D:E1:69"), \
                patch.object(rom, "memory_read", side_effect=AssertionError("Flash read")), \
                redirect_stdout(StringIO()) as output:
            tool.probe_mac(rom)
        self.assertIn("Wi-Fi eFuse MAC: D4:AD:FC:3D:E1:69", output.getvalue())

    def test_probe_mac_fallback_reads_only_configuration_sector(self):
        rom = FakeROM()
        rom.flash[0x1F2018:0x1F2029] = b"d4:ad:fc:3d:e1:69"
        with patch.object(tool, "efuse_mac", return_value=None), \
                patch.object(rom, "memory_read", wraps=rom.memory_read) as read, \
                redirect_stdout(StringIO()) as output:
            tool.probe_mac(rom)
        read.assert_called_once_with(0x1F2000, 4096, use_flash=True, hash_check=True)
        self.assertIn("Wi-Fi flash MAC (ASCII at 0x1F2018): D4:AD:FC:3D:E1:69", output.getvalue())
        self.assertEqual(rom.writes, [])

    def test_flash_mac_rejects_invalid_fields_and_ignores_other_identifier(self):
        rom = FakeROM()
        rom.flash[0x1F2000:0x1F2011] = b"D4:AD:FC:3D:E1:69"
        for field in (b"\xff" * 17, b"00:00:00:00:00:00", b"FF:FF:FF:FF:FF:FF",
                      b"01:AD:FC:3D:E1:69", b"D4-AD-FC-3D-E1-69"):
            with self.subTest(field=field):
                rom.flash[0x1F2018:0x1F2029] = field
                self.assertIsNone(tool.flash_mac(rom))
        with patch.object(rom, "memory_read", return_value=iter([b"short"])):
            with self.assertRaisesRegex(ValueError, "Incomplete"):
                tool.flash_mac(rom)

    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        self.log = redirect_stdout(StringIO())
        self.log.__enter__()
        self.addCleanup(self.log.__exit__, None, None, None)

    def test_real_uf2_decoder(self):
        path = self.root / "test.uf2"
        make_uf2(path)
        image, parts, layout = tool.load_image(path)
        self.assertEqual(parts, PARTS)
        self.assertEqual(layout, LAYOUT)
        self.assertEqual(image["sha256"], tool.digest(path.read_bytes()))
        with self.assertRaisesRegex(ValueError, "SHA256"):
            tool.load_image(path, "wrong")

    def test_cli_inspect_never_opens_serial_and_flash_writes_report(self):
        path = self.root / "test.uf2"
        make_uf2(path)
        with patch.object(tool, "PacedROM", side_effect=AssertionError("Serial opened")):
            self.assertEqual(tool.main(["inspect", str(path)]), 0)
        rom = FakeROM()
        with patch.object(tool, "PacedROM", return_value=rom):
            self.assertEqual(tool.main(["flash", str(path), "--port", "SIMULATED",
                                       "--output-dir", str(self.root / "sessions"),
                                       "--yes", "--no-boot"]), 0)
        session = next((self.root / "sessions").iterdir())
        report = json.loads((session / "report.json").read_text())
        self.assertTrue(report["flash_verified"])
        self.assertTrue(report["protected_regions_verified"])
        self.assertNotIn("boot_requested", report)

    def test_rejects_conflicting_overlaps_and_truncated_uf2(self):
        path = self.root / "test.uf2"
        make_uf2(path, overlap=True)
        with self.assertRaisesRegex(ValueError, "duplicate"):
            tool.load_image(path)
        make_uf2(path)
        path.write_bytes(path.read_bytes()[:-512])
        with self.assertRaisesRegex(ValueError, "block count"):
            tool.load_image(path)
        path.write_bytes(b"broken")
        with self.assertRaisesRegex(ValueError, "512-byte"):
            tool.load_image(path)

    def test_board_layout_and_region_guards(self):
        table = SimpleNamespace(partitions=[SimpleNamespace(name=name, offset=a,
                                length=n, flash_name="flash0") for name, (a, n) in LAYOUT.items()])
        ctx = SimpleNamespace(board_name=IMAGE["board"], part_table=table)
        self.assertEqual(tool.layout_from_context(ctx), LAYOUT)
        ctx.board_name = "generic-rtl8720cm"
        with self.assertRaisesRegex(ValueError, "Unsupported board"):
            tool.layout_from_context(ctx)
        ctx.board_name = IMAGE["board"]
        table.partitions[0].offset = 0x1000
        with self.assertRaisesRegex(ValueError, "addresses"):
            tool.layout_from_context(ctx)
        for invalid in ({**PARTS, 0x1F2000: b"x"},
                        {**PARTS, 0xEC000: b"\x00" * 4096},
                        {**PARTS, 0xC000: b"x" * (0xE0000 + 1)},
                        {**PARTS, 0: b""}):
            with self.assertRaises(ValueError):
                tool.validate_regions(invalid, LAYOUT)

    def test_supported_layout_variants(self):
        for board, size, start in ((IMAGE["board"], 0xE0000, 0x10000),
                                  ("generic-rtl8720cf-2mb-992k", 0xF8000, 0xC000)):
            layout = {**LAYOUT, "ota1": (start, size), "ota2": (start + size, size)}
            table = SimpleNamespace(partitions=[SimpleNamespace(name=name, offset=a,
                                    length=n, flash_name="flash0") for name, (a, n) in layout.items()])
            self.assertEqual(tool.layout_from_context(SimpleNamespace(board_name=board,
                                                part_table=table)), layout)
            path = self.root / f"{start:x}-{size:x}.uf2"
            make_uf2(path, board=board, layout=layout)
            image, parts, actual = tool.load_image(path)
            self.assertEqual(actual, layout)
            self.assertEqual(parts[start], PARTS[0xC000])

    def test_prepare_preserves_partial_sectors_and_install_preserves_everything_else(self):
        rom = FakeROM()
        before = bytes(rom.flash)
        plan = tool.prepare_plan(rom, PARTS, LAYOUT, self.root, IMAGE, CHIP)
        self.assertEqual(rom.writes, [])
        report = {}
        tool.install(rom, plan, self.root, report)
        expected = bytearray(before)
        for offset, data in PARTS.items():
            expected[offset:offset + len(data)] = data
        self.assertEqual(rom.flash, expected)
        self.assertEqual(rom.writes, [0xC000, 0x4000, 0, 0xEC000])
        self.assertTrue(report["flash_verified"])
        rom.writes.clear()
        tool.install(rom, plan, self.root, {})
        self.assertEqual(rom.writes, [])

    def test_resume_after_partial_write_and_reject_wrong_unit_or_tampered_plan(self):
        rom = FakeROM()
        plan = tool.prepare_plan(rom, PARTS, LAYOUT, self.root, IMAGE, CHIP)
        rom.fail_offset = 0
        with self.assertRaises(TimeoutError):
            tool.install(rom, plan, self.root, {})
        rom.fail_offset = None
        resumed = tool.load_plan(self.root, IMAGE, PARTS, LAYOUT, CHIP)
        rom.writes.clear()
        tool.install(rom, resumed, self.root, {})
        self.assertEqual(rom.writes, [0, 0xEC000])
        rom.flash[0x1F2000] ^= 1
        with self.assertRaisesRegex(ValueError, "Untouched region differs"):
            tool.install(rom, resumed, self.root, {})
        target = self.root / plan["regions"][0]["file"]
        target.write_bytes(b"damaged")
        with self.assertRaisesRegex(ValueError, "corrupt"):
            tool.load_plan(self.root, IMAGE, PARTS, LAYOUT, CHIP)

    def test_verification_failure_stops_before_next_region(self):
        rom = FakeROM()
        plan = tool.prepare_plan(rom, PARTS, LAYOUT, self.root, IMAGE, CHIP)
        rom.corrupt_offset = 0xC000
        with self.assertRaisesRegex(ValueError, "Verification failed"):
            tool.install(rom, plan, self.root, {})
        self.assertEqual(rom.writes, [0xC000])

    def test_backup_and_chip_guards(self):
        rom = FakeROM()
        result = tool.backup(rom, self.root)
        self.assertEqual((self.root / "backup.bin").read_bytes(), rom.flash)
        self.assertEqual(result["sha256"], tool.digest(rom.flash))
        for identity, interface in ((0, 1), (0x40000533, 0)):
            rom = SimpleNamespace(link=lambda: None,
                                  register_read=lambda a: identity if a == 0x400001F0 else interface << 5)
            with self.assertRaises(ValueError):
                tool.chip_info(rom)

    def test_failed_backup_is_not_marked_complete(self):
        def broken_read(*args, **kwargs):
            yield b"partial"
            raise TimeoutError("Lost connection")
        rom = SimpleNamespace(memory_read=broken_read)
        with self.assertRaises(TimeoutError):
            tool.backup(rom, self.root)
        self.assertEqual((self.root / "backup.bin.partial").read_bytes(), b"partial")
        self.assertFalse((self.root / "backup.bin").exists())
        self.assertFalse((self.root / "backup.json").exists())

    def test_protected_ranges(self):
        self.assertEqual(tool.protected_ranges([(4096, 4096)]),
                         [(0, 4096), (8192, tool.FLASH_SIZE - 8192)])
        with self.assertRaises(ValueError):
            tool.protected_ranges([(0, 8192), (4096, 4096)])


if __name__ == "__main__":
    unittest.main()
