# Govee H7123 — Purifier

Current findings, 2026-11-03.

## Support and current behavior

Independent component on the mounted configuration share (links below); shared
Hardware/govee-h7123.yaml
for MB/LR/KR units. KR serial flash/hash verification and Wi-Fi/MCU replies
confirmed 2026-11-03. Don't assume all three run identical source revisions.
UART 9600 PA14 TX/PA13 RX; logger/flasher LTX=PA16, LRX=PA15 at 115200.
Exact successful PA0/PA13 strap pads not recorded; TP1 did not enable download.

The UART hub is configured under `govee_h7123`; native entity platforms use
`platform: govee_h7123` and `govee_h7123_id`. Exactly one fan platform is
required. The [server hardware package](/Volumes/config/esphome/ESPHomePackages/Hardware/govee-h7123.yaml) shows the complete layout.

Fan supports 15 Custom levels plus Low/Medium/High/Sleep/Auto presets, timer,
Pet Lock, Display Sleep, filter life/reset, coefficients and MCU versions.
Shutdown Timer is a number entity: it both sets the duration and reports the MCU
countdown in minutes. The duplicate Timer Remaining sensor was removed.

Wi-Fi owns Auto. YAML `auto_mode_output` maps air category 0/1/2/3/4 → 4/1/2/3/4
(Sleep/Low/Medium/High/Sleep) using command `09`, subtype `01`.
The component invokes this callback only while powered on in Auto with valid
status and restoration complete; it validates output and suppresses duplicates. High Efficiency/eco policy is
stock Wi-Fi-side logic; intentionally not cloned. Manual Custom is mode 6,
not another name for High Efficiency.

PM2.5 uses µg/m³ per owner app/BLE observation, with no scaling. Air Quality
text states: Excellent, Good, Moderate, Poor, Preprocessing. Text sensors lack a
native declared enum; optional legacy raw keys remain available but unconfigured.
Warning bit 7 emits Panel Interaction events, not a problem/fault binary sensor.
Display Temporarily Awake is a transient wake bit; YAML derives actual Display
from power AND (not Display Sleep OR temporary wake). Wi-Fi indication is YAML.

Filter Use Counter: optional disabled diagnostic, state_class total_increasing,
queries 15 every 60 s, BE32 reply 16.
Component publishes raw units; native YAML `round_to_multiple_of: 100` supplies
presentation. Float32 transport cannot preserve every large integer exactly.
LR measurements: High ~120 counts/s, Low ~100 counts/s, matching wear coefficients.
Reset Filter Life clears this counter; it is weighted filter use, not lifetime
runtime. KR expired unit returned 1,080,000,000 twice unchanged, life 0%, expired on,
warning off. Likely saturation threshold; code cap and percentage formula unverified.

Base Auto/metadata/counter changes host-tested and MCP built. Build success does
not prove each older unit has received them. KR's new UF2 was user-supplied.

## Protocol and implementation references

- [Commands, status fields, Auto policy, coefficients and counter evidence](UART.md).
- [Component source](/Volumes/config/esphome/Components/govee/h7123_purifier/components/govee_h7123/).
- [Component configuration](/Volumes/config/esphome/Components/govee/h7123_purifier/README.md).

The appliance uses `55 12` / `AA 12` length-bearing frames at 9600 8N1.
Display visibility is derived in YAML; the temporary-wake bit is insufficient
alone. The optional `air_quality_raw` diagnostic remains supported but is not
configured by the hardware package. Published Air Quality uses Govee's labels.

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

Reset Filter Life is exposed as the write-only `govee_h7123.reset_filter_life`
action (optional hub `id`), with a native YAML template button retaining the
existing HA control. UART payloads, queue checks and feedback are unchanged.
Reset Wear Coefficients is a YAML template button setting the six number
entities to 100/110/120/100/100/100 (Low/Medium/High/Sleep/Auto/Custom),
waiting for two queue slots before each write/readback pair. No component
reset action, default values or reset state machine remains.
