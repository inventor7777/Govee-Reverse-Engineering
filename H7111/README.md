# Govee H7111 — Mini Fan

The RTL8720CF runs ESPHome and leaves the fan controller in place. The
component exposes eight speeds, oscillation, Sleep, Nature, Turbo and Custom,
plus Display Sleep and a shutdown timer with countdown readback. Custom uses
two timed stages and an indefinite final stage.

MB Fan uses Home Assistant's temperature reading for Auto. The YAML ramps
from speed 1 at 22 °C to speed 8 at 28 °C, with 0.5 °C hysteresis. It idles
below 21.5 °C and restarts at 22 °C. Invalid readings hold the last output.
The stock Govee BLE thermometer binding is outside the component's scope.

## Backup and installation

Use the [RTL8720CF tool guide](../tools/rtl8720cf/README.md) for Wi-Fi flash
backup and serial installation at **115200 baud**. The full Wi-Fi backup is
`private/h7111-full-backup-20261112-183424.bin`. The BLB Fan serial install
and first-boot records are in `private/`. The stock OTA and captures span two
Wi-Fi builds. Use the capture provenance in the UART reference when comparing
them.

- [Component configuration](/Volumes/config/esphome/Components/govee/h7111_fan/README.md)
- [Reference YAML](esphome/govee-h7111.yaml)
- [Stock firmware inspection](inspect_firmware.py)
- [UART reference](UART.md)
