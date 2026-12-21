# Govee H7134 — Heater Max

The shared ESPHome heater component provides Off, Heat, Fan Only and
Heat/Cool. Heat uses a fixed level. Heat/Cool heats below its lower setpoint,
idles between setpoints and runs the blower above its upper setpoint.
During Heat/Cool heating, the fan selector chooses fixed or staged output.

The panel can change the heating setpoint. ESPHome retains the blower
setpoint. The onboard sensor is the default source. A fresh AutoReflect
reading can drive the thermostat and is mirrored to the controller.

The component exposes oscillation, Display Sleep and actual display
visibility. Fireplace is a two-channel orange light exposed as CCT.
Its button feeds a YAML toggle action.

Shutdown Timer sets and displays the remaining timer in minutes. A separate
sensor reports the 24-hour cutoff.

## Backup and installation

Use the [RTL8720CF tool guide](../tools/rtl8720cf/README.md) for Wi-Fi flash
backup and serial installation at **115200 baud**. Use the separate log/download UART and a complete
`generic-rtl8720cf-2mb-896k` UF2. Stock backups are under `private/`.

- [Heater configuration](/Volumes/config/esphome/gr-heater.yaml)
- [Component configuration](/Volumes/config/esphome/Components/govee/heater/README.md)
- [UART reference](UART.md)
