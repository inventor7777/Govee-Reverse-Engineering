# Govee H601F — Recessed Downlight 2

## Conversion assessment

The supplied 4 MiB backup contains ESP32-C3 firmware. ESPHome can target this
platform; the main-light peripheral needs a custom driver. The generic SM18635E
component is implemented and compiled; see the component section below. The initial conversion
path established by the public H601F project is serial installation, followed
by OTA updates from the replacement firmware. A supported stock-to-ESPHome OTA
installation path has **not** been established.

This differs from the Realtek Wi-Fi / Freqchip UART architecture of H6022 and
H60B0: the traced H601F application directly initializes the lighting outputs.

## Exact backup and selected application

Input: `govee_h601f_backup.bin`, 4,194,304 bytes. SHA256:

```text
36226e9a1b98e5bdf69057c6bcf195c49ce70f92b748fed015d6654fd85b45a7
```

The original file is preserved in place and ignored by Git. Extracted images,
Ghidra projects, generated disassembly/decompilation, and image-layout metadata
are under `private/analysis/`. No configuration-partition values are published.

The ESP image chip ID is 5 (ESP32-C3). This identifies the target family, not
the exact package marking: ESP8685 versus another C3 package needs a board photo
or a serial identity read. The image specifies 4 MiB flash, DIO, 80 MHz.

The partition table is at `0xC000`:

| Label | Offset | Size |
|---|---:|---:|
| nvs | `0x00D000` | `0x010000` |
| otadata | `0x01D000` | `0x002000` |
| phy_init | `0x01F000` | `0x001000` |
| ota_0 | `0x020000` | `0x1D0000` |
| ota_1 | `0x1F0000` | `0x1D0000` |
| user | `0x3C0000` | `0x00C000` |
| resverse | `0x3CC000` | `0x030000` |
| gid1 | `0x3FC000` | `0x001000` |
| matter_f | `0x3FD000` | `0x001000` |
| matter_d | `0x3FE000` | `0x001000` |
| gid2 | `0x3FF000` | `0x001000` |

`resverse` is the literal stock partition label.

The first OTA-selection record has sequence 1, state 2 (valid), and a matching
CRC; the second record is erased. That selects `ota_0` in the normal ESP-IDF
two-slot scheme. Its descriptor reports project `govee`, version **1.00.22**,
built **Jul 22 2025, 15:59:18**, IDF revision `50eb5e42`. `esptool 5.6.0
image-info` verifies both its image checksum and appended image hash.

`ota_1` contains a **1.00.29** descriptor dated **Mar 30 2026, 18:40:21**,
but its second segment header is erased (`0xFFFFFFFF`). Esptool cannot parse it
as a complete image. Treat it as an incomplete image in this backup; neither
its cause nor whether the backup faithfully captured that entire slot is known.
Do not identify 1.00.29 as the running firmware from its descriptor alone.

## Lighting trace

Addresses below refer to the selected **1.00.22** application, mapped using its
ESP image segment headers in Ghidra with `RISCV:LE:32:RV32IMC`.

| Finding | Firmware evidence |
|---|---|
| Direct output initialization | `0x420190F6`, called by light-service initialization `0x42017FB4` |
| LED power enable is GPIO5, active high | Initialization sets GPIO5 high; `0x420188EA` changes the same output according to requested power |
| Main data GPIO1; ring data GPIO10 | Initialization calls transport constructor `0x4202D3E6` with arguments `(0, 1, 10, 42, 2)` |
| 42 ring pixels and 2 main driver records | The constructor uses the fourth argument for the RGB stream size and fifth for the main stream size |
| Main current-gain settings are 21/21/21/32/32 | Initialization invokes the gain setter with `0x15,0x15,0x15,0x20,0x20` |
| SPI clock request is 3,030,000 Hz | Transport constructor stores `0x2E3BF0` in the device configuration |
| Main bit coding is `1000` / `1110` | 16-bit channel encoder `0x4202CCE2` |
| Ring bit coding is `1000` / `1100` | Byte encoder `0x4202CC4E` |
| Streams are combined into dual-SPI output | `0x4202D26C` interleaves the two encoded buffers and transmits the combined DMA buffer |
| Ring byte order is GRB | Pixel writer `0x4202D13C` encodes the second color argument before the first, then the third |
| Ring RGB sum is limited to 280 per pixel | `0x42018F6A` proportionally scales each RGB triple when its sum exceeds `0x118`, before lookup-table correction |
| Main RGB sum is limited to 255 | `0x42018DB0` proportionally scales RGB before channel lookup tables and conversion to 16-bit values |
| Both main records receive the same RGB values | `0x42018DB0` writes record 0 and record 1, each with a separate white value duplicated onto its final two channels |

The main encoder `0x4202CEBC` emits a per-record `0x96` marker, five 16-bit
channels, and an eight-bit zero control field. Gain encoder `0x4202CE08`
appends an `0xE1` register block with five six-bit gains and control bits.
The transport constructor initializes the main stream with four `0xFF` bytes
and one zero byte. With two main records its encoded length is 125 bytes;
the ring requires 504 bytes. The constructor allocates a 1,008-byte combined
DMA stream, and the interleaver pads the shorter stream with zeros.

`0x42019078` coordinates output rendering and includes a ten-cycle zero-output
counter before power-down on its inactive branch. The light task at
`0x42017AB0` renders then delays 20 scheduler ticks. Preserve power sequencing
in the transport; the tick duration and exact wake/latch behavior still need
bench measurements. The two per-channel lookup-table sets also need a deliberate
choice between stock optical matching and ESPHome gamma correction.

The public [H601F WLED conversion](https://github.com/mathewspete/wled-h601f-sm18635e)
identifies two SM18635E main-light drivers and a 42-pixel GRB ring, matching the
traced topology. It reports warm white on the first driver's paired W/Y outputs
and cool white on the second. Its first installation uses UART pads RX/TX,
with pad A0 grounded at startup. Those physical pad and channel assignments are
external hardware evidence; this unit has not been inspected on the bench.
Use **115200 baud**, per this workspace's rule.

The related [H601E ESPHome implementation](https://github.com/DarthDestroyer/govee-h601e-2-esphome)
is a useful API/transport reference, but its 26-pixel ring and default current
gains differ. It is not a drop-in H601F configuration. Check its license before
reusing implementation code.

## Implemented component

The generic source is `/Volumes/config/esphome/Components/sunmoon_sm18635e/`.
It exposes standard float outputs, without model profiles or fixed pins.
The native `rgbww` light owns restoration, transitions, effects and LightState.
An independent `esp32_rmt_led_strip` light owns the ring; both use the same native
power_supply ID. The chip driver uses a dedicated ESP-IDF SPI DMA bus for the
main light, with MOSI on GPIO1 and no clock or chip-select pin. It requests the
stock 3,030,000 Hz clock and reproduces the frame structure and pulse proportions.
Reset LOW is included in the DMA buffer and lasts at least 300 us.

SPI DMA replaces the initial RMT copy-encoder transport after the owner reported
random center-white flashes across about 16 converted lamps, with stable rings,
no restarts and no logged errors. Enabling cache-safe RMT interrupts did not
resolve the report. Sending the entire main frame through DMA removes the RMT
refill deadline; the packet contents, calibration, 20 ms refresh and ring driver
are unchanged. Whether this resolves the optical fault needs a lamp test.

The model example is `../govee-h601f.yaml`. Its RGB outputs mirror both chip
records, and its white outputs pair W/Y on each chip. Generic eight-bit sum limits
reproduce the stock main RGB normalization. The three calibration tables contain
main LUT byte values multiplied by 255, matching the traced 16-bit output.
They are configuration data; the component embeds no Govee tables.

The ring's native output preserves the traced 1000/1100 pulse proportions but
uses ESPHome's normal rendering/gamma. The proprietary ring LUTs and per-pixel
RGB-sum limiter are not reproduced in this native strip example. Neither this
example nor a native RGBWW light duplicates Govee's built-in scenes, Matter or
DreamView. Remaining optical/power validation is recorded here rather than in
the user-facing README.

## Component verification

- Full host suite passes under ASan/UBSan: raw protocol and SPI waveform decoding, timing,
  multiple chip/channel mappings, asynchronous TX immutability, startup/wake,
  blackout/idle, shutdown, clock wraparound, and resource failures.
- Ten real ESPHome schema test cases cover native light restore options,
  chain lengths, channel conflicts, current gains, pins, calibration/limits and
  SPI resource conflicts and coexistence with a native RMT ring.
- ESPHome MCP target `sm18635e-component-test.yaml` validates and compiles with
  ESPHome 2026.12.2 and ESP-IDF 6.1.1. SPI DMA calibrated C3 build job
  `46e450f5800b` succeeded. A separate generic single-chip ESP32-S3 build
  on GPIO17 also passed (`317f60225fd8`). Detailed job results are saved in
  `../private/analysis/spi-dma-build-results.json`. The C3 target uses dummy
  network credentials; neither build was installed.
- The original backup remains byte-for-byte unchanged. No live device was
  contacted and no firmware was uploaded.

## OTA and installation

### Matter OTA specifically

The selected **1.00.22** application appears to have Matter OTA Requestor support
disabled/omitted. Its ESP-Matter cluster constructors call the common cluster
factory `0x42035A94` for IDs `0x001D`, `0x001F`, `0x0028`, `0x0030`, `0x0031`,
`0x0033`, `0x0036`, `0x003C`, `0x003E`, `0x003F`, `0x0003`, `0x0004`,
`0x0005`, `0x0006`, `0x0008`, and `0x0300`. None of the identified constructors
creates **OTA Software Update Requestor (`0x002A`)**. The application's strings
also lack the usual OTA Requestor/Provider, QueryImage and BDX identifiers.
The OTA-related logs that are present describe a separate MQTT OTA agent and
vendor firmware-check/notification paths. This is stronger evidence than merely
observing that the product supports Matter, but remains a static assessment.

The standard Requestor cluster and commands are defined in the
[Matter lighting data model](https://github.com/project-chip/connectedhomeip/blob/master/examples/lighting-app/lighting-common/lighting-app.matter).
A read of endpoint 0's Descriptor `ServerList` on the actual commissioned lamp
would settle whether its running firmware exposes `0x002A`; it would also avoid
assuming that another lamp or newer revision matches this backup. No live
Matter read was performed. The incomplete 1.00.29 slot does not permit an
equivalent code-level assessment.

### Initial replacement and later ESPHome updates

Two OTA application partitions establish storage for the stock updater; they
do not establish an interface accepting an arbitrary ESPHome image. ESPHome's
[native OTA service](https://esphome.io/components/ota/esphome/) must be included
in the replacement firmware for later ESPHome updates. No supported stock
upload endpoint or vendor-authorized custom-image workflow was found in the
sources reviewed. This assessment did not search for exploitation or ways to
bypass firmware authentication.

Plan for an initial serial installation on the actual lamp, preserving its own
complete backup. Do not use this friend's backup as a factory restore for other
units. Stock and ESPHome partition layouts may differ; do not treat an ordinary
ESPHome OTA binary as a full-flash serial installation image.

Host tests and the MCP build have passed. Hardware
acceptance still needs independent main/ring controls, both white endpoints, dimming,
shared-rail off/on, and reboot behavior. No device was contacted or flashed by
this investigation.
