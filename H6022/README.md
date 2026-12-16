# Govee H6022 — Table Lamp

## ESPHome component and research

The [H6022 component](/Volumes/config/esphome/Components/govee/h6022_table_lamp/README.md)
now provides a global RGB/CCT light, native scene/music selects, sleep/wake,
four schedules, worry-free night/slap settings and controller diagnostics.
Recipe uploads, previews and write-only operations use actions. Segment control
is deliberately excluded from this implementation at the owner's request.
The [lamp configuration](/Volumes/config/esphome/dresser-lamp.yaml) uses the
shared basics package. The supplied Dresser Lamp UF2 was serial-installed on
2026-12-15 at 115200 baud. Application, bootloader, partition table and OTA2
header all passed full-sector ROM SHA256 verification; all untouched ranges
matched their pre-write hashes. The original 4 MiB backup remains intact, and
the two runtime-settings blocks changed since that backup were saved separately
before programming. A read-only cache-check transfer failed once; resuming the
saved plan with buffered 32 KiB read retries confirmed both already-written
application and bootloader before completing the install. No failed programming
operation was automatically retried. Native API verification found 80 entities,
Controller Connected=true, MCU firmware1.00.14, hardware3.05.01 and Scene mode.
This verifies controller feedback; optical controls and schedules still need testing.
Installation evidence is under `private/serial-install/` and
`private/esphome/live-install-verification.json`. Component host fixtures pass;
production build evidence is kept
with its [development notes](/Volumes/config/esphome/Components/govee/h6022_table_lamp/docs/DEVELOPMENT.md).

The verified FR8018HD backup has been analyzed offline with Ghidra, including
both application images and startup RAM initialization. The
[H6022 protocol specification](UART.md) maps basic global/segment controls,
status, schedules and effect/upload paths. The firmware's H6022 board
record has 15 logical segments over 132 LED positions. The cylinder renderer uses
an 11 × 12 grid, with uploaded index `p` transformed to
`(p % 12)*11 + 10 - (p // 12)`. Physical seam/top still need an optical check.
The application initializes UART0 on PA4/PA5 at 115200, distinct
from the PA2/PA3 download pads below; board continuity still needs confirmation.

[Command/effect inventories](freqchip/COMMANDS.md) and an
[offline encoder/status decoder](freqchip/README.md) provide a reproducible
implementation reference. Twelve offline tests cover framing, readback, upload
sequencing, cylinder coordinates, sensor messages and abstract-area record
boundaries. The field trace also covers abstract brightness/palette/motion
controls, area priority/scheduling and cylinder/abstract persistence paths.
Application control commands have not yet been live-tested. Current
tracing focuses on the last-observed active controller image 1.00.14.

The [Realtek analysis](realtek/README.md) now independently confirms PA14 TX /
PA13 RX at 115200 and the basic controller transport. Its cached BLE software
version **1.00.14** matches the secondary Freqchip image (primary: 1.00.10),
identifying the controller version, now also confirmed through live ESPHome UART feedback.
The Realtek slots contain Wi-Fi builds **1.06.24** and **1.03.08**. The traced
cloud pass-through does not translate segment geometry; lighting commands are
forwarded to the stock controller.

The owner confirms hard-slap activation is the same worry-free night feature.
The active controller includes a
three-axis motion driver, rolling-sample filtering and a scheduled
`worry-free night` feature. Its 3330/AA30 settings include sensitivity and
activation brightness. Accepted night activation is forwarded to Wi-Fi as
outer4A `[01,00]`; it is not a raw accelerometer stream. See the
[sensor trace](UART.md#motion--slap-activation-and-worry-free-night) for threshold,
quiet-period and ten-second post-off gating behavior.

## Hardware and controller UART

Owner identifies the lighting/BLE controller as Freqchip FR8018HD, the same
part used in the H60B0. The owner identifies the main Wi-Fi MCU as RTL8720CM.
The owner's board photo shows a Zbit `25VQ32BTIG` SPI NOR flash
(`ZB25VQ32BTIG`), rated 32 Mbit = **4 MiB**. This corroborates the Realtek
backup's 4 MiB size; it is not an 8 MiB part.
[Manufacturer datasheet](https://www.zbitsemi.com/upload/file/20201010/20201010174021_57537.pdf).

Tentative board-pad mapping reported by the owner on 2026-12-15:

| Board label | Controller function | USB UART adapter |
|---|---|---|
| TX1PA3 | Freqchip TX | RX |
| RX1-PA2 | Freqchip RX | TX |
| GND | Ground | GND |

Use 3.3 V UART logic at **115200 baud, 8N1**. When powering the lamp normally,
leave the adapter VCC disconnected. Pad mapping remains tentative; the owner
successfully obtained the Freqchip bootloader handshake and flash header.

## Firmware backup

Use the shared [read-only FR8018HD reader](../tools/fr8018hd/README.md).
On power-up, it answers `freqchip` with `FR801HOK`; the controller replies `ok`.
Use `--connected` when the bootloader is already acknowledged.

The H6022 responded with storage bytes `01 00 00 00`. Its first 32 flash bytes:

```text
d4 5d 03 e8 00 90 06 00 33 33 33 33 1d a0 02 01
39 a3 02 01 f0 bf 00 20 00 00 00 00 58 02 04 00
```

Unit backups and verification records belong under `private/freqchip/`.
The reader reads 1 MiB and compares two reads of every 256-byte chunk.
Controller programming and restoration have not been tested.

### Verified backup, 2026-12-15

Completed at 115200:
`private/freqchip/h6022-fr8018hd-full-backup-20261215-retry2.bin`, 1048576 bytes.
Every 256-byte chunk matched its second read; independent saved-file SHA256:

```text
8954a2eb9a6166544da9f8d6ad7d2533541bc530ab038eac285e1579f8a086a5
```

The first two attempts stopped on short 117/256-byte replies at different
addresses; their partial files were preserved. The successful attempt used
`private/freqchip/dump_with_retries.py`, a wrapper around the original H60B0
reader, with a 3-second receive timeout and up to three retries per timed-out
read. Those settings are incorporated in the shared reader. Root cause of
short replies remains unknown; only the dumper process had the adapter open
when checked. No flash writes or erases were performed.
Verification metadata is in `private/freqchip/backup-verification-20261215.json`.

## Other test pads

The owner also reports a `3v3`, `ISPDAT`, `ISPCK`, `GND` header.
Programming/debug use is a hypothesis, not a traced connection. The
[FR801xH datasheet](https://datasheet.lcsc.com/datasheet/pdf/a504dd90d3bf05f8f2114f6fd65fb370.pdf?productCode=C2688843)
lists PC7/SWDIO and PC6/SWTCK; continuity checks are needed to establish whether
these header pads connect there. Application GPIOs can have alternate functions.

The owner observed `freqchip` banners followed by undecoded bytes during normal
boot. Direction, application baud, and possible sharing with the Wi-Fi MCU are
not established. Do not infer the appliance UART mapping from this capture.

## RTL8720CM Wi-Fi backup

Use the [4 MiB CM backup reader](../tools/rtl8720cm/README.md), at 115200 baud.

ROM communication on the CM returned identity register `0x40000533` and
external-flash interface 0. A full 4 MiB dump was started in
`private/realtek/rtl8720cm-qjd6wzbv/`, with log
`private/rtl8720cm-backup-current.log`. Initial flash data was received.
That attempt stopped at 917504 bytes (896 KiB) after serial read errors and a
ROM SHA256 mismatch; the partial file is not a verified backup. A fresh attempt
uses individually buffered, ROM-hash-verified 32 KiB blocks with bounded retries.
Its log is `private/rtl8720cm-backup-retry.log`. Completion requires the final
`.bin`, verification JSON and `COMPLETE` log message.

That second attempt stopped responding during the next block's hash check after
786432 bytes had passed block verification. After the owner re-entered download
mode, the saved prefix matched a fresh ROM hash and a new attempt continued from
it. That attempt (`private/realtek/rtl8720cm-ze_7qz16/`, log
`private/rtl8720cm-backup-resumed.log`) stopped responding at 3932160 verified
bytes (3.75 MiB). After an intervening normal stock-firmware boot, its prefix
hash no longer matched. Recursive ROM-hash comparisons isolated two changed
bytes at `0x3AC004` and `0x3AC005`. Subsequent tracing identified these as the
low bytes of a saved 32-bit Unix timestamp in Govee's user config: the saved
clock advanced from 2026-12-15 11:56:21 AM to 1:20:59 PM CST. See the
[field analysis](realtek/README.md#the-two-changed-bytes-saved-clock-time).
The original partial is preserved. Rereading its containing
32 KiB block produced `private/realtek/rechecked-prefix.bin.partial`, whose
entire 3.75 MiB matched a fresh ROM hash.

The final resume is in `private/realtek/rtl8720cm-w127dnhe/`, with log
`private/rtl8720cm-backup-final-resume.log`. It completed successfully:

- File: `rtl8720cm-full-backup-20261215-132537.bin` (4194304 bytes).
- SHA256: `fa95749476973fe99ecae2de11dae66711006e932fd6fa222b565f1aff0d7a2b`.
- The reused prefix passed a fresh ROM SHA256 comparison; each remaining
  32 KiB block passed its own ROM SHA256 comparison. Saved-file size and SHA256
  were checked independently after completion. Verification JSON and SHA256
  sidecar accompany the backup. No flash writes or erases were performed.
