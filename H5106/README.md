# Govee H5106 — Air Quality Monitor

The RTL8720CF Wi-Fi module runs ESPHome and leaves the sensor/display controller
in place. ESPHome exposes temperature, humidity, PM2.5, day/night screen
schedules and MCU diagnostics. The controller applies the screen schedules
and continues to broadcast measurements over BLE.

Temperature unit, time format and screen mode are write-only actions.
The hardware package syncs the controller clock on connect and reconnect.
The device YAML also syncs it on SNTP updates and hourly, so a custom clock
setting lasts until the next sync.

## Backup and installation

Use the [RTL8720CF tool guide](../tools/rtl8720cf/README.md) for Wi-Fi flash
backup and serial installation at **115200 baud**. The original monitor and GR AQM were both flashed.
Use the separate log/download UART and a complete `generic-rtl8720cf-2mb-896k` UF2.

- [Hardware package](/Volumes/config/esphome/ESPHomePackages/Hardware/govee-h5106.yaml)
- [Component configuration](/Volumes/config/esphome/Components/govee/h5106_monitor/README.md)
- [UART reference](UART.md)
