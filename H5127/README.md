# Govee H5127 — Presence Sensor

Current findings, 2026-11-03.

## Support and current behavior

RTL8720CF presence sensor: independent UART Hi-Link LD1125H-family radar and
GPIO NiCera PIR interface; not a generic Govee appliance-UART bridge.
Independent radar/PIR component source is maintained on the mounted
configuration share (links below).
Radar UART PA14 TX/PA13 RX at 115200; PIR data/control PA2/PA3.
The PIR component name NP624M-F is an assumption, not confirmed package identity.
Radar settings/version were captured; firmware banner RKB1125FS2 BW800M V1.0.0
20250421. This firmware reports legacy mth1/mth2/mth3, not every newer threshold
variant. Unreported fields must not be represented as measured values.

Distance and strength presentation is throttled in YAML; raw RX logging was
removed from normal operation. No repeated missing-strength NaN publication.

Button PA18 active-low; status LED PA4 active-low, per-device max_power: 1 override.
Realtek PWM can leave residual LED illumination; PIR initialization/readback and
exact model remain hardware limitations. Full stock backup and serial flash retained.

Use the [RTL8720CF tool guide](../tools/rtl8720cf/README.md) for Wi-Fi flash backups
and ESPHome serial installs. The radar and PIR are separate peripherals.
A further unit was installed as `gr-mmwave-3` with this tool on 2026-11-13,
with the UF2 application at `0x010000`. The first attempt
lost the ROM connection before any flash writes; after reconnecting, all four
sector spans and every untouched-region hash verified. ESPHome booted, joined
Wi-Fi and logged verified PIR configuration. Radar commands were sent, but
radar response/physical detection was not established by that boot capture.
The private successful session is `private/flash-sessions/20261114T023502Z-gxfzvpi6/`
(UTC session timestamp).

Another H5127 installation on 2026-11-13 exercised hardware resume: the ROM
link stopped during the final old-slot verification. After re-entering download
mode, the saved plan verified all four full-sector spans as already matching,
skipped every write, checked all untouched ranges and booted ESPHome. PIR
configuration verified and Wi-Fi connected. Private session:
`private/flash-sessions/20261114T024904Z-8xt4ecxo/` (UTC timestamp).

## Hardware and driver references

| Function | SoC pins / interface |
|---|---|
| Radar | PA14 TX / PA13 RX, 115200 8N1 ASCII |
| PIR | PA2 Serial_In / PA3 Direct_Link, proprietary GPIO clocking |
| Button | PA18, active low |
| Status LED | PA4, active low |

The PIR metal cap reads `350 / NiCERA / 46BF`; NP624M-F is an assumed identity.
Its interface uses 25-bit configuration/readback, not UART.

- [Radar commands, responses and firmware differences](UART.md).
- [Radar driver and configuration](/Volumes/config/esphome/Components/hi_link_ld1125h/README.md).
- [PIR driver, timing and identification limits](/Volumes/config/esphome/Components/nicera_np624m/README.md).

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
