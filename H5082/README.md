# Govee H5082 — Dual Smart Plug

Current findings, 2026-11-03.

## Support and current behavior

Dual smart plug; native ESPHome YAML with independent outlet controls.
Hardware/govee-h5082.yaml includes govee-plug.yaml twice, once per outlet.

Owner's outlet order: outlet1 relay19/button4/blue7/red17; outlet2
relay18/button11/blue3/red2. Relays active-high; buttons and LEDs active-low.
Blue on-state, dim red standby and full-red lock feedback, button locks,
auto-off, native restore behavior and lifetime counters; no power metering.
See the [server hardware package](/Volumes/config/esphome/ESPHomePackages/Hardware/govee-h5082.yaml).

Full stock 2 MiB backup and OTA 1.00.28 are preserved. Serial flashing succeeded;
no working stock OTA replacement method established. Download straps vary by board.

## Hardware

Outlet numbering follows the owner's requested orientation.

| Function | Outlet 1 | Outlet 2 | Active level |
|---|---|---|---|
| Relay | PA19 | PA18 | High |
| Button | PA4 | PA11 | Low |
| Blue LED | PA7 | PA3 | Low |
| Red LED | PA17 | PA2 | Low |

No separate appliance UART controller is needed. Download straps are board-specific.

## Bench backup and serial flashing

Use the [RTL8720CF tool guide](../tools/rtl8720cf/README.md) to probe and back up
the 2 MiB Wi-Fi chip, and to install a complete ESPHome serial UF2 if the
tool accepts its layout. Check the [board-specific download wiring](UART.md#what-uses-uart-on-this-model)
before connecting. Use an image built for this model's outlet and LED mapping.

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
