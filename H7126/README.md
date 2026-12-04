# Govee H7126 — Mini Purifier

Current findings, 2026-11-03.

## Support and current behavior

SR Purifier; independent component on the mounted configuration share (links
below). Owner has one; hardware stays
in main YAML, no unrequested hardware package. UART 19200 uses short55/AA frames
with implicit command lengths, unlike H7123.

Sleep/Low/High, power, Display Sleep/temporary wake, native shutdown duration,
filter life/reset, MCU versions, Panel Interaction events and MCU Connected.

Custom mode is stock Wi-Fi scheduling, deliberately not implemented in C++.
Shutdown duration is acknowledged; genuine remaining-time readback not established.
No air-quality or lock capability invented. Work-time query 15/reply 16 is 24 bit,
not H7123's32 bit counter; coefficient semantics remain less verified here.
Panel bit 128 means interaction, not Operation Error. Display derived in YAML;
Wi-Fi policy, filters and software schedules stay outside the component.

Native fan/supported switch restoration and30 s full-status timeout are implemented.

## Protocol and implementation references

- [Short-frame command registry, packed status and remaining unknowns](UART.md).
- [Component source](/Volumes/config/esphome/Components/govee/h7126_purifier/components/govee_h7126/).
- [Component configuration](/Volumes/config/esphome/Components/govee/h7126_purifier/README.md).

The appliance uses PA14 TX / PA13 RX at 19200 8N1. Frames start `55` / `AA`
and have implicit command-specific lengths; H7123 framing is incompatible.
The filter-use path is 24-bit, not H7123's 32-bit accumulator. Neither arbitrary
air-quality entities nor lock controls should be inferred from SDK registrations.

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
`govee_h7126:`; place the required fan under `fan: - platform: govee_h7126`
with its `name`, `id` and `restore_mode` directly on that entry. Other domains
group their named entities and reference the hub with `govee_h7126_id`.
See [the component configuration reference](/Volumes/config/esphome/Components/govee/h7126_purifier/README.md)
for the full migration map. UART behavior and entity defaults are unchanged.

Reset Filter Life is exposed as the write-only `govee_h7126.reset_filter_life`
action (optional hub `id`), with a native YAML template button retaining the
existing HA control. UART payloads, queue checks and feedback are unchanged.
