# Govee H7122 — Purifier

The ESPHome component supports 13 Custom speeds, Low/Medium/High/Sleep/Auto,
child lock, Display Sleep, PM2.5, Air Quality, filter warning and expiry, and
filter reset. The purifier controller chooses the speed in Auto. The YAML uses
Display Sleep to decide when to show the Wi-Fi indicator.

Panel Timer is a read-only selection of Off, On, 2H, 4H or 8H. The
hours indicate the selected duration. The controller has no mapped countdown
readback. The hardware package exposes a Cancel Shutdown Timer button.

## Backup and installation

Use the [RTL8720CF tool guide](../tools/rtl8720cf/README.md) for Wi-Fi flash
backup and serial installation at **115200 baud**. BLB Purifier's serial verification and boot logs
are under `private/blb-purifier-*`.

- [Hardware package](/Volumes/config/esphome/ESPHomePackages/Hardware/govee-h7122.yaml)
- [Component configuration](/Volumes/config/esphome/Components/govee/h7122_purifier/README.md)
- [UART reference](UART.md)
