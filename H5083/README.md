# Govee H5083 — Single Smart Plug

ESPHome uses shared relay and indicator packages for button lock, auto-off,
power-on restore and lifetime counters. This
model has no power metering. The stock pin table identifies two indicators. The red and blue assignments below follow the H5080 convention.

## GPIO assignments

| Function | Pin | Active level |
|---|---|---|
| Relay | PA2 | High |
| Button | PA11 | Low |
| LED A (likely red) | PA19 | Low |
| LED B (likely blue) | PA3 | Low |

## Backup and installation

Use the [RTL8720CF tool guide](../tools/rtl8720cf/README.md) for Wi-Fi flash
backup and serial installation at **115200 baud**. See the [download wiring](UART.md#what-uses-uart-on-this-model).

The stock 2 MiB backup is in `private/`. The reusable flasher installation and boot log are under `private/flash-sessions/20261114T012355Z-0mt1kbol/`. An earlier installation is recorded under timestamp `20261113-162324`.

- [Hardware package](/Volumes/config/esphome/ESPHomePackages/Hardware/govee-h5083.yaml)
- [UART reference](UART.md)
