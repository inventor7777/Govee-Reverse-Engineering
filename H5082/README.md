# Govee H5082 — Dual Smart Plug

ESPHome uses shared relay and indicator packages for button lock, auto-off,
power-on restore and lifetime counters. This
model has no power metering. Each outlet has independent controls. Blue indicates outlet on, dim red indicates standby, and bright red flashes on a locked button press.

## GPIO assignments

| Function | Outlet 1 | Outlet 2 | Active level |
|---|---|---|---|
| Relay | PA19 | PA18 | High |
| Button | PA4 | PA11 | Low |
| Blue LED | PA7 | PA3 | Low |
| Red LED | PA17 | PA2 | Low |

## Backup and installation

Use the [RTL8720CF tool guide](../tools/rtl8720cf/README.md) for Wi-Fi flash
backup and serial installation at **115200 baud**. See the [download wiring](UART.md#what-uses-uart-on-this-model).

The stock 2 MiB backup and OTA 1.00.28 are in `private/`. ESPHome was installed over serial. Check the download straps against your board revision.

- [Hardware package](/Volumes/config/esphome/ESPHomePackages/Hardware/govee-h5082.yaml)
- [UART reference](UART.md)
