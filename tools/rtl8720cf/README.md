# RTL8720CF serial UF2 flasher

A command-line installer built on **ltchiptool**, with the command pacing,
sector preservation and verification workaround used on this workbench.
It is independent of Govee model names. No image filenames, image hashes or
application sizes are hardcoded.

## Supported devices and files

- RTL8720CF, revision 3: chip identity register `0x40000533`, flash interface 1,
  2 MiB embedded flash. Other revisions/chips are rejected.
- LibreTiny format-2, complete serial-install UF2 files for
  `generic-rtl8720cf-2mb-896k` or `generic-rtl8720cf-2mb-992k`.
- Partition table at `0x000000`; bootloader at `0x004000`; first application
  at `0x00C000` (or `0x010000` for the 896 KiB layout); second application
  immediately follows the first slot. Embedded UF2 partition metadata takes
  precedence over the board defaults, within these checked layouts.
- Four regions are required: application, bootloader, partition table and
  a 4 KiB erased second-slot header. OTA-only UF2s, raw BINs, other boards,
  unsupported layouts and conflicting block overlaps are rejected.

This installs the UF2's bootloader and partition table too. It is **not** an OTA
uploader or an arbitrary-address flash writer. The new CLI completed its first hardware installation on an H5083 on
2026-11-13 using the 896 KiB layout at `0x00C000`: all four full-sector spans
and untouched-region hashes passed, and ESPHome booted with the original MAC
and obtained a Wi-Fi address. An H5127 installation with the application at
`0x010000` also passed those checks on 2026-11-13 after a pre-write connection
loss was resolved by reconnecting. Interrupted-session resume was also hardware-tested on an H5127 on 2026-11-13:
a connection loss during final verification was recovered by re-entering download
mode; all four regions matched and were skipped, untouched ranges verified, and
ESPHome booted. The 992 KiB layout still awaits hardware testing.

## Quick start

Python 3.10 or newer; tested offline on Python 3.14 with ltchiptool 4.15.0.
Run these examples from the root of this repository, the directory containing
`tools/` and the model folders. The CLI also works from any directory when you
pass the path to the script and the appropriate input and output paths.

```sh
python3 -m venv tools/rtl8720cf/.venv
source tools/rtl8720cf/.venv/bin/activate
python -m pip install -r tools/rtl8720cf/requirements.txt

# Replace these example paths with your model, port and ESPHome serial-install UF2.
tool=tools/rtl8720cf/rtl8720cf.py
port=/dev/cu.usbserial-0001
out=H5083/private/serial-sessions
uf2=H5083/private/firmware.uf2
```

After moving the workbench, create a fresh virtual environment at the new
location. Activation scripts and installed entry points embed the original
environment path.

Use the model README for board pin labels, then follow [Wiring and boot
mode](#wiring-and-boot-mode). Run the steps in order, checking each result
before moving on:

1. [Probe the chip](#probe-the-chip) to confirm the ROM downloader.
2. For a dump, run [Make a full backup](#make-a-full-backup) and check for
   `backup_verified` in the session report.
3. For an install, [inspect the UF2](#inspect-a-uf2-without-connecting), then
   [flash it](#flash) with `--backup`. If you already have a verified backup
   of this same unit, omit `--backup` to avoid reading it a second time.
4. After flashing, [check the session report and boot log](#session-files-and-verification).
   For a failed write, go to [Interrupted transfers](#interrupted-transfers).

## Wiring and boot mode

Use a **3.3 V logic** serial adapter and an adequate power supply:

| RTL8720CF | Adapter |
|---|---|
| PA15 / UART2 RX | TX |
| PA16 / UART2 TX | RX |
| GND | GND |

Pull PA0 high when powering/resetting the chip, and ensure PA13 is not held low.
Some boards require an external pull-up on PA13. Board labels are not always
accurate. The tool expects the ROM downloader to be ready; it does not toggle
DTR/RTS, force boot straps, invoke a vendor shell, or reset a running application
to try to gain entry. Close other programs using the adapter.

All serial operations stay at **115200 baud**. There is no automatic baud-rate
change or watchdog reset during verification.

## Inspect a UF2 without connecting

```sh
python "$tool" inspect "$uf2"
```

Prints board, firmware/version metadata, file SHA256 and decoded region
addresses/sizes. Validation happens before any serial port is opened, including
when using `flash`. Optional `--sha256 HEX` requires a specific file hash.

## Probe the chip

```sh
python "$tool" probe --port "$port"
```

Checks the ROM link, chip revision and embedded-flash interface. Add `--efuse-mac`
to the command to read the stored Wi-Fi MAC. This option
runs ltchiptool's small RAM-only eFuse reader and reports the stored Wi-Fi MAC.
If eFuse is unprogrammed, it reads only the 4 KiB Govee configuration sector
at `0x1F2000` and checks the 17-byte ASCII Wi-Fi MAC at `0x1F2018`.
The output identifies the source; malformed, zero or multicast addresses are
reported as missing rather than used. This shared offset is confirmed in saved
stock dumps for H5080, H5082, H5083, H5127, H5160, H7111, H7122, H7123,
H7126, H7131, H7134 and H7162, but is not guaranteed for other models.
A programmed eFuse MAC takes precedence; no flash override search is performed
in that case. MAC-only requests do not require a full flash backup.
Neither probe mode programs flash or eFuse; RAM/register operations are used.

## Make a full backup

```sh
python "$tool" backup --port "$port" --output-dir "$out"
```

Reads all 2 MiB and checks the data against ROM-calculated SHA256 hashes.
An incomplete read remains `backup.bin.partial`; only a complete verified
read becomes `backup.bin`. The final size/hash is saved in `backup.json`;
`report.json` records `status: backup_verified`. The chip remains in download
mode. After an interrupted dump, reconnect in download mode and rerun `backup`
from the beginning. It starts a new session.

## Flash

```sh
python "$tool" flash "$uf2" --port "$port" --output-dir "$out" --backup
```

The file plan is printed, followed by a confirmation prompt. `--yes` bypasses
that prompt for automation. `--backup` is optional; without it, the tool still
saves partially overwritten sectors, target data, and hashes of all untouched
flash ranges. Those records **are not a full stock-firmware backup**.

The flash sequence is:

1. Confirm chip identity and flash interface.
2. Optionally make a full backup.
3. Save a complete plan and intended full-sector contents before programming.
   Preserve original bytes outside the UF2 payload in every partial sector.
4. Record SHA256 hashes of every flash range outside the target sectors.
5. Write and verify the application, bootloader, partition table, then the
   second-slot header. Skip regions whose full-sector hash already matches.
6. Recheck all untouched-region hashes. A mismatch stops the process.
7. Request boot using the ROM `disc` command and save serial output for 30 seconds.

Options:

| Option | Meaning |
|---|---|
| `--port PORT` | Required serial adapter path/name |
| `--output-dir DIR` | Parent for a new session directory; defaults to `sessions` |
| `--sha256 HEX` | Require this UF2 SHA256 before opening serial |
| `--backup` | Make a verified full backup before the first write |
| `--resume SESSION` | Reuse a saved plan after an interrupted attempt |
| `--yes` | Skip the flash confirmation |
| `--no-boot` | Finish after verification; leave the ROM downloader active |
| `--boot-log-seconds N` | Capture for 0–120 seconds after boot; default 30 |

## Interrupted transfers

Keep the original session directory and reconnect the **same unit** in download
mode. Use the same UF2 and point `--resume` at the session directory printed by
the first attempt:

```sh
python "$tool" flash "$uf2" --port "$port" \
  --resume "$out/20261113T220000Z-example"
```

The tool checks the image hash, chip revision, saved target files and all
untouched-region hashes before proceeding. It reuses the original preserved
sector bytes and skips matching regions. A wrong unit or unexpected change
outside the target sectors causes a stop. These checks are not a unique hardware
serial number: identical flash contents on two units cannot distinguish them.

Do not substitute a fresh session after an interrupted erase/write: the original
bytes in a partially overwritten sector may already be damaged. `--backup`
cannot be combined with `--resume` because that would back up an already modified
image. If preparing the plan failed before `plan.json` was saved, no flash write
was started and a fresh session is appropriate.

## Session files and verification

Each new session gets its own directory. It contains:

- `plan.json`: image identity, intended region files/hashes, untouched-range hashes.
- `target-*.bin`: complete intended sector spans, including preserved bytes.
- `before-*.bin`: original partial-sector contents.
- `report.json`: progress, verified regions, and final verification/boot results.
- `failure-*.json`: any interrupted/failed attempt without replacing the prior report.
- Optional full backup and boot log.

Session directories are created with private permissions; files are mode 0600.
They can contain credentials, device identity and stock firmware. Use
`--output-dir` to keep them under the model's gitignored `private/` directory.
The CLI default is `sessions/` relative to the working directory. The tool's
local ignore rule covers that default when launched from the tool directory.

`flash_verified: true` means all target-sector and untouched-region checks
passed. A boot request or captured log does **not** prove Wi-Fi connectivity,
relay behavior or successful operation. Inspect the saved log and test the
device. No automatic watchdog-reset fallback is attempted if `disc` does not
start the application.

## Why wrap ltchiptool?

The tool uses ltchiptool's UF2 parser, ROM operations, XMODEM transport and
SHA256 verification. It adds slower text-command delivery, delayed-reply retries,
full-sector preservation, a resumable plan and session reports.

After each write it resets the host's flash-interface state and reads a separate
64 KiB region before verification. This is the cache-eviction workaround used
in earlier bench sessions where immediate hashes appeared stale. It is **not**
a proven silicon fix, and these workarounds have not been shown necessary on
every board or every ltchiptool release. The stock tool may work normally.

No automatic retransmission of a failed programming operation is attempted.
Stop, inspect the error, restore the connection and explicitly resume.

## Offline tests

```sh
python -m unittest discover -s tools/rtl8720cf/tests -v
```

Tests use generated UF2s and a simulated flash device, never serial hardware.
They cover UF2/layout rejection, intentional header replacement, partial-sector
preservation, verification failures, full backup, interrupted writes, resume,
wrong-unit checks and skipping already matching regions.
