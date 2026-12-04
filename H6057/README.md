# Govee H6057 — Egg

Current findings, 2026-11-03.

## Support and current behavior

Stock boot log identifies RTL8720CF Wi-Fi HW1.02.00/SW2.00.20; controller reports
HW3.03.01/SW1.00.22. Wi-Fi and controller version namespaces are different.
A corrected Wi-Fi query obtained OTA 2.06.02 (770500 bytes), preserved privately.
UART wrapper resembles H5106:55 01, little-endian length, command and sum8.
Lighting/audio/saved effects make this a larger project; owner deferred it.
No custom ESPHome component, replacement flash or full serial backup established.

An OTA application image alone is not sufficient for full factory restoration.

## Protocol and scope

[UART.md](UART.md) contains the mapped bridge commands and status fields.
The wrapper is `55 01 LEN_LE32 CMD PAYLOAD SUM8`. Controller and Wi-Fi firmware
versions are separate namespaces. Stock C8 requests Wi-Fi version metadata;
A8 answers it, while C0 identifies the controller. The nested lighting/audio
protocol remains only partially traced. There is no ESPHome replacement here.

## Bench backup and serial flashing

Use the [RTL8720CF tool guide](../tools/rtl8720cf/README.md) to probe the Wi-Fi chip
and back it up if the connected ROM confirms a supported RTL8720CF revision and
flash size. A model-specific ESPHome image and serial installation have yet to
be verified. The retained Wi-Fi OTA and the separate lighting/audio controller
are outside the tool's serial-install workflow.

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
