# Govee H7122 — Purifier

Current findings, 2026-11-12.

## Support and current behavior

GR Purifier and BLB Purifier; independent component maintained on the mounted configuration share
(links below).
UART 9600, length-bearing55 12/AA 12 framing. 13 Custom levels on the speed slider, Low/Medium/High/
Sleep/Auto presets, child lock, Display Sleep, PM2.5 (µg/m³), Air Quality, filter
warning/expired flags and Reset Filter Life, Panel Timer status, MCU diagnostics,
UART-only timer start/cancel. Redundant power-on suppressed during speed changes.
Timer select removed: remote enable/cancel works, remote preset/true remaining
field unresolved. Both candidate hour fields stayed 02 after 30+min of a 2 h timer.

No actual-display visibility report established; YAML gates Wi-Fi indicator
using desired Display Sleep. Do not copy H7123 display offsets here.

Native fan/supported switch restore waits for valid MCU status and reconciles
once; explicit user changes cancel pending restore. Full-status timeout30 s.
Partial frames retained10 s for LibreTiny delayed RX; a timeout is not a fault
that turns the purifier off. Software countdowns/schedules remain outside C++.

Additional stock captures on 2026-11-12 mapped the 13-level Custom speed
conversion and confirmed Filter Expired at F2[9] bit0 via a physical reset.
The panel also sends a command13 reset notification; an outgoing command13 was
verified to clear GR Purifier’s expired flag. These new mappings are
recorded in UART.md and implemented in the mounted component and H7122 hardware
package. Timer behavior remains unchanged.
The 5% Filter Warning mask is also traced directly: F2[9] bit1; bit0 is Expired.
The app's numeric air reading is confirmed inµg/m³. All four color categories
are mapped; a labeled live test confirms the appliance MCU changes Auto speed
without Wi-Fi speed writes. H7123's Wi-Fi-owned Auto policy does not apply here.

## Protocol and implementation references

- [Full command registry, distinct command/status mode IDs and timer evidence](UART.md).
- [Component source](/Volumes/config/esphome/Components/govee/h7122_purifier/components/govee_h7122/).
- [Component configuration](/Volumes/config/esphome/Components/govee/h7122_purifier/README.md).

The appliance uses PA14 TX / PA13 RX at 9600 8N1, with `55 12` / `AA 12`
length-bearing frames. Command mode values and F2 reported mode IDs differ;
use the separate tables in UART.md. The unresolved panel timer fields must not
be presented as a confirmed remaining-time sensor. Stock Wi-Fi firmware instead
seeds its own expiry from panel-selected hours and returns calculated remaining
seconds to the app; this is not a minute-resolution panel UART report.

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

## ESPHome configuration structure

The UART hub and entity platforms are separate. Keep `id` and `uart_id` under
`govee_h7122:`; place the required fan under `fan: - platform: govee_h7122`
with its `name`, `id` and `restore_mode` directly on that entry. Other domains
group their named entities and reference the hub with `govee_h7122_id`.
See [the component configuration reference](/Volumes/config/esphome/Components/govee/h7122_purifier/README.md)
for the full configuration contract. `sensor.pm25` replaces `air_quality_raw`;
`text_sensor.air_quality`, `binary_sensor.filter_expired` / `filter_warning` and
`button.reset_filter_life` are optional native platform children. GR's hardware
package exposes all of them. `text_sensor.panel_timer` reports Off, On, 2H, 4H
or8H from MCU feedback; On means active without a panel duration. Unexpected
values report Unknown. Hour labels are selected durations, never remaining time.
The fan ID and restore mode are retained.

BLB Purifier was serial-flashed on 2026-11-12 with the supplied
`private/esphome-blb-purifier-firmware.uf2` using
`private/flash_blb_purifier.py`. Application, bootloader, full
partition-table sector and old-slot marker all passed ROM SHA256 verification.
The table-sector remainder was read from this unit and preserved; reserved
regions `1000+3000` and `1CC000+34000` retained their original hashes.
ESPHome booted and joined Wi-Fi; live F2 status, PM2.5 and both F7 version
replies were received. No F5 startup commands were added. Verification and
first-boot logs are under `private/blb-purifier-*`; current network identity
is available through ESPHome MCP.

Verification: purifier host suites (including13-level round trips, presets,
filter flags/reset, atomic queue rejection and native restoration) and platform
ownership checks pass. ESPHome MCP validation and compile of gr-purifier.yaml
succeeded, job8fee688a8b16: flash648489/917504 bytes, RAM13529/262144 bytes.
No OTA was performed; combined controls still need testing on the appliance.

Timer control uses the write-only `govee_h7122.custom_timer_enable` (indicator
only, no countdown) and `govee_h7122.timer_cancel` actions. The hardware package
provides a template Cancel Shutdown Timer button calling the cancel action;
Panel Timer remains read-only MCU status. No countdown is estimated.

Reset Filter Life is exposed as the write-only `govee_h7122.reset_filter_life`
action (optional hub `id`), with a native YAML template button retaining the
existing HA control. UART payloads, queue checks and feedback are unchanged.
