# Govee H7126 — Mini Purifier

The ESPHome component exposes power, Sleep/Low/High, Display Sleep, temporary
display wake, filter life and reset, Panel Interaction, and MCU diagnostics.
The controller accepts a shutdown duration. A countdown readback remains
unmapped. Custom scheduling belongs in device YAML.

## Backup and installation

Use the [RTL8720CF tool guide](../tools/rtl8720cf/README.md) for Wi-Fi flash
backup and serial installation at **115200 baud**. Use the separate log/download UART and a complete
`generic-rtl8720cf-2mb-896k` UF2.

- [Component configuration](/Volumes/config/esphome/Components/govee/h7126_purifier/README.md)
- [UART reference](UART.md)
