"""Read and ROM-hash-verify a 4 MiB RTL8720CM at 115200 baud."""
import argparse
import datetime
import tempfile
import hashlib
import json
import logging
import time
from pathlib import Path
from ltchiptool.soc.ambz2.util.ambz2tool import AmbZ2Tool

class PacedReader(AmbZ2Tool):
    def command(self, cmd):
        self.flush()
        for byte in ('\n' + cmd + '\n').encode():
            self.s.write(bytes([byte]))
            self.s.flush()
            time.sleep(0.01)

    def link(self):
        # ROM download mode has already been confirmed; no fallback/reset needed.
        for attempt in range(12):
            time.sleep(1)
            try:
                self.ping()
                return
            except (RuntimeError, TimeoutError):
                if attempt == 11:
                    raise

    def flash_transmit(self, stream, offset, callback=None):
        # The ROM hash command uses an aborted empty transfer to select its offset.
        assert stream is None, 'Flash payload transmission is forbidden in this reader'
        return super().flash_transmit(None, offset, callback)

def verified_block(reader, offset, size, attempts=5):
    """Buffer each block until its ROM hash check has finished successfully."""
    for attempt in range(attempts):
        try:
            reader.flash_hash_offset = None
            data = b''.join(reader.memory_read(offset, size, use_flash=True,
                                              hash_check=True, yield_size=size))
            if len(data) != size:
                raise ValueError('Short verified block')
            return data
        except (RuntimeError, TimeoutError, ValueError):
            if attempt == attempts - 1:
                raise
            print(f'Retrying block 0x{offset:06X} ({attempt + 1}/{attempts - 1})', flush=True)
            time.sleep(1)
            reader.flush()
            reader.link()


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--port', required=True)
    parser.add_argument('--output-dir', required=True, type=Path)
    parser.add_argument('--verified-prefix', type=Path, help='Recheck and reuse a prior block-verified partial backup')
    args = parser.parse_args()
    args.output_dir.mkdir(parents=True, exist_ok=True)
    root = Path(tempfile.mkdtemp(prefix='rtl8720cm-', dir=args.output_dir))
    print(f'Session: {root}', flush=True)
    stamp = datetime.datetime.now().strftime('%Y%m%d-%H%M%S')
    target = root / f'rtl8720cm-full-backup-{stamp}.bin'
    partial = target.with_suffix('.bin.partial')
    p = PacedReader(args.port, 115200, read_timeout=3.0, retry_count=5)
    logging.disable(logging.DEBUG)
    size = 4 * 1024 * 1024
    written = 0
    started = time.monotonic()
    try:
        p.link()
        identity = p.register_read(0x400001F0)
        print(f"Chip identity register: 0x{identity:08X}", flush=True)
        interface = (p.register_read(0x40000038) >> 5) & 3
        assert interface == 0, f'Expected RTL8720CM external flash interface; got {interface}'
        prefix = b''
        if args.verified_prefix:
            prefix = args.verified_prefix.read_bytes()
            if not prefix or len(prefix) % 32768 or len(prefix) >= size:
                raise ValueError('Prefix must contain whole 32 KiB blocks and be smaller than flash')
            p.flash_hash_offset = None
            if p.flash_read_hash(0, len(prefix)) != hashlib.sha256(prefix).digest():
                raise ValueError('Saved prefix does not match the connected flash')
            print(f'Reverified prefix: {len(prefix)} bytes', flush=True)
        print(f'Download mode confirmed. Reading {size} bytes to {partial}', flush=True)
        with partial.open('xb') as output:
            partial.chmod(0o600)
            output.write(prefix)
            written = len(prefix)
            for offset in range(written, size, 32768):
                data = verified_block(p, offset, min(32768, size - offset))
                output.write(data)
                written += len(data)
                output.flush()
                print(f'Verified {written}/{size} bytes ({written * 100 // size}%)', flush=True)
        assert written == size and partial.stat().st_size == size
        digest = hashlib.sha256(partial.read_bytes()).hexdigest()
        partial.rename(target)
        target.with_suffix('.bin.sha256').write_text(f'{digest}  {target.name}\n')
        target.with_suffix('.verification.json').write_text(json.dumps({
            'baud': 115200,
            'chip_identity_register': identity, 'flash_interface': interface,
            'size': size, 'sha256': digest, 'rom_block_sha256_verified': True,
            'elapsed_seconds': round(time.monotonic() - started, 1),
            'flash_writes': False,
        }, indent=2) + '\n')
        print(f'COMPLETE: {target}\nSHA256: {digest}', flush=True)
    finally:
        p.close()
