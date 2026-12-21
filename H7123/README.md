# Govee H7123 — Purifier

The ESPHome component supports 15 Custom speeds, Low/Medium/High/Sleep/Auto,
Pet Lock, Display Sleep, PM2.5, Air Quality, filter life and wear coefficients.
Shutdown Timer sets a duration and reads back the countdown in minutes.
Filter Use Counter is an optional diagnostic in weighted wear units.

The YAML selects the output for Auto based on air quality. Stock High
Efficiency mode is outside this implementation's scope. The YAML derives
Display visibility from power, Display Sleep and temporary wake.

## Backup and installation

Use the [RTL8720CF tool guide](../tools/rtl8720cf/README.md) for Wi-Fi flash
backup and serial installation at **115200 baud**. The log/download pads are LTX (PA16) and LRX (PA15).
TP1 did not enter download mode on the documented board. The KR unit's
serial installation and boot evidence are under `private/`.

- [Hardware package](/Volumes/config/esphome/ESPHomePackages/Hardware/govee-h7123.yaml)
- [Component configuration](/Volumes/config/esphome/Components/govee/h7123_purifier/README.md)
- [UART reference](UART.md)
