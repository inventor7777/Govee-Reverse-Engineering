# FR8018HD read-only UART dumper

Shared, model-independent reader for the **Freqchip FR8018HD, 1 MiB flash**.
Protocol traced from the official FR801xH SDK downloader; see the
[original protocol research](../../H60B0/UART.md#fr8018hd-download-uart).
The handshake/storage reply does not uniquely identify the silicon: confirm
the chip marking before using this fixed-size reader. Other FR801xH parts
are not covered by this tool.

## Connection and use

Use a 3.3 V logic UART adapter: adapter TX to controller RX, adapter RX to
controller TX, common GND. Leave adapter VCC disconnected with normal device
power. Consult the device README for pads. Baud is fixed at **115200, 8N1**.
Close other serial software before running.

Run from the Govee repository root, using Python with `pyserial` installed
(the existing `tools/rtl8720cf/.venv/bin/python` environment works):

```sh
tools/rtl8720cf/.venv/bin/python tools/fr8018hd/fr8018hd.py --port /dev/cu.YOUR_ADAPTER

tools/rtl8720cf/.venv/bin/python tools/fr8018hd/fr8018hd.py \
  --port /dev/cu.YOUR_ADAPTER --dump H6022/private/freqchip/backup.bin
```

Power-cycle when prompted. The reader answers each `freqchip` banner with
`FR801HOK` and waits for `ok`. Add `--connected` if already in the bootloader;
do not power-cycle during a dump. Power-cycle after completion to boot normally.

Without `--dump`, it probes storage and reads the first 32 bytes. With `--dump`,
every 256-byte chunk is read twice and must match. A complete dump is 1048576
bytes; completion prints SHA256. Independently hash the saved file afterward.
Output parent directories must exist. Existing output/partial files are never
overwritten. Failed dumps retain `.partial`; restart with a new filename.

Receive timeout defaults to 3 seconds (`--timeout`); timed-out flash reads get
up to 3 retries (`--retries`) after a brief delay and input-buffer reset.
Retries handle short replies, not mismatching data: a mismatch stops the dump.
Persistent failures require checking wiring, power, adapter and competing readers.

The only transmitted operations are handshake, storage query, read-enable,
and flash reads. No erase, program, MMIO writes, execution, reset or baud change
is implemented. A backup does not establish a tested restoration method.

## Checks

```sh
tools/rtl8720cf/.venv/bin/python -m unittest discover -s tools/fr8018hd -p 'test_*.py'
```

The original reader completed an H60B0 backup. On 2026-12-15 an H6022 backup
completed using a wrapper with the same 3-second timeout and bounded read-retry
logic now included here. All 1 MiB matched on double reads and the saved-file
hash was independently checked. This shared entry point has host-test coverage;
it has not itself been run for a second full hardware dump.
