#!/usr/bin/env python3
"""RTL8720CF UF2 installer using ltchiptool's ROM protocol (115200 baud)."""

import argparse
from datetime import datetime, timezone
from hashlib import sha256
from io import BytesIO
import json
import logging
import re
from pathlib import Path
import sys
import tempfile
import time

# Import order matters: uf2tool imports back into ltchiptool.
import ltchiptool
from ltchiptool.soc.ambz2.util.ambz2tool import AmbZ2Tool
from uf2tool.models import UF2, UploadContext
from uf2tool.models.enums import OTAScheme

FLASH_SIZE = 0x200000
SECTOR_SIZE = 0x1000
BOARDS = {
    "generic-rtl8720cf-2mb-896k": (0xE0000, (0xC000, 0x10000)),
    "generic-rtl8720cf-2mb-992k": (0xF8000, (0xC000,)),
}


def digest(data):
    return sha256(data).hexdigest()


def say(message):
    print(message, flush=True)


class PacedROM(AmbZ2Tool):
    """Same ROM protocol, with the pacing used successfully on our bench."""

    def command(self, cmd):
        self.flush()
        for byte in ("\n" + cmd + "\n").encode():
            self.s.write(bytes([byte]))
            self.s.flush()
            time.sleep(0.01)

    def link(self):
        # Delayed OK bytes can follow an XMODEM ACK. Do not reset the chip.
        for attempt in range(12):
            time.sleep(1)
            try:
                self.ping()
                return
            except (RuntimeError, TimeoutError):
                if attempt == 11:
                    raise


def layout_from_context(ctx):
    if ctx.board_name not in BOARDS:
        raise ValueError(f"Unsupported board: {ctx.board_name!r}")
    names = ("part_table", "boot", "ota1", "ota2")
    if ctx.part_table:
        entries = ctx.part_table.partitions
        if len(entries) != 4 or {p.name for p in entries} != set(names):
            raise ValueError("Unsupported embedded partition table")
        if any(p.flash_name != "flash0" for p in entries):
            raise ValueError("Only flash0 partitions are supported")
        layout = {p.name: (p.offset, p.length) for p in entries}
    else:
        layout = {name: ctx.board.region(name)[:2] for name in names}
    size, starts = BOARDS[ctx.board_name]
    start, length = layout["ota1"]
    if (layout["part_table"] != (0, SECTOR_SIZE) or
            layout["boot"] != (0x4000, 0x8000) or
            start not in starts or length != size or
            layout["ota2"] != (start + size, size) or
            start + 2 * size > FLASH_SIZE):
        raise ValueError("Unsupported partition addresses or sizes")
    return layout


def validate_regions(parts, layout):
    """Only accept a complete first-slot UF2 with an erased second-slot header."""
    if not parts or len(parts) != 4:
        raise ValueError("Expected application, bootloader, table and OTA2-clear regions")
    starts = {layout[name][0]: name for name in layout}
    if set(parts) != set(starts):
        raise ValueError("UF2 region addresses do not match its partition table")
    for offset, payload in parts.items():
        name = starts[offset]
        if not payload or len(payload) > layout[name][1]:
            raise ValueError(f"Invalid {name} length")
    if len(parts[0]) > SECTOR_SIZE:
        raise ValueError("Partition table exceeds one sector")
    ota2 = parts[layout["ota2"][0]]
    if ota2 != b"\xff" * SECTOR_SIZE:
        raise ValueError("OTA2 must contain exactly one erased header sector")


def load_image(path, expected_sha=None):
    raw = path.read_bytes()
    checksum = digest(raw)
    if expected_sha and checksum != expected_sha.lower():
        raise ValueError("UF2 SHA256 does not match --sha256")
    if not raw or len(raw) % 512:
        raise ValueError("UF2 must contain complete 512-byte blocks")
    uf2 = UF2(BytesIO(raw))
    uf2.read()
    if not uf2.family or uf2.family.name != "realtek-ambz2":
        raise ValueError("UF2 is not for the AmebaZ2 family")
    if any(block.block_count != len(uf2.data) for block in uf2.data):
        raise ValueError("UF2 block count is incomplete or inconsistent")
    ctx = UploadContext(uf2)
    layout = layout_from_context(ctx)
    # LibreTiny deliberately replaces an erased OTA1 header at the end of UF2.
    # Reject other overlaps that UploadContext would otherwise silently accept.
    blocks = {}
    for _ in uf2.data:
        item = ctx.read_next(OTAScheme.FLASHER_DUAL_1)
        if item is None:
            break
        name, relative, data = item
        if name not in layout or relative < 0 or relative + len(data) > layout[name][1]:
            raise ValueError("UF2 block exceeds its partition")
        offset = layout[name][0] + relative
        key = (offset, offset + len(data))
        if key in blocks:
            if (name != "ota1" or relative + len(data) > SECTOR_SIZE or
                    blocks[key] != b"\xff" * len(data)):
                raise ValueError("UF2 has conflicting duplicate data blocks")
        blocks[key] = data
    ranges = sorted(blocks)
    if any(a[1] > b[0] for a, b in zip(ranges, ranges[1:])):
        raise ValueError("UF2 has overlapping data blocks")
    ctx = UploadContext(uf2)
    collected = ctx.collect_data(OTAScheme.FLASHER_DUAL_1)
    parts = {offset: stream.getvalue() for offset, stream in (collected or {}).items()}
    validate_regions(parts, layout)
    return {"sha256": checksum, "board": ctx.board_name,
            "firmware": ctx.fw_name, "version": ctx.fw_version}, parts, layout


def sector_span(offset, length):
    start = offset // SECTOR_SIZE * SECTOR_SIZE
    end = (offset + length + SECTOR_SIZE - 1) // SECTOR_SIZE * SECTOR_SIZE
    return start, end - start


def protected_ranges(spans):
    end = 0
    result = []
    for start, length in sorted(spans):
        if start < end or start + length > FLASH_SIZE:
            raise ValueError("Overlapping/out-of-range flash sectors")
        if start > end:
            result.append((end, start - end))
        end = start + length
    if end < FLASH_SIZE:
        result.append((end, FLASH_SIZE - end))
    return result


def read_flash(rom, offset, length):
    data = b"".join(rom.memory_read(offset, length, use_flash=True,
                                    hash_check=True, yield_size=length))
    if len(data) != length:
        raise ValueError(f"Short flash read at 0x{offset:06X}")
    return data


def chip_info(rom):
    rom.link()
    identity = rom.register_read(0x400001F0)
    if identity != 0x40000533:
        raise ValueError(f"Unsupported chip/revision: 0x{identity:08X}; expected 0x40000533")
    interface = (rom.register_read(0x40000038) >> 5) & 3
    if interface != 1:
        raise ValueError(f"Not the RTL8720CF embedded-flash interface: {interface}")
    return {"register_400001f0": identity, "flash_interface": interface}


def efuse_mac(rom):
    from ltchiptool.soc.ambz2.util.ambz2tool import AMBZ2_CODE_ADDR, AMBZ2_DATA_ADDR
    from ltchiptool.soc.ambz2.util.ambz2code import AMBZ2_CODE_EFUSE_READ
    from ltchiptool.soc.amb.efuse import efuse_physical_to_logical
    rom.register_write_bytes(AMBZ2_CODE_ADDR, AMBZ2_CODE_EFUSE_READ)
    rom.memory_boot(AMBZ2_CODE_ADDR, force_find=True)
    physical = b"".join(rom.memory_read(AMBZ2_DATA_ADDR, 512, use_flash=False,
                                        hash_check=False))
    if len(physical) != 512:
        raise ValueError("Incomplete eFuse read")
    mac = efuse_physical_to_logical(physical)[0x11A:0x120]
    return None if mac in (b"\xff" * 6, b"\x00" * 6) else mac.hex(":").upper()


def flash_mac(rom):
    """Read Govee's ASCII Wi-Fi MAC, without dumping unrelated flash."""
    sector = b"".join(rom.memory_read(0x1F2000, SECTOR_SIZE,
                                     use_flash=True, hash_check=True))
    if len(sector) != SECTOR_SIZE:
        raise ValueError("Incomplete MAC configuration sector read")
    field = sector[0x18:0x29]
    if not re.fullmatch(rb"(?:[0-9a-fA-F]{2}:){5}[0-9a-fA-F]{2}", field):
        return None
    mac = bytes.fromhex(field.decode().replace(":", ""))
    if mac == b"\x00" * 6 or mac[0] & 1:
        return None
    return mac.hex(":").upper()


def probe_mac(rom):
    mac = efuse_mac(rom)
    if mac:
        say("Wi-Fi eFuse MAC: " + mac)
        return
    say("Wi-Fi eFuse MAC: unprogrammed; checking Govee flash configuration")
    mac = flash_mac(rom)
    say("Wi-Fi flash MAC (ASCII at 0x1F2018): " + (mac or "no valid address found"))


def save_json(path, data):
    temp = path.with_suffix(".json.tmp")
    temp.write_text(json.dumps(data, indent=2) + "\n")
    temp.chmod(0o600)
    temp.replace(path)


def save_bytes(path, data):
    with path.open("xb") as f:
        path.chmod(0o600)
        f.write(data)


def new_session(parent):
    parent.mkdir(parents=True, exist_ok=True)
    stamp = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ-")
    return Path(tempfile.mkdtemp(prefix=stamp, dir=parent))


def backup(rom, session):
    path = session / "backup.bin.partial"
    checksum = sha256()
    total = 0
    with path.open("xb") as f:
        path.chmod(0o600)
        for chunk in rom.memory_read(0, FLASH_SIZE, use_flash=True, hash_check=True,
                                     yield_size=65536):
            f.write(chunk)
            checksum.update(chunk)
            total += len(chunk)
            say(f"Backup: {total}/{FLASH_SIZE} bytes ({total * 100 // FLASH_SIZE}%)")
    if total != FLASH_SIZE:
        raise ValueError("Incomplete full-flash backup")
    path.rename(session / "backup.bin")
    result = {"length": total, "sha256": checksum.hexdigest()}
    save_json(session / "backup.json", result)
    return result


def prepare_plan(rom, parts, layout, session, image, chip):
    plan = {"format": 1, "image": image, "chip": chip, "regions": [], "protected": []}
    # Application first, bootloader next, partition table last: retain the old
    # table until its replacement application and bootloader have verified.
    for name in ("ota1", "boot", "part_table", "ota2"):
        offset = layout[name][0]
        payload = parts[offset]
        start, length = sector_span(offset, len(payload))
        target = bytearray(b"\xff" * length)
        boundaries = set()
        if start != offset:
            boundaries.add(start)
        if offset + len(payload) != start + length:
            boundaries.add(start + length - SECTOR_SIZE)
        for boundary in sorted(boundaries):
            # Only read boundary sectors, not the entire application again.
            original = read_flash(rom, boundary, SECTOR_SIZE)
            save_bytes(session / f"before-{boundary:06x}.bin", original)
            target[boundary - start:boundary - start + SECTOR_SIZE] = original
        target[offset - start:offset - start + len(payload)] = payload
        filename = f"target-{start:06x}.bin"
        save_bytes(session / filename, target)
        plan["regions"].append({"name": name, "offset": start, "length": length,
                                "file": filename, "sha256": digest(target)})
    spans = [(r["offset"], r["length"]) for r in plan["regions"]]
    for offset, length in protected_ranges(spans):
        say(f"Recording untouched-region hash: 0x{offset:06X}+0x{length:X}")
        plan["protected"].append({"offset": offset, "length": length,
                                   "sha256": rom.flash_read_hash(offset, length).hex()})
    # Nothing is flashed until all target files and the complete plan are saved.
    save_json(session / "plan.json", plan)
    return plan


def load_plan(session, image, parts, layout, chip):
    plan = json.loads((session / "plan.json").read_text())
    if plan["format"] != 1 or plan["image"] != image or plan["chip"] != chip:
        raise ValueError("Resume plan does not match this image/chip")
    if len(plan["regions"]) != 4:
        raise ValueError("Invalid resume plan")
    for region, name in zip(plan["regions"], ("ota1", "boot", "part_table", "ota2")):
        offset = layout[name][0]
        start, length = sector_span(offset, len(parts[offset]))
        filename = f"target-{start:06x}.bin"
        if (region["name"], region["offset"], region["length"], region["file"]) != (name, start, length, filename):
            raise ValueError("Resume region does not match UF2")
        target = (session / filename).read_bytes()
        if (len(target) != length or digest(target) != region["sha256"] or
                target[offset - start:offset - start + len(parts[offset])] != parts[offset]):
            raise ValueError("Resume target is corrupt or differs from UF2")
    expected = protected_ranges([(r["offset"], r["length"]) for r in plan["regions"]])
    if [(r["offset"], r["length"]) for r in plan["protected"]] != expected:
        raise ValueError("Invalid protected-region list in resume plan")
    return plan


def verify_protected(rom, plan):
    for region in plan["protected"]:
        actual = rom.flash_read_hash(region["offset"], region["length"]).hex()
        if actual != region["sha256"]:
            raise ValueError(f"Untouched region differs at 0x{region['offset']:06X}; "
                             "wrong unit or unexpected flash change. Stopping.")


def evict_cache(rom):
    # Bench workaround, not a proven fix for every ROM: avoid WDTRST and read
    # another 64 KiB before verifying flash that may still be cached.
    rom.flash_mode = None
    rom.flash_hash_offset = None
    read_flash(rom, 0x140000, 65536)


def install(rom, plan, session, report):
    verify_protected(rom, plan)
    report["verified_regions"] = []
    for region in plan["regions"]:
        offset, length = region["offset"], region["length"]
        say(f"Checking {region['name']}: 0x{offset:06X}, {length} bytes")
        actual = rom.flash_read_hash(offset, length).hex()
        if actual == region["sha256"]:
            say("  Already matches; skipping")
        else:
            target = (session / region["file"]).read_bytes()
            last = [0.0]

            def progress(total, success, errors):
                if time.monotonic() - last[0] >= 10:
                    last[0] = time.monotonic()
                    say(f"  XMODEM: {success} acknowledged packets, {errors} errors")

            say("  Writing")
            rom.memory_write(offset=offset, stream=BytesIO(target), use_flash=True,
                             hash_check=False, callback=progress)
            evict_cache(rom)
            actual = rom.flash_read_hash(offset, length).hex()
            if actual != region["sha256"]:
                raise ValueError(f"Verification failed at 0x{offset:06X}: "
                                 f"expected {region['sha256']}, got {actual}")
        report["verified_regions"].append(region["name"])
        save_json(session / "report.json", report)
        say("  VERIFIED (full sector span)")
    verify_protected(rom, plan)
    report["protected_regions_verified"] = True
    report["flash_verified"] = True
    report["status"] = "verified"
    save_json(session / "report.json", report)


def parser():
    p = argparse.ArgumentParser(description=__doc__)
    sub = p.add_subparsers(dest="command", required=True)
    inspect = sub.add_parser("inspect", help="Validate UF2 and show regions, without serial access")
    inspect.add_argument("firmware", type=Path)
    inspect.add_argument("--sha256")
    for name in ("probe", "backup", "flash"):
        cmd = sub.add_parser(name)
        cmd.add_argument("--port", required=True, help="Serial adapter path/name")
        if name == "probe":
            cmd.add_argument("--efuse-mac", action="store_true", help="Read eFuse MAC; if unprogrammed, try Govee flash MAC at 0x1F2018")
        else:
            cmd.add_argument("--output-dir", type=Path, default=Path("sessions"))
        if name == "flash":
            cmd.add_argument("firmware", type=Path)
            cmd.add_argument("--sha256", help="Optional expected UF2 SHA256")
            cmd.add_argument("--backup", action="store_true", help="Verify a full 2 MiB backup before writing")
            cmd.add_argument("--resume", type=Path, help="Reuse an interrupted session's saved plan")
            cmd.add_argument("--yes", action="store_true", help="Skip the flash confirmation prompt")
            cmd.add_argument("--no-boot", action="store_true", help="Leave the verified chip in download mode")
            cmd.add_argument("--boot-log-seconds", type=int, choices=range(0, 121), default=30, metavar="0..120")
    return p


def main(argv=None):
    args = parser().parse_args(argv)
    logging.disable(logging.CRITICAL)
    image = parts = layout = None
    if args.command in ("inspect", "flash"):
        image, parts, layout = load_image(args.firmware, args.sha256)
        say(json.dumps({"image": image, "regions": [
            {"offset": f"0x{a:06X}", "length": len(b)} for a, b in parts.items()]}, indent=2))
        if args.command == "inspect":
            return 0
        if args.resume and args.backup:
            raise ValueError("Use --backup before the first flash, not with --resume")
        if not args.yes and input("Flash this UF2 onto the connected RTL8720CF? [y/N] ").lower() != "y":
            say("Cancelled; serial port was not opened")
            return 0
    session = None
    report = {"status": "started", "port": args.port, "baud_rate": 115200, "image": image}
    if args.command != "probe":
        session = args.resume if args.command == "flash" and args.resume else new_session(args.output_dir)
        say(f"Session: {session.resolve()}")
        # A resume retains the previous report until the saved plan passes checks.
        if not (args.command == "flash" and args.resume):
            save_json(session / "report.json", report)
    rom = None
    try:
        rom = PacedROM(args.port, 115200, read_timeout=2, retry_count=5)
        rom.s.write_timeout = 3
        chip = chip_info(rom)
        report["chip"] = chip
        say("RTL8720CF revision 3 ROM downloader confirmed")
        if args.command == "probe":
            if args.efuse_mac:
                probe_mac(rom)
            return 0
        if args.command == "backup" or args.backup:
            report["backup"] = backup(rom, session)
        if args.command == "backup":
            report["status"] = "backup_verified"
        else:
            plan = (load_plan(session, image, parts, layout, chip) if args.resume else
                    prepare_plan(rom, parts, layout, session, image, chip))
            install(rom, plan, session, report)
            say("All target sectors and untouched-region hashes VERIFIED")
            if not args.no_boot:
                rom.disconnect()
                report["boot_requested"] = True
                path = session / f"boot-{time.time_ns()}.log"
                with path.open("xb") as f:
                    path.chmod(0o600)
                    end = time.monotonic() + args.boot_log_seconds
                    while time.monotonic() < end:
                        f.write(rom.s.read(4096))
                report["boot_log"] = path.name
                say(f"Boot requested; capture saved to {path}. Physical operation is not verified.")
        save_json(session / "report.json", report)
        return 0
    except BaseException as error:
        if session:
            report.update(status="interrupted" if isinstance(error, KeyboardInterrupt) else "failed",
                          error=str(error))
            save_json(session / f"failure-{time.time_ns()}.json", report)
            say(f"Stopped. Keep the session directory: {session.resolve()}")
            if (session / "plan.json").exists():
                say("Restore download mode if necessary; rerun flash with --resume pointing here.")
        raise
    finally:
        if rom:
            rom.close()


if __name__ == "__main__":
    try:
        sys.exit(main())
    except KeyboardInterrupt:
        say("Interrupted")
        sys.exit(130)
    except Exception as error:
        print(f"ERROR: {error}", file=sys.stderr)
        sys.exit(1)
