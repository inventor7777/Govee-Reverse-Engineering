# Govee H7131 — Mini Heater

Current findings, 2026-11-03.

## Support and current behavior

BCB Office Heater and SR Heater use shared `govee_heater`, model `H7131`.
Component source is maintained on the mounted configuration share (links below).
Hardware/govee-h7131.yaml is shared on the server; not all local snapshots are
current. Original full backup and unit-specific flash-sector copies retained.

The native climate modes are Off, Heat/Cool, Fan Only and Heat. Heat runs a
fixed level. Heat/Cool heats below its lower setpoint, idles in the middle, and
runs the blower above its upper setpoint. During heating demand, the fan
selector chooses a fixed heat level or staged output (Auto fan). Heat keeps its
fixed level when Auto fan is requested. Staged heat uses the existing YAML
response profiles, hysteresis and hold timer.

The H7131 panel has no target buttons. ESPHome restores both setpoints and
ignores the MCU's boot target of zero. The fan output in Heat/Cool follows the
stock UART trace and still needs verification on hardware. Home Assistant's
default turn-on chooses Heat/Cool, including for the SR Heater's 24-hour cutoff
recovery automation.

Temperature source defaults onboard; SR imports HA room temperature with YAML
conversion/fallback and disconnect invalidation. GR/H7134 remains onboard.

Controls include climate swing, native timer, RGB light, Display Sleep restore,
24 h cutoff remaining and fault/MCU diagnostics. Display report is only temporary
wake; YAML derives actual visibility. Panel Interaction is a native event.

Shutdown Timer is a number that also reads the MCU countdown back in minutes;
the duplicate read-only Timer Remaining sensor is removed. The separate
24-Hour Cutoff Remaining sensor is retained.

Fault masks/model capabilities remain explicit; unnamed bit 0x10 remains guarded.
UART delayed-tail workaround and YAML recovery remain provisional driver workarounds.

## Protocol and implementation references

- [H7131 commands, status offsets, warnings and Auto target ownership](UART.md).
- [Shared heater component contract](/Volumes/config/esphome/Components/govee/heater/README.md).
- [Per-model offsets and capabilities](/Volumes/config/esphome/Components/govee/heater/components/govee_heater/model.h).

PA14 TX / PA13 RX, 9600 8N1; `55 10` / `AA 10` length-bearing frames.
H7131 has a 14-byte status payload. Its display bit means temporary manual wake;
YAML derives actual visibility from power, Display Sleep and temporary wake.
The panel has no setpoint buttons: its boot target of zero must not overwrite
the restored ESPHome target. Unsupported model options fail validation.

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
