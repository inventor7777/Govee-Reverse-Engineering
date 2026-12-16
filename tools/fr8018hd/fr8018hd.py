"""Read-only FR8018HD UART probe and verified 1 MiB firmware dumper."""
import argparse
import hashlib
from pathlib import Path
import struct
import time


def read_request(offset, size):
    if not 0 <= offset < 0x100000 or not 1 <= size <= 256 or offset + size > 0x100000:
        raise ValueError("Read must stay within the FR8018HD's 1 MiB flash")
    return struct.pack("<BIH", 8, offset, size)


def wait_for(port, marker, seconds):
    end = time.monotonic() + seconds
    window = bytearray()
    while time.monotonic() < end:
        window.extend(port.read(1))
        if window.endswith(marker):
            return
        window[:] = window[-len(marker):]
    raise TimeoutError(f"No {marker.hex(' ')} response")


def exact(port, size):
    data = port.read(size)
    if len(data) != size:
        raise TimeoutError(f"Received {len(data)}/{size} bytes")
    return data


def _read_flash_once(port, offset, size):
    request = read_request(offset, size)
    port.write(request)
    wait_for(port, b"\x09" + request[1:], 2)
    return exact(port, size)


READ_RETRIES = 3


def read_flash(port, offset, size):
    for attempt in range(READ_RETRIES + 1):
        try:
            return _read_flash_once(port, offset, size)
        except TimeoutError:
            if attempt == READ_RETRIES:
                raise
            print(f"Retrying read at 0x{offset:06X} ({attempt + 1}/{READ_RETRIES})", flush=True)
            time.sleep(.2)
            port.reset_input_buffer()


def enable_reads(port):
    # This is the official export command, separate from flash write/erase opcodes.
    port.write(struct.pack("<BIH", 6, 0, 5) + b"MAGIC")
    wait_for(port, b"\x07", 2)
    exact(port, 6)


def dump_flash(port, destination):
    partial = destination.with_suffix(destination.suffix + ".partial")
    if destination.exists():
        raise FileExistsError(destination)
    digest = hashlib.sha256()
    with partial.open("xb") as output:
        for offset in range(0, 0x100000, 256):
            data = read_flash(port, offset, 256)
            if data != read_flash(port, offset, 256):
                raise ValueError(f"Repeated reads disagree at 0x{offset:06X}; partial backup retained")
            output.write(data)
            digest.update(data)
            if (offset + 256) % 65536 == 0:
                print(f"Verified {offset + 256}/1048576 bytes", flush=True)
    # Exclusive creation preserves an existing backup even if it appeared during the read.
    with destination.open("xb") as output, partial.open("rb") as source:
        output.write(source.read())
    partial.unlink()
    print(f"COMPLETE: {destination}\nSHA256: {digest.hexdigest()}", flush=True)


def handshake(port, seconds):
    end = time.monotonic() + seconds
    window = bytearray()
    banners = 0
    while time.monotonic() < end:
        window.extend(port.read(1))
        if window.endswith(b"freqchip"):
            banners += 1
            port.write(b"FR801HOK")
            port.flush()
            print(f"Banner {banners}: sent FR801HOK", flush=True)
        if window.endswith(b"ok") and banners:
            print("Bootloader acknowledged: ok", flush=True)
            return
        window[:] = window[-8:]
    raise TimeoutError(f"No handshake acknowledgement ({banners} boot banners)")


def main():
    global READ_RETRIES
    import serial
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--port", required=True)
    parser.add_argument("--connected", action="store_true", help="Bootloader already acknowledged")
    parser.add_argument("--dump", type=Path, help="Save 1 MiB, reading every chunk twice")
    parser.add_argument("--timeout", type=float, default=3, help="Receive timeout in seconds (default: 3)")
    parser.add_argument("--retries", type=int, default=3, help="Retries per timed-out read (default: 3)")
    args = parser.parse_args()
    if args.timeout <= 0 or args.retries < 0:
        parser.error("timeout must be positive and retries nonnegative")
    READ_RETRIES = args.retries
    with serial.Serial(args.port, 115200, timeout=args.timeout, write_timeout=1) as port:
        if not args.connected:
            print("Listening for 60 seconds. Power-cycle the lamp now.", flush=True)
            handshake(port, 60)
        port.write(struct.pack("<BIH", 0, 0, 0))
        wait_for(port, b"\x01", 2)
        print("Storage response:", exact(port, 4).hex(" "), flush=True)
        enable_reads(port)
        print("Flash offset zero:", read_flash(port, 0, 32).hex(" "), flush=True)
        if args.dump:
            dump_flash(port, args.dump)


if __name__ == "__main__":
    main()
