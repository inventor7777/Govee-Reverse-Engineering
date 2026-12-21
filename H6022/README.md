# Govee H6022 — Table Lamp

ESPHome runs on the RTL8720CM Wi-Fi module. The FR8018HD remains responsible
for rendering, local music processing, BLE and the panel. The lamp has
132 LED positions and 15 logical segments.

The ESPHome component exposes a global RGB/CCT light, scene and music selects,
sleep and wake settings, four schedules, worry-free night (slap activation)
and controller diagnostics. Recipe uploads and previews are actions. Segment
control is outside the component's scope.

- [Component configuration](/Volumes/config/esphome/Components/govee/h6022_table_lamp/README.md)
- [Lamp configuration](/Volumes/config/esphome/dresser-lamp.yaml)
- [UART reference](UART.md)

## Hardware and bench access

The Realtek has a 4 MiB Zbit `25VQ32BTIG` SPI flash. The Freqchip has 1 MiB.
The Freqchip download pads used for the backup are:

| Pad | USB UART adapter |
|---|---|
| TX1PA3 | RX |
| RX1-PA2 | TX |
| GND | GND |

Use **115200 baud** and 3.3 V logic. Leave adapter VCC disconnected when the
lamp has its own power. The separate `3v3 / ISPDAT / ISPCK / GND` header has
no established signal mapping.

## Backup and installation

Use the [FR8018HD reader](../tools/fr8018hd/README.md) for the lighting controller
and the [RTL8720CM reader](../tools/rtl8720cm/README.md) for Wi-Fi flash.

- Freqchip backup: `private/freqchip/h6022-fr8018hd-full-backup-20261215-retry2.bin`.
- Realtek backup and verification: `private/realtek/rtl8720cm-w127dnhe/`.
  A stock boot can change saved settings such as the clock, so a resumed read
  must recheck the prefix.
- ESPHome install and boot evidence: `private/serial-install/` and
  `private/esphome/live-install-verification.json`. The installed lamp reported
  controller firmware 1.00.14.
