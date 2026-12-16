# Govee H60B0 — Uplighter Floor Lamp

Current findings, 2026-11-03.

## Support and current behavior

Renamed directory from H6080; vendor-query names remain unchanged as evidence.
Realtek RTL8720CM Wi-Fi (4 MiB) plus Freqchip FR8018HD controller (1 MiB).
Live ESPHome Telnet `flashinfo` on 2026-12-15 reported physical flash
4194304 bytes and JEDEC ID `5E 40 16`: Zbit ZB25VQ32-family SPI NOR,
32 Mbit / 4 MiB. The ID does not establish the exact package/revision suffix.
Both full dumps retained and verified. ESPHome replaces Wi-Fi only; stock
lighting/BLE controller remains. Component source and configuration documentation
are maintained on the mounted configuration share (links below).
The UART hub and recipe actions stay under `govee_h60b0:`; entities are grouped
under native ESPHome `light`, `select`, `number`, `binary_sensor` and `text_sensor`
platforms linked by `govee_h60b0_id` (see the component configuration reference).
GR Uplighter main YAML stays un-packaged by owner choice. Its local snapshot
contains device-specific settings and is now private/gr-uplighter.yaml.
UART PA14 TX/PA13 RX at 115200; PA13 pad labeled UART 0 TXD on this board.
All serial flash regions and protected sectors verified; later OTA fixes installed.

Latest recorded build 2026-11-03 08:10:06: device-named brightness master light
replaces Power switch. Master on restores remembered sections; enabling a child
from globally off selects only that child. Ring/projector readback masks corrected.

Eight RGB ring segments, ring/projector/downlight controls, motor speed, music,
scene/DIY actions, timers, wake/sleep and time synchronization implemented.
Built-ins vs recipe uploads,
scene edits, Simple/Advanced DIY were traced; host fixtures cover140 recipes.

DreamView, controller OTA and saved panel presets remain intentionally excluded.
Not every scene/speed/palette combination was physically verified or required.

## Protocol and implementation references

- [Full command, status, scene and DIY specification](UART.md).
- [Component configuration, actions and tests](/Volumes/config/esphome/Components/govee/h60b0_uplighter/README.md).
- [Freqchip read-only dump workflow](freqchip/README.txt).
- [Controller analysis](freqchip/CONTROLLER-ANALYSIS.txt).

Appliance UART is PA14 TX / PA13 RX, 115200 8N1. The PA13 pad is misleadingly
labeled UART0 TXD. Manual section IDs are projector 1, ring 2, downlight 3;
AA42 power flags are global `80`, projector `40`, ring `20`, downlight `10`.
Global power/brightness commands preserve recipes; manual section commands can
replace recipe mode. Motor direction belongs to recipe actions.

The stock Freqchip handshake answers `freqchip` with `FR801HOK`. Only read-only
controller dumping was tested; no controller programming method is established.

## Bench backup and serial flashing

The 4 MiB RTL8720CM Wi-Fi chip requires the model-specific workflow at
115200 baud. The local `private/backup_flash.py` reads the full backup in ROM
download mode. The local `private/flash_esphome.py` records the verified serial
install for `generic-rtl8720cm-4mb-1712k` and pins the historical image and
backup. The [RTL8720CF tool guide](../tools/rtl8720cf/README.md) covers 2 MiB RTL8720CF
devices. The separate FR8018HD has a [read-only dump workflow](freqchip/README.txt).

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
