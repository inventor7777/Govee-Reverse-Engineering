# Govee firmware reverse-engineering workbench

Reverse-engineering notes, hardware configuration references, and host regression
tests for ESPHome components maintained on the configuration server.

## Human Written Intro for GitHub

I have working ESPHome components for all of these devices. However, I only publish ESPHome components I believe are top notch, so expect a few weeks to a month before I publish what I've got.

This README is written by and for AI agents, and a lot of files are private and locally stored due to copyright from the original manufacturers. If you need a file that isn't published, feel free to reach out in Discussions!
I would eventually like to rewrite some of this to be more readable, but for now, you'll have to deal with it. Note that AI marks a lot as unverified. Some is valid concern, but some things I test without, you know, informing the AI as such. 

Images are not always the best. I'm better at tinkering than documenting, so I just took a crap ton of pics of each device but I've only marked a few images. My apologies! 
Govee's board designs, diffuser aside, are pretty good, so it's usually self explanatory what pins are which. AI will always tell you to be very careful when bringing the download pins high, but I've had to blindly experiment on some devices with no ill effects.
Keep in mind that the power supplies in the plugs are not isolated, but a decent adapter has always been enough to power mine. The devices running on separate power supplies like the H60B0 have been fine for me to power externally while testing. 

DO ANY MODIFICATIONS AT YOUR OWN RISK! Govee and me are **NOT** responsible IN ANY WAY for any damage done to your devices by following ANY instructions relating to this repository.
This repo DOES NOT include source code or decompiled code from Govee's stock OSes for copyright reasons. If you need further information, feel free to reach out in Discussions.
The entire Govee line of space heaters has been RECALLED due to "posing an overheating and fire risk from wireless control features." Since I rely on the remote start features and use mine mostly attended, I have chosen to continue using mine. 

## Layout

The public repository is a reference for hardware, wire protocols, and bench
tools. The ESPHome components, shared YAML packages, and raw evidence are
kept separately. Paths under `/Volumes/config` and evidence references under
`private/` are for the local workbench. The example YAML depends on files
outside the public checkout. Component tests live with the mounted sources.

| Location | Contents |
|---|---|
| `H<model>/README.md` | Current support, hardware, implementation links and remaining questions |
| `H<model>/UART.md` | Detailed command/status tables and protocol evidence |
| `H<model>/component/` | Local configuration references and YAML checks |
| `/Volumes/config/esphome/Components/` | Authoritative component source and reusable configuration documentation; no workbench source copies |
| [Server ESPHome packages](/Volumes/config/esphome/ESPHomePackages/) | Shared packages, including [basics](/Volumes/config/esphome/ESPHomePackages/basics.yaml). ESP32 is the default. Pass `target_platform: rtl87xx`, `bk72xx`, or `esp8266` through include vars for other supported targets. |
| `H<model>/esphome/` | Model configuration examples for use from the server configuration root |
| `H<model>/private/` | Gitignored firmware dumps, UF2s, captures, logs, app data, generated analysis, and original history |
| `private/` | Gitignored access notes, device inventory, backup inventory, original-file copies, and relocation manifest |
| `tests/` | Local YAML checks. The parent workspace has detailed test notes. |

The uplighter directory is **H60B0**, renamed from H6080 to match its correct
identity. Historical vendor-query filenames containing `h6080` are preserved as
provenance. Raw evidence is kept byte-for-byte. The local
`private/relocation-map.json` records earlier paths.

## UART command references

Use the UART links below for frame formats, commands, status fields, and
open questions. The H60B0 table includes the former Freqchip command reference.

For stock-firmware integration work, [LAN-API.md](LAN-API.md) lists firmware-checked
model compatibility and explains how to send the published inner commands through
the stock LAN pass-through. H6022, H60B0 and H6057 support that path.

## Models

| Model | UART | Implementation / state | Remaining limits |
|---|---|---|---|
| [H5080](H5080/README.md) | [H5080](H5080/UART.md) | Single plug, native YAML; common per-outlet `govee-plug.yaml` package | No power metering |
| [H5082](H5082/README.md) | [H5082](H5082/UART.md) | Dual plug, native YAML with independent outlet controls | No power metering |
| [H5083](H5083/README.md) | [H5083](H5083/UART.md) | Single plug, same behavior as H5080 with different GPIOs; serial flash verified | Physical GPIO/LED observations are distinguished from static inference |
| [H5106](H5106/README.md) | [H5106](H5106/UART.md) | UART air-quality monitor; measurements, time sync, scalar screen settings and day/night profiles; two units flashed | UART long-run reliability, ambiguous raw records, no fabricated overall display switch |
| [H5127](H5127/README.md) | [H5127](H5127/UART.md) | Independent Hi-Link LD1125H radar and assumed NiCera NP624M-F PIR drivers | PIR exact identity/readback and Realtek PWM behavior require hardware confirmation |
| [H5160](H5160/README.md) | [H5160](H5160/UART.md) | Three native GPIO relay channels; stock mappings traced; live peripheral YAML validates/compiles; base image flash verified | Peripheral build not uploaded/tested; physical socket order and LED colors unverified |
| [H601F](H601F/README.md) | Direct lighting outputs | Generic Sunmoon SM18635E driver, native RGBWW main light and 42-pixel native RMT ring; host tests and ESPHome 2026.12.1 MCP compile pass | Serial installation and optical/power acceptance pending; stock Matter OTA Requestor absent from identified constructors |
| [H6022](H6022/README.md) | [H6022](H6022/UART.md) | Table lamp component: global RGB/CCT, scene/music, sleep/wake, four schedules, slap/night settings and recipe actions; serial-installed with controller feedback verified | First off/on after stock-state restore selected white; optical/schedule validation pending; segment controls excluded |
| [H6057](H6057/README.md) | [H6057](H6057/UART.md) | Egg: Wi-Fi OTA obtained and inspected; stock retained | Complex lighting/audio/controller behavior not implemented |
| [H60B0](H60B0/README.md) | [H60B0](H60B0/UART.md) | Uplighter: Realtek Wi-Fi + stock Freqchip controller; ESPHome flashed and updated | DreamView, controller OTA and saved panel presets excluded; detailed scene coverage in command reference |
| [H7111](H7111/README.md) | [H7111](H7111/UART.md) | Tower fan hub/platform driver; eight speeds, patterns, oscillation, timer, Custom, YAML Auto and local schedules; MB Fan | Auto uses an HA temperature import; no direct BLE thermometer receiver |
| [H7122](H7122/README.md) | [H7122](H7122/UART.md) | Separate purifier component; controls and native timer start/cancel | Native timer preset/remaining-time field unresolved |
| [H7123](H7123/README.md) | [H7123](H7123/UART.md) | Separate purifier component; 15 custom levels, presets, base Auto, PM2.5, Air Quality, timer, filter/coefficient controls | High Efficiency/eco policy and exact wear-to-percent formula not cloned |
| [H7126](H7126/README.md) | [H7126](H7126/UART.md) | Separate mini-purifier component; Sleep/Low/High and filter/display controls | Custom scheduling remains YAML-level; no verified countdown readback |
| [H7131](H7131/README.md) / [H7134](H7134/README.md) | [H7131](H7131/UART.md) / [H7134](H7134/UART.md) | Shared `govee_heater` with explicit per-model mapping/capability validation | Model-specific fault/temperature behavior; host tests are not safety certification |
| [H7162](H7162/README.md) | [H7162](H7162/UART.md) | Diffuser; hub/platform UART driver plus native addressable SPI LED light; serial installation, Wi-Fi and MCU replies verified | Physical mist/LED/panel tests and shutdown-delay units pending |

## Bench firmware dumps and serial flashing

Follow the [RTL8720CF tool guide](tools/rtl8720cf/README.md) to probe the chip,
dump and verify stock flash, inspect a serial-install UF2, flash ESPHome, or
resume an interrupted flash. Start with the model README for board pin labels
and boot straps. Save each unit's session artifacts under the model's `private/`
directory. The local IoT device-access guide covers device access and OTA.

## Development and verification

Read [AGENTS.md](AGENTS.md) for agent working rules and documentation ownership.

- Live configurations: `/Volumes/config/esphome/`. Component source is edited
  only under `/Volumes/config/esphome/Components/`; mount the share before driver
  changes. This workbench deliberately contains no duplicate component source
  trees or source symlinks. Resolve current names/IPs through ESPHome MCP; local
  configuration references may be older.
- Use **ESPHome MCP** for production validation, compilation and authorized OTA.
  See [Tests](#tests) for host checks. Compile success and upload success are
  separate evidence.
- C++ owns UART framing, commands, real MCU feedback and necessary synchronization.
  YAML owns indicator policy, derived display state, filters, light effects and
  optional automations. Purifier components stay separate; heaters share code.
- Preserve each unit's configuration/calibration when flashing.
- Read `../CONTACT.txt` for the local workflow and `private/CONTACT.txt` for
  device access/recovery details. Never print or commit keys from live YAML.

## Tests

From this repository's root, run the offline [RTL8720CF flasher tests](tools/rtl8720cf/README.md#offline-tests)
or the [H60B0 bootloader tests](H60B0/freqchip/README.txt). The H60B0 scene
and controller analysis tests require private captures and dumps.

From the local workbench, `sh tests/run.sh` checks the shared YAML on the
mounted ESPHome share. Run component tests with
`sh /Volumes/config/esphome/Components/govee/tests/run.sh`. The parent IoT
workspace's `TESTING.txt` records individual checks.

## Component source and configuration references

The mounted directories below own component source and configuration contracts.
Model READMEs, UART references, and configuration examples remain in this
workbench. Component suites and their fixtures live with the drivers.

| Component | Authoritative source root and configuration reference |
|---|---|
| H7111 tower fan | [h7111_fan/README.md](/Volumes/config/esphome/Components/govee/h7111_fan/README.md) |
| Shared H7131/H7134 heater | [heater/README.md](/Volumes/config/esphome/Components/govee/heater/README.md) |
| H5106 monitor | [h5106_monitor/README.md](/Volumes/config/esphome/Components/govee/h5106_monitor/README.md) |
| H7122 purifier | [h7122_purifier/README.md](/Volumes/config/esphome/Components/govee/h7122_purifier/README.md) |
| H7123 purifier | [h7123_purifier/README.md](/Volumes/config/esphome/Components/govee/h7123_purifier/README.md) |
| H7126 purifier | [h7126_purifier/README.md](/Volumes/config/esphome/Components/govee/h7126_purifier/README.md) |
| H60B0 uplighter | [h60b0_uplighter/README.md](/Volumes/config/esphome/Components/govee/h60b0_uplighter/README.md) |
| H6022 table lamp | [h6022_table_lamp/README.md](/Volumes/config/esphome/Components/govee/h6022_table_lamp/README.md) |
| Hi-Link LD1125H radar | [hi_link_ld1125h/README.md](/Volumes/config/esphome/Components/hi_link_ld1125h/README.md) |
| NiCera NP624M PIR | [nicera_np624m/README.md](/Volumes/config/esphome/Components/nicera_np624m/README.md) |
| H7162 diffuser | [h7162_diffuser/README.md](/Volumes/config/esphome/Components/govee/h7162_diffuser/README.md) |
| Realtek SPI addressable LEDs | [realtek_spi_led_strip/README.md](/Volumes/config/esphome/Components/realtek_spi_led_strip/README.md) |
| Sunmoon SM18635E LED driver | [sunmoon_sm18635e/README.md](/Volumes/config/esphome/Components/sunmoon_sm18635e/README.md) |

The Govee component READMEs are user-facing configuration references. Internal
implementation notes live in each component root's `docs/DEVELOPMENT.md`. The
pre-rewrite READMEs are preserved byte-for-byte in
`private/component-docs-before-rewrite-20261113/`, with a hash manifest.

Each external-component root contains its driver under `components/<name>/`.
These absolute links require the configuration share to be mounted. There is no
copy in this workbench to fall back to: remount the share before changing code.

## ESPHome configuration structure

All Govee UART hubs support native `update_interval`, validated from 1s to 10s.
Defaults remain model-specific; heartbeat and policy timers are independent.

Hub IDs and platform hub references are optional when only one matching hub
exists. These examples omit unnecessary references. Keep a hub `id` when
lambdas or actions use it; specify the platform hub reference when selecting
between multiple hubs. Entity IDs, UART IDs and other references are separate.

Custom UART drivers use a hub plus native entity platforms. The hub owns UART,
model, polling/time settings and protocol actions; entities belong under
`sensor:`, `fan:`, `climate:`, `switch:`, and the other native domains. Each
platform references its hub with `<component>_id`, for example:

```yaml
govee_h7123:
  uart_id: purifier_uart
  auto_mode_output: !lambda |-
    const uint8_t outputs[] = {4, 1, 2, 3, 4};
    return category < sizeof(outputs) ? outputs[category] : 0;

fan:
  - platform: govee_h7123
    name: Purifier
    restore_mode: RESTORE_DEFAULT_ON

sensor:
  - platform: govee_h7123
    pm25:
      name: PM2.5
    filter_life:
      name: Filter Life
```

Fans and the heater climate use direct entity fields. Platforms with multiple
outputs group their named children, including H60B0 lights and H5106 day/night
profile settings. Grouped platform entries also accept an optional `id` for
`!extend` (separate from the hub and child entity IDs). Extend the group, then
put child options under their original key. No runtime entity is allocated for
this merge ID. Component references document the complete keys. This changes
YAML organization, not the C++ entity classes or UART behavior. The heater's
internal native thermostat remains separate; its YAML policy is unchanged.

The independent Hi-Link radar follows the same hub/platform pattern. NiCera PIR
and the GPIO smart plugs already use native platforms. Existing entity-domain
`AUTO_LOAD` declarations remain necessary because the current C++ headers
reference optional entity classes even when their entities are omitted.

## Privacy and preservation

All original files were retained. `private/pre-cleanup-sha256.json` records their
original hashes, and `private/relocation-map.json` maps moved paths. Rewritten original
narratives remain in model `private/history/`; other edited originals remain in
`private/original-files/` or `private/original-documents/`. Model READMEs take
precedence over those chronological records. Consolidated overview originals are
retained in `private/documentation-before-consolidation-20261103/`.

`.gitignore` excludes private directories plus common dump/log/build formats.
It does not scrub files already committed, nor certify that every remaining file
is safe to publish. Review the prospective Git index before the first public push.
