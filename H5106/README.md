# Govee H5106 — Air Quality Monitor

Current findings, 2026-11-03.

## Support and current behavior

RTL8720CF Wi-Fi bridge with a separate sensor/display controller. Both original
and GR AQM units were flashed; old 'not flashed/no component' notes are obsolete.
Component source is maintained on the mounted configuration share (links below).
Hardware package:
ESPHomePackages/Hardware/govee-h5106.yaml on the configuration server.
The `govee_h5106` hub owns UART and update_interval. Entities use
`platform: govee_h5106` with `govee_h5106_id` under sensor, binary_sensor,
switch, number and datetime. Day/night profile fields are grouped by
entity domain; wire behavior and entity defaults are unchanged.
UART PA14 TX/PA13 RX, 115200 8N1; logger/flasher uses a separate UART.
Exposes temperature, humidity, PM2.5, MCU status/versions, write-only screen-setting actions,
and MCU-owned day/night schedules with levels 1..7 and time entities.
The set_time action accepts either `time_id: sntp_time` or a `time` lambda
returning ESPTime. Main device YAML syncs on SNTP updates and hourly; hardware
YAML also syncs on initial/recovered MCU connection. The component has
no automatic clock-sync callback or pending retry. No software display schedule is hidden
in C++; the MCU stores/applies profiles. Temperature unit, time format and screen mode have no confirmed readback.
They use set_temperature_unit, set_time_format and set_screen_mode actions
under govee_h5106, with no optimistic entity state or startup writes.

The native API `set_custom_time` action accepts integer year, month, day, hour,
minute and second in the configured local timezone. It validates the date and
uses native ESPTime helpers to calculate timestamp, weekday and day-of-year;
libc `mktime` does not share ESPHome's timezone. Native ESPTime validity requires
2019 onward, within the unsigned 32-bit Unix timestamp range. Automatic synchronization
overwrites custom time at its next trigger; this only sets the monitor MCU clock.

Profile writes need a complete fresh profile, preserve untouched fields, queue
edits and await readback; timeout drops queued edits instead of retrying forever.

4096-byte LibreTiny RX ring plus delayed-tail recovery addresses observed bursts
and deferred bytes. Full C1 status freshness is 30 s; other traffic isn't proof
of fresh measurements. Long-run driver reliability remains an open issue.

BLE measurement broadcasts continue from the companion controller.
No MCU calibration/history reimplementation or fabricated overall Display switch.

## Protocol and implementation references

- [UART commands, measurement offsets, time and display profiles](UART.md).
- [Component configuration and transport/write contract](/Volumes/config/esphome/Components/govee/h5106_monitor/README.md).
- [Component source](/Volumes/config/esphome/Components/govee/h5106_monitor/components/govee_h5106/).

The first C1 record contains measurements; later records include configuration.
Do not decode every record as another sample. CF companion reports and F1 history
bursts do not establish fresh measurements.

## Bench backup and serial flashing

Use the [RTL8720CF tool guide](../tools/rtl8720cf/README.md) to probe, back up
and serial-install a complete `generic-rtl8720cf-2mb-896k` ESPHome UF2.
Connect to the separate log/download UART at 115200 baud. The backup and
installation cover the Wi-Fi chip only. See [UART.md](UART.md) for the appliance
link and its pin assignments.

## Evidence and working rules

[UART.md](UART.md) is the detailed mapped wire reference, including unknowns and
evidence qualifications. Raw captures, firmware, flash records and superseded
notes remain under `private/`; they are intentionally gitignored. Historical
notes are evidence, not a statement of current deployment.

Read the root [AGENTS.md](../AGENTS.md) before device work and
[test notes](../README.md#tests) for host checks. Live YAML and installed components
are under `/Volumes/config/esphome/`; local examples are reference snapshots.
Resolve current device identity through ESPHome MCP before OTA or other network
writes. For serial installations, probe the connected chip and inspect the UF2.

The shared hardware package also exposes native API actions to Home Assistant:
`set_temperature_unit` (unit: celsius/fahrenheit), `set_time_format`
(format: 12h/24h), and `set_screen_mode` (mode: pm25/time). Values are lowercase
strings; invalid input logs a warning and sends no command. These are write-only
controls, with no optimistic state or automatic setting changes on boot.
