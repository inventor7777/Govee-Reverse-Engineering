# Govee H7162 diffuser

ESPHome serial installation verified on 2026-11-16. The original stock boot log confirms the Realtek RTL8710C platform
banner, chip VID 5 / revision 3, ROM v3.0, hardware 1.02.00 and running Wi-Fi
firmware 1.00.05. Peripheral controller version: `2021.12.27.DR`. Wi-Fi
application build: October 13, 2023.

## Firmware

Govee's version endpoint returned **1.00.06** for this unit's real boot-log UUID
and hardware 1.02.00 on 2026-11-14. Downloaded OTA:
`private/h7162-sw1.00.06-ota.bin`, 892,548 bytes. Published size, middle-16 MD5
and trailing little-endian SUM32 all verify. SHA256:
`91effe3d52325708f6926c3b76a7d3af182e358bdfa3e3a68a2418e816a5a450`.
Request, response and verification metadata remain in `private/`.

The vendor OTA contains an application image. The full 2,097,152-byte stock
flash backup completed with ROM hash verification in
`private/backup-sessions/20261115T032208Z-4wem3wgo/backup.bin`.
Its `report.json` records `backup_verified`; SHA256:
`bcc78158ff32684f3737db7445c160f45e33f7dbfd419cee1d0018cdbfa0496e`.

## Hardware and protocol

Use the [RTL8720CF tool guide](../tools/rtl8720cf/README.md) for the Wi-Fi flash backup and
ESPHome serial install. Use the label-to-pin mapping below when connecting
the download UART and boot straps.

Owner established these connections on 2026-11-14:

| Board label | Function / connection | Evidence |
|---|---|---|
| RST | PA0, download-mode strap | Owner-reported mapping; not a reset signal |
| RXD | PA13, Realtek UART0 RX from the peripheral MCU | Owner-reported mapping; valid 9600-baud controller frames observed |
| IO2 | Connect to USB adapter RXD; Realtek console output | Working console connection; consistent with PA16/UART2 TX, exact GPIO inferred |
| IO15 | Connect to USB adapter TXD; Realtek console input | Working console connection; consistent with PA15/UART2 RX, exact GPIO inferred |
| GND / 3V3 | Ground / 3.3 V | Board labels |

Do not infer PA2 from IO2 or use the pad marked RST as a reset input. See
[UART.md](UART.md) for the controller capture. The reusable flasher confirmed
RTL8720CF revision 3 ROM download mode on this unit before the backup.

The owner suspects AsiaMist / fogger.cn PCB provenance from board markings;
this has not been independently verified and does not establish the silicon
manufacturer or explain the pad naming.

## Static inspection of 1.00.06

[UART.md](UART.md) now records all 14 registered commands and the traced
five-byte status layout. Sidecar UART is PA14 TX / PA13 RX, 9600 8N1, with
55/AA framing and device byte 11. Power, a four-field mist/audio command,
shutdown delay, display and uncover-operation controls are present. Water-low
and lid-removed warning bits are explicitly named in stock code. Captured F7
replies identify sidecar firmware 1.00.08 and hardware 1.00.01.

This is a hybrid design: the Realtek also runs an RGBIC renderer, with 25 pixels
in its initialized configuration and an SPI-based output path, plus separate
mist/music/light countdowns. Those functions are not all delegated over UART.
LED output is PA4 (SPI0 MOSI), with GRB channel order, seven-bit SPI frames,
a requested 6 MHz clock, and zero/one symbols C0/F8 (low seven bits 40/78).
Electrical timing still needs hardware verification. Command 02's context byte
is traced: F1 is the manual/DIY bank, F2 the scene-preview bank, and FF is used
for independent mist/audio updates and timer expiry. See the detailed trace in
[UART.md](UART.md); these are not distinct physical mist speeds.
The status table contains stale size metadata (nine bytes versus the actual
five-byte report), and the F2 parser deliberately preserves its cached mode.
Do not substitute another appliance's driver or status interpretation.

Private disassembly is retained under `private/analysis/`. No live commands or
firmware changes were made during inspection. App captures establish indicator
and Uncover to Stop polarity, High mist=2, all mist-level tuple acknowledgements,
and lid warning bit 0. Water detection, physical LED operation and touch/display
wake behavior remain for the reassembled-device test. More app captures are not
required to begin the independent mist/light implementation.

## ESPHome lighting implementation

The reusable [realtek_spi_led_strip component](/Volumes/config/esphome/Components/realtek_spi_led_strip/README.md)
implements the traced LED stream through the native addressable-light interface.
Its source and tests live only in the mounted Components directory. It reserves
PA4, PA3, PA20 and PA2, matching the stock SDK pin group. Native YAML
`color_correct: [1.0, 0.6, 1.0]` applies the stock green-channel reduction.

## ESPHome peripheral implementation

The separate [govee_h7162 component](/Volumes/config/esphome/Components/govee/h7162_diffuser/README.md)
uses the same hub/platform structure as the other appliances. Internal notes and
host tests live alongside its authoritative mounted source, under
`docs/DEVELOPMENT.md` and `tests/`.

MCP configuration **Govee H7162** / `govee-h7162.yaml` now combines the 25-pixel
addressable light with:

- Peripheral power, Indicator Sleep and Uncover to Stop switches. Native switch restore
  modes are supported; default DISABLED follows the MCU. Restoration waits for
  full status and sends settings before power, once.
- Off/Low/High mist select, using independent command-02 updates and actual ACK
  feedback. Mist state is not fabricated from the F2 context byte. Native-style
  `restore_value: true` / `initial_option: "Off"` restore the last acknowledged
  level; the hub reapplies it once after Power On. Device YAML sets Power to
  `RESTORE_DEFAULT_OFF`.
- Lid, Water Low and MCU Connected binary sensors, MCU versions, mode-button
  and controller events. Indicator Temporarily Awake exposes status bit 6, matching
  the owner’s temporary-wake observation. Indicator Sleep uses command-05 feedback and F2 bit 7
  (including boot state), with inverted command polarity: On sends indicator off; Off sends indicator on.
- No shutdown-timer entity: command 03 is present in stock metadata but has no
  confirmed sidecar write support. The unsupported number was removed after a
  correctly framed value-60 write received no reply. Software timers can live in
  YAML; none is implemented here.
- Write-only Wi-Fi icon, complete output, query and explicit factory/PCBA actions.
  Optional audio track/volume numbers support `restore_value` and `initial_value`;
  all three configured settings are replayed as one tuple on Power On. Audio
  remains disabled on this unit; physical audio behavior is untested.
- Existing native UART debug/reset package and shared network/API icon automation.
  No unverified display bit is used to suppress the icon.
- Native Rainbow/Breathe effects, with the mode-button event cycling them in YAML.
  Stock named scenes and Wi-Fi-only mist timers remain outside the UART driver.
  The native API `set_output` wrapper accepts wire context 255/241/242, mist 0–2,
  track 1–22 and volume 0–100 (nonzero volume requires audio:true).

Host parser/driver tests pass under ASan/UBSan, including damaged/delayed frames,
queue bounds, rapid output edits, feedback-only state, restoration, timeout and
input validation. Shared polling validation includes this driver. MCP validation
and compilation pass on ESPHome 2026.10.2 / LibreTiny 1.13.0. The initial implementation build
uses 583,577/917,504 flash bytes (63.6%) and 13,465 static RAM bytes (5.1%).

**ESPHome is installed.** The user-supplied `private/esphome-govee-h7162-firmware.uf2`
(SHA256 `cd136365dfeabaf25922c70f4851ee0653c24b104b0f17dd458e04f71880c96c`)
was serial-flashed with the reusable RTL8720CF tool. Session
`private/flash-sessions/20261117T000614Z-fujljxlf/report.json` records all four
regions and untouched-region hashes verified. The UTC session date is Nov 17;
the local installation date is Nov 16. Boot capture confirms Wi-Fi connectivity,
repeated five-byte F2 status, and peripheral firmware 1.00.08 / hardware 1.00.01.
Physical lighting/mist operation is not yet verified.

The source implements the traced UART interface,
not a clone of the stock local lighting renderer. First hardware validation still
needs LED output/timing, mist/power behavior, water handling, panel events,
Indicator sleep/wake behavior and command-03 units/countdown. Optional audio is
untested and absent on the owner's unit. Runtime LED buffers consume heap in
addition to static RAM reported by the compiler.
