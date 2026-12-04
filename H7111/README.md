# H7111 mini fan

(AI thinks it is a tower fan, LOL. It's not.)

ESPHome hub/platform component; the unit now uses `mb-fan.yaml` (MB Fan).
Authoritative source: [h7111_fan/README.md](/Volumes/config/esphome/Components/govee/h7111_fan/README.md).
Hardware and policy remain inline in the device YAML; no hardware package yet.
Auto is implemented through the optional `auto_mode_output` YAML callback.
The callback returns idle (`0`), speed (`1`–`8`) or hold (`-1`). The component
owns UART output and preset synchronization; temperature policy stays in YAML.
MB Fan imports `sensor.mb_thermo_hygro_temperature`, converts its Fahrenheit
reading to Celsius, and exposes Control Temperature. Its Auto ramp runs from
speed 1 at 22°C to speed 8 at 28°C, with 0.5°C hysteresis and idle below 21.5°C
once running (restart at 22°C). Invalid readings hold the last output.
The Realtek Wi-Fi chip communicates with the retained fan controller over UART.
Bench logic is powered without mains/motor power: command acceptance is verified,
but physical motor behavior is not.

## Hardware and firmware

- RTL8720CF / AmebaZ2, ROM v3.0, chip VID 5 / revision 3.
- Confirmed Wi-Fi HW 1.02.00, SW 1.00.31, build February 3, 2026.
- Peripheral MCU reports SW 1.00.03, HW 1.00.01 in the boot log.
- Stock appliance UART: PA14 TX, PA13 RX, 9600 baud, 8N1; traced in
  `HAL_DeviceUart_Init` at `9b031af0`.
- Log console was accessed at 115200. ROM download mode is confirmed and the read-only, ROM-hash-verified full
  2 MiB backup is complete. The exact strap wiring has not been independently recorded.

The shell initially reported a July 2024 build, then a February 2026 build.
The device appears to have updated stock firmware during the capture session.
Early command captures therefore should not be attributed to SW 1.00.31 without
qualification. The downloaded image and latest boot/Auto capture are 1.00.31.

## Current findings

See [UART.md](UART.md) for command/status tables and evidence addresses.

| Function | Owner / evidence |
|---|---|
| Power, Normal speeds 1–8, Sleep, Nature, Turbo | MCU commands/replies captured; mode names follow owner observations |
| Oscillation | MCU command 03, bit 0x40; full-status feedback captured |
| Display Sleep | MCU command 07, bit 0x02; readback also contains bit 0x80 |
| Shutdown timer | MCU command 04, minutes; 300→299 and cancellation captured |
| Wi-Fi icon | F3 off/solid captured; stock couples it to display state |
| Custom | Wi-Fi-side three-stage sequencer; speed/oscillation sent to MCU |
| Thermometer Auto | BLE temperature acquisition and Wi-Fi-side speed policy; binding/settings captured |
| Scheduled actions | Wi-Fi-side local clock/weekday scheduler, persisted in flash |
| MCU versions | F7 query/parse traced; boot reports both versions |

The firmware's `HumiService` and `Spray Mode` names are reused vendor internals;
they do not establish humidifier hardware or humidity-based control on this fan.

## Remaining confirmation

1. Auto exact boundary behavior and physical thermometer-loss recovery remain untested.
   Static tracing establishes a nominal five-minute stale timeout, followed by
   holding the last output while BLE scanning is restarted; fresh readings
   permit Auto evaluation to resume.
   Base speed 3, increment to 4, upper speed 7, below-threshold power-off and
   restart are captured, including an initial stale speed reply before the
   controller reports the requested speed.
2. Display bit 0x80 is confirmed by the owner on 2026-11-13: set means
   display off. The native Display binary sensor reports its inverse.
3. Custom stage transitions/final stage are traced statically but not observed;
   Sleep/Nature's physical speed patterns are inside the retained MCU.
4. Panel-originated updates, Wi-Fi blink/binding effects and timer expiry are not
   physically tested. Factory commands are deliberately untested.
5. ESPHome is flashed and communicating with the retained MCU. The full
   Realtek backup is verified; it does not include the peripheral MCU program.

## Evidence and tools

Vendor query needed the full boot-log device UUID, not the bare Wi-Fi MAC.
Requests, responses, boot log, original serial captures and generated analysis
are retained under `private/`. OTA image: 806980 bytes; vendor size, middle-16
MD5 and trailing little-endian SUM32 verified. SHA256:
`3694ab1b96fcc7c42fb5b6069cf0e948abca68a369168a095b530dfbe9a33bf0`.

[inspect_firmware.py](inspect_firmware.py) maps the verified OTA segments and
prints annotated Thumb disassembly. [ghidra/](ghidra/) contains the mapping and
export scripts; private exports retain 493 application-region functions.
Ghidra output is cross-checked against instructions/captures: inferred function
prototypes and false entry seeds are not authoritative.

## ESPHome implementation

Fan: eight native speeds, oscillation, Nature/Sleep/Turbo/Custom presets; native
restore modes with first-status gating. Display Sleep uses native switch restore
modes and configuration category. Shutdown Timer is a single minute number with
MCU countdown readback. MCU versions, connectivity, actual Display feedback
and controller notifications are available through their respective platforms.
The live Display entity is a native YAML template combining the internal raw
display indication with fan power. It refreshes on either input, avoiding a
stale cross-entity lambda filter; the Wi-Fi indicator uses this derived state.
Wi-Fi/binding, raw mode output, query and factory-test operations are actions;
unknown generic command-table slots are not invented features.

Custom stage speeds/oscillation and two durations plus an indefinite final stage
are native YAML configuration controls. Clock-based schedules are not included;
use native time `on_time` automations if wanted. There is no direct BLE
thermometer receiver. Auto uses the YAML
callback and the HA temperature import rather than Govee thermometer binding.

[Reference YAML](esphome/govee-h7111.yaml) has secret references in place of keys.
The live configuration on the server is authoritative. MCP builds successfully;
host ASan/UBSan tests cover transport, queue bounds, stale ACK retries, restore,
feedback ownership and the actual YAML Custom/Auto lambdas. Serial flashing and MCU feedback are verified. Physical motor behavior and
display timing remains untested.

## Full backup and initial build

Use the [RTL8720CF tool guide](../tools/rtl8720cf/README.md) for new 2 MiB Wi-Fi flash backups
and serial installs of a complete `generic-rtl8720cf-2mb-896k` ESPHome UF2.
The appliance MCU stays in place.

Full backup: `private/h7111-full-backup-20261112-183424.bin`, 2097152 bytes.
ROM incremental SHA256 verification passed; local SHA256 independently rechecked:
`18f8927576df7cd80536175a4d7ea93ee2fd5854a04be9dd7347af45a413e9ac`.
The `.verification.json` and `.sha256` sidecars record verification. No flash writes.

Final initial ESPHome MCP compile job `885ac6bbd0c1` succeeded on 2026-11-12:
684853/917504 bytes flash (74.6%), 13625/262144 bytes static RAM (5.2%).
Static RAM usage is not runtime heap usage. UF2 is available in the MCP build.
That initial image was not flashed; Auto was excluded at the owner's request.

## BLB Fan serial installation

Installed owner-provided `private/esphome-blb-fan-firmware.uf2` on 2026-11-12.
UF2 SHA256: `939fb118cf1d8c3a0160da29f0d11872f0a5ab4a9bef0205c043b90afe65441d`.
Application length 701828 bytes. All four flash regions verified, including the
full table sector with this unit's original remainder preserved. Reserved and
configuration-region hashes unchanged; timestamped private verification JSON
and boot log retained. ESPHome 2026.10.2 booted, Wi-Fi joined, F2 status replies
received, MCU SW 1.00.03 / HW 1.00.01 queried successfully. No motor-on test sent.
