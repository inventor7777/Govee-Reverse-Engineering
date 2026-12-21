# Govee H5080 — Single Smart Plug

ESPHome uses shared relay and indicator packages for button lock, auto-off,
power-on restore and lifetime counters. This
model has no power metering. Blue indicates outlet on, dim red indicates standby, and bright red flashes on a locked button press.

## GPIO assignments

| Function | Pin | Active level |
|---|---|---|
| Relay | PA18 | High |
| Button | PA11 | Low |
| Red LED | PA2 | Low |
| Blue LED | PA3 | Low |

## Backup and installation

Use the [RTL8720CF tool guide](../tools/rtl8720cf/README.md) for Wi-Fi flash
backup and serial installation at **115200 baud**. See the [download wiring](UART.md#what-uses-uart-on-this-model).

Use the [H5082 board photos](../H5082/) as a reference. The Wi-Fi board and flashing procedure are shared. The stock 2 MiB backup and OTA 1.00.28 are in `private/`.

- [Hardware package](/Volumes/config/esphome/ESPHomePackages/Hardware/govee-h5080.yaml)
- [UART reference](UART.md)
