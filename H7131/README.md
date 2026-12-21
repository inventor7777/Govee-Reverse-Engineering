# Govee H7131 — Mini Heater

The shared ESPHome heater component provides Off, Heat, Fan Only and
Heat/Cool. Heat uses a fixed level. Heat/Cool heats below its lower setpoint,
idles between setpoints and runs the blower above its upper setpoint.
During Heat/Cool heating, the fan selector chooses fixed or staged output.

The panel has no target buttons. ESPHome restores both setpoints.
Temperature uses the onboard sensor by default. The SR Heater can use room
temperature from Home Assistant and falls back to its onboard sensor.

The component exposes oscillation, an RGB light, Display Sleep and Panel
Interaction events. The YAML derives display visibility from power,
Display Sleep and temporary wake.

Shutdown Timer sets and displays the remaining timer in minutes. A separate
sensor reports the 24-hour cutoff.

## Backup and installation

Use the [RTL8720CF tool guide](../tools/rtl8720cf/README.md) for Wi-Fi flash
backup and serial installation at **115200 baud**. Use the separate log/download UART and a complete
`generic-rtl8720cf-2mb-896k` UF2. Stock backups are under `private/`.

- [Hardware package](/Volumes/config/esphome/ESPHomePackages/Hardware/govee-h7131.yaml)
- [Component configuration](/Volumes/config/esphome/Components/govee/heater/README.md)
- [UART reference](UART.md)
