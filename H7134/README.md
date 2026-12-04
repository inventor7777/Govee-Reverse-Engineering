# Govee H7134 — Heater Max

Current findings, 2026-11-03.

## Support and current behavior

GR Heater uses shared `govee_heater`, model `H7134`. Source is maintained on the
mounted configuration share (links below). Hardware/lighting
configuration stays in gr-heater.yaml; no separate hardware package was requested.

The native climate modes are Off, Heat/Cool, Fan Only and Heat. Heat runs a
fixed level. Heat/Cool heats below its lower setpoint, idles in the middle, and
runs the blower above its upper setpoint. During heating demand, the fan
selector chooses a fixed heat level or staged output (Auto fan). Heat keeps its
fixed level when Auto fan is requested. Staged heat uses the existing YAML
response profiles, hysteresis and hold timer.

ESPHome restores both setpoints. The H7134 panel can change the lower
setpoint. The fan setpoint stays in ESPHome.

Temperature source defaults to the onboard sensor.
Oscillation is climate swing; shutdown duration is hourly, reported durations
are minutes; 24 h cutoff remaining is not lifetime runtime. True faults guard heat;
fresh boot does not justify repeated OFF commands restarting cooldown.

Shutdown Timer is a number that also reads the MCU countdown back in minutes;
the duplicate read-only Timer Remaining sensor is removed. The separate
24-Hour Cutoff Remaining sensor is retained.

Display Sleep controls desired policy with native restore; Display binary sensor
is actual visibility on this model. Wi-Fi follows visibility through YAML.

Fireplace is two orange channels presented as CCT; native light-button events
feed YAML actions. It is not an RGB light. Owner intentionally toggles every event.

Mask `0x80` is stock operation/source metadata, not a thermal fault; physical trigger
not confirmed, so no H7134 Panel Interaction entity is promised.

Full stock 2 MiB backup retained. ESPHome uses a fresh AutoReflect reading for
thermostat control and mirrors changes to the MCU with UART `0x17`. It clears
the override on fallback to the onboard sensor. The effect on the physical
panel still needs verification. Hidden factory commands remain unimplemented.
Shared model capability validation rejects unsupported keys.

## Protocol and implementation references

- [H7134 commands, status offsets, warnings and display semantics](UART.md).
- [Shared heater component contract](/Volumes/config/esphome/Components/govee/heater/README.md).
- [Per-model offsets and capabilities](/Volumes/config/esphome/Components/govee/heater/components/govee_heater/model.h).

PA14 TX / PA13 RX, 9600 8N1; `55 10` / `AA 10` length-bearing frames.
H7134 has a 15-byte status payload, with different offsets from H7131. It reports
actual display visibility independently of Display Sleep policy. Panel setpoint
changes synchronize back to ESPHome. Command 08 reports the separate fireplace
button, not the oscillation/child-lock button. Unsupported options fail validation.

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
