# Govee H5083 — Single Smart Plug

Current findings, 2026-11-03.

## Support and current behavior

Single smart plug; common govee-plug.yaml behavior with H5083 mappings:
relay PA2 active-high, button PA11 active-low, LEDs PA19/PA3 active-low.
PA19 red/PA3 blue naming was inferred from GPIO order/H5080, not independently
confirmed in the retained flash record. BLE code is present in stock firmware.
Full 2 MiB backup verified; ESPHome serial flash completed 2026-11-01, including
all UF2 regions and protected-sector checks. Early hash disagreements were
stale flash cache, not incomplete final writes; final verification supersedes
interrupted-transfer notes. Physical relay/button/LED testing wasn't recorded.

A further H5083 serial installation on 2026-11-13 used the supplied universal
UF2 (ESPHome 2026.10.2 / LibreTiny 1.14.0). All four UF2 regions and the full
partition-table sector verified; system/calibration and the checked final flash
sector remained unchanged. ESPHome booted and obtained a Wi-Fi address. The
per-session script, hashes, pre-write sector and boot capture are under `private/`
with timestamp `20261113-162324`. This does not establish physical relay/LED
behavior for that unit.

Use the [RTL8720CF tool guide](../tools/rtl8720cf/README.md) for new bench backups and
serial installs. The reusable tool completed its first installation on an
H5083 on 2026-11-13. All four complete sector spans and every untouched
flash range verified, including vendor configuration. ESPHome booted with the
original stored MAC and obtained a Wi-Fi address. The private session is
`private/flash-sessions/20261114T012355Z-0mt1kbol/` (UTC session timestamp).
Physical relay/button/LED operation was not tested by the flasher.

## Hardware and verification limits

| Function | SoC pin | Active level |
|---|---|---|
| Relay | PA2 | High |
| Button | PA11 | Low |
| LED-A, inferred red | PA19 | Low |
| LED-B, inferred blue | PA3 | Low |

Both stock slots contain GPIO table `19,3,2,11` for LED-A, LED-B, relay, button.
LED color names are inferred, not independently confirmed by the retained flash
record. Stock digital LED accessors do not establish PWM behavior. No separate
appliance UART controller is needed.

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
