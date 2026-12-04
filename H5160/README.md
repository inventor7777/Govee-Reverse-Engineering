# H5160

## Hardware and current state

The connected unit identifies as RTL8720CF in its stock boot logs. The ROM
reports silicon revision 3 and the internal-flash interface. A complete 2 MiB
stock backup was read at 115200 baud and checked against incremental ROM SHA-256
results on 2026-11-03. Its local file SHA-256 was rechecked before installation.

The stock application drives three relays, three channel LEDs, three buttons,
and two status LED outputs directly from the Wi-Fi MCU. These mappings were
traced offline from this unit's verified stock backup (slot 1, product `H5160`,
version `1.02.00`). They have **not been physically exercised**. The live
ESPHome peripheral configuration now validates and compiles; it has not been
uploaded or tested on the device.

### Additional bench unit, 2026-12-02

A second unit, distinguished privately by its MAC, accepted the user-supplied
`private/esphome-govee-h5160-dee7-firmware.uf2` (ESPHome 2026.11.2,
`generic-rtl8720cf-2mb-896k`). Serial installation at 115200 verified all four
full-sector write spans and all untouched-region hashes. A full backup was
explicitly declined by the user; partial-sector preservation files, the write
plan, hashes and boot captures remain in
`private/serial-sessions/20261202T185231Z-s45p7yj_/`.

Boot is **not verified**. `disc` returned to the ROM console; the documented
`WDTRST` then produced `[SPIF Err]Invalid ID`,
`[BOOT Err]Flash init error (io_mod=0, pin_sel=0)` and
`StartUp@0x0: Invalid RAM Img Signature!`. ESPHome did not appear in the boot
capture and the configured device remained offline in ESPHome MCP. A complete
power removal followed by normal boot is pending. The reset log establishes a
flash-access startup failure, not its cause; no additional flash writes were
attempted after verification.

## Stock peripheral mapping

Pin numbers below are SoC GPIO names, not PCB pad labels. Channel numbers are
the stock software order (indices 0–2 plus one); physical socket order and LED
colors have not been established.

| Logical channel | Relay, active HIGH | Channel LED, active LOW | Button, active LOW |
|---|---|---|---|
| 1 | PA2 | PA11 | PA9 |
| 2 | PA10 | PA17 | PA19 |
| 3 | PA18 | PA3 | PA7 |

| Other function | Pin(s) | Traced behavior |
|---|---|---|
| Status LED A | PA12 | Active LOW; independently controlled |
| Status LED B | PA4 | Active LOW; independently controlled |
| UART2 debug/download | PA16 TX / PA15 RX | 115200 baud in the captured sessions; [UART reference](UART.md) |
| JTAG pin release | PA0–PA4 | Stock HAL initialization disables JTAG and releases its five pins; PA2/PA3/PA4 are subsequently used above |

The initializer first writes every relay LOW (off) and all five LED outputs
HIGH (off). The plug task then reads each saved channel state and applies it
to the corresponding relay and channel LED. Normal channel updates keep that
LED matched to the commanded relay state. This is software state, **not a
separate relay-contact feedback input**.

Each button descriptor inverts its input. A short press/release invokes the
matching channel toggle. The key manager has a 20 ms service interval and a
5000 ms hold threshold. Its event IDs are 0 (single), 1 (multiple click), and
2 (hold). In this product's registered callback, only event 0 toggles a relay;
other events reach a `LONG_KEY` log without a relay action. That callback does
not establish a pairing/reset gesture.

### Status LED behavior

The following are stock light-state IDs, not GPIO levels or UART commands.
The normal status path uses light index 4, representing the PA12/PA4 pair.
Blink intervals are nominal: the worker checks its timer every 100 ms.

| State ID(s) | PA12 / A | PA4 / B | Identified use |
|---|---|---|---|
| `0x0F` | Blink, 1000 ms on / 1000 ms off | Off | `IOT_BLE_WIFI_CONFIG_START`; also selected in one startup branch |
| `0x10` | Off | On | `IOT_BLE_WIFI_CONFIG_FAIL` / `IOT_BLE_WIFI_CONNECT_FAIL`, and connection flag clear |
| `0x11` | On | Off | `IOT_BLE_WIFI_CONFIG_SUC`, and connection flag set |
| `1` | Alternates with B, 1000 ms per phase | Alternates with A | Factory event 3 |
| `3`, `11`, `18` | Blink, 1000 ms per phase | Off | Other dispatcher states; factory events 4 and 2 select 3 and 11 |
| `4` | Blink, 2000 ms per phase | Off | Factory event 6 |
| `7` | Off | Blink, 500 ms per phase | Factory event 9 |
| `10` | Off | Blink, 1000 ms per phase | Factory event 1 |
| `2` | Off | On | Factory event 5 |
| `5`, `6` | On | Off | Factory events 7 and 8 |

The factory dispatcher also has operations that turn **all relays and channel
LEDs on or off** (light states 8, 9 and 12). It must not be reused as a harmless
LED test interface. Factory event numbers above identify the traced caller;
their production-test meanings have not been assigned. No physical color has
been inferred from the networking events.

No additional product GPIO initialization was found through the traced GPIO
and key HAL entry points. There is currently no evidence of an external
power-meter, ADC sensor, buzzer, PWM lighting, I²C peripheral or inter-board
appliance UART in this application. That is a tracing limit, not proof that
every unused pad or SDK peripheral is absent. Wi-Fi, BLE, software timers and
watchdog services are also initialized; their presence does not add an outlet
measurement capability.

### Reproducible code evidence

All addresses below are virtual addresses in **stock slot 1**. Slot 2 contains
a different diagnostic-looking build and is not the source of this pin map.

| Address | Evidence |
|---|---|
| `0x9B80AEF3` | Three `(LED, relay, button)` byte tuples: `0B 02 09 / 11 0A 13 / 03 12 07` |
| `0x10000674` | GPIO HAL table: port indices 0–19 map to the same physical pin numbers |
| `0x9B01FE84` | Product initialization: table iteration, output setup/off levels, key registration, PA12/PA4 setup |
| `0x9B01F334` | Relay accessor: table column 1, logical state passed directly to GPIO write |
| `0x9B01F374` | Channel LED accessor: table column 0, logical state XOR 1 before GPIO write |
| `0x9B01F2E0`, `0x9B01F2EA` | PA12 and PA4 accessors: logical state XOR 1 |
| `0x9B029BB4` → `0x9B01CD80` | HAL/native GPIO write; nonzero selects set register, zero selects clear register |
| `0x1000063C` | Three 12-byte button descriptors: pins 9/19/7, invert 1, policy 1, hold 5000, callback `0x9B01F889` (Thumb) |
| `0x9B029698`, `0x9B02976C` | Inverted button read and key-event state machine |
| `0x9B01F888`, `0x9B01F7D0` | Channel lookup/toggle and relay/state/LED update |
| `0x9B01FB7C` | Saved-state restoration and connection-status polling |
| `0x9B01F5C8`, `0x9B01F404` | Light-state dispatch and timed blink worker |
| `0x9B01FA08`, `0x9B01F934` | BLE Wi-Fi configuration and factory-event callbacks |

[inspect_firmware.py](inspect_firmware.py) verifies the backup hash before
disassembling; for example:

```sh
govee-dump-venv/bin/python H5160/inspect_firmware.py 9b01fe84:120 9b01f2e0:b0
```

The [Ghidra setup](ghidra/H5160Setup.java) maps the captured ROM, initialized RAM,
slot-1 text and rodata; [the exporter](ghidra/H5160Export.java) retains decompiled
functions and caller references. Private `ghidra/peripheral-{initial,followup,final}.c`
and the Capstone listings preserve the trace. `peripheral-mapping-verification.json`
records checks of the source hash, pin table, button descriptors, identity port
map and critical accessor/polarity instructions. Decompiled signatures are
provisional; the pin/polarity claims were cross-checked against Thumb instructions.

## ESPHome base configuration

The server's `govee-h5160.yaml` validates with
`generic-rtl8720cf-2mb-896k` and the shared LibreTiny basics package, which
includes ESPHome OTA. The OTA overrides match this unit's stock partition table.
[Server basics package](/Volumes/config/esphome/ESPHomePackages/basics.yaml) with `target_platform: rtl87xx`

| Partition | Offset | Length |
|---|---:|---:|
| Bootloader | `0x4000` | `0x8000` |
| FW1 | `0xC000` | `0xE0000` |
| FW2 | `0xEC000` | `0xE0000` |

The initial UF2 is user-supplied. Live YAML and credentials belong on the ESPHome
server; repository files are reference and bench tooling only.

### Configured ESPHome controls

`/Volumes/config/esphome/govee-h5160.yaml` includes the existing
`ESPHomePackages/Hardware/govee-plug.yaml` three times in single-LED mode,
with independent outlet IDs, buttons,
Button Lock, Power On Behavior, auto-off controls and lifetime statistics.
Power On Behavior defaults to Restore Last State, using the existing package's
ESPHome preference-backed state and startup restoration. The package initially
sets GPIO switches off, then applies that saved policy; its preference flush
interval remains five minutes. No shared relay package was changed.

The device YAML supplies each outlet's relay/button/indicator pins and selects
`govee_plug_single_led: true`. The shared package owns outlet behavior; the two
separate status lights remain in the main YAML. Existing outlet IDs, internal
indicator/output IDs and preference-backed settings are preserved. Each channel
has persistent LED Enabled and Standby LED switches plus Standby LED Brightness
(1–100%, default 30%). Its single-color active-low PWM indicator is full
brightness when the relay is on, dimmed to the selected brightness when off
with standby enabled, and otherwise off. Standby defaults off, matching the
shared plug package. The three independent PWM pins are PA11/PWM0, PA17/PWM5
and PA3/PWM3.

A locked button press gives two 250 ms off/on flashes at full brightness and
then restores the current on/standby/off indicator state. As in the single-plug
package, locked-press feedback works even with normal LED indication disabled.
Changing LED/standby controls during feedback stops the sequence and applies
the new state immediately. Feedback uses internal monochromatic light actions
so its cached light state stays consistent with the physical PWM output.

Status LED A (PA12) and B (PA4) are independent Home Assistant monochromatic
lights using active-low 1 kHz PWM. They restore their own light state and have
no network-status automation yet. LibreTiny's board definition supports both
PWM pins; actual dimming and colors still need physical confirmation.

The shared-package migration validated and compiled through ESPHome MCP on
2026-11-10, with no OTA. The dual-LED H5082 configuration was also checked after
adding internal LED ID overrides and preserving single-LED feedback cancellation.
The three expanded H5160 LED lambdas passed 144 host state combinations.
Migration evidence is retained in `private/package-migration-20261110/`.

Earlier ESPHome MCP validation and compilation succeeded on 2026-11-03. A host check
exercised 144 cases of the actual three LED lambdas, covering enabled, relay,
standby, brightness and previous light states, including feedback restoration.
Structural checks covered pin assignments, includes, persistent controls,
feedback cleanup and exposed PWM lights. Build and check results are retained privately in
`esphome-configuration-verification.json`. This was a configuration/build task,
not an OTA installation or physical relay test.

## Serial access and preservation

UART2 uses TX PA16 and RX PA15 at **115200 baud**. Faster bulk reads were rejected
because of corruption. The `$8710c>` prompt is the ROM debug console, distinct
from the actual UART downloader. Use the [RTL8720CF tool guide](../tools/rtl8720cf/README.md)
for backup and installation after the downloader is active. Entering download
mode on the documented unit required the separate transition below.

On this unit, the successful console-to-downloader transition called ROM
routine `0x11C2D` through a verified-empty RAM command slot. The routine was
identified from this chip's captured ROM by its downloader command registration
and UART pin setup. It printed `Download Image over UART2[tx=16,rx=15]
baud=115200` and answered paced `ping` commands. Neither a reset-vector jump nor
the tested SDK reboot helper established a downloader connection. The working
transition's guarded script and original register evidence remain under
`private/enter_rom_downloader.py` and `private/direct-rom-transition.json`.
Do not assume these addresses apply to another ROM revision.

The unit connected on 2026-12-02 has an unprogrammed eFuse Wi-Fi MAC field and
a flash-stored MAC at `0x1F2018`. Its live MAC differs from the historical
2026-11-03 backup, and its containing sector also differs. Do not treat that
historical file as a verified same-unit backup for the current bench device.
The live sector, MAC extraction and comparison are retained privately in
`private/serial-sessions/20261202T183549Z-single-connection/mac-read.json`
and its adjacent sector capture. No flash or eFuse programming was performed.

On 2026-12-02, two guarded retries passed the identity, entry-byte and empty-slot
checks and printed that downloader banner, but the first ping was incomplete and
subsequent pings received no reply. A banner alone does not verify a working
connection. Those attempts used paced downloader commands with a leading newline;
the historical script uses the base ltchiptool command format. The private
`enter_rom_downloader_v2.py` keeps one serial connection through the handoff,
checks the complete banner and uses plain `ping\n`, saving raw replies in a new
private session. On 2026-12-02, that revised handoff passed a comparison of all
456 bytes of the ROM downloader routine, waited one second after the banner,
and established communication: the first ping received no reply, the second
returned `ping`, and a subsequent base ltchiptool ping and chip-identity read
both passed at 115200 baud. No flash or eFuse writes were performed. Evidence
is in `private/serial-sessions/20261202T183549Z-single-connection/`. Its offline
response checks also pass. The successful attempt changed connection lifetime,
command format and timing together; it does not isolate the original failure.

The banner precedes UART setup at `0x11CBA`, downloader shell callback/list
setup and command registration, an eFuse read at `0x11D80`, and entry into the
command loop at `0x11DBC`. Treat the banner as entry progress; require a valid
ping and chip-identity read before proceeding. These addresses refer to the
captured ROM, not a general SDK contract.

Installed ltchiptool's fallback path requires an existing spare RAM command to
redirect; the empty command list observed here does not provide one. For revision
3 it requests `memory_boot(0)`, which adds the Thumb bit and calls address
`0x00000001`. The captured ROM starts with vector words `0x1003FA00` and
`0x00000A01`, so address zero must not be assumed to be a callable reset routine
for this unit. Neither observation proves the cause of the direct-handoff stall.

The historical `private/backup_flash.py` also requires the downloader
to be active.
It reads the complete flash without sending a flash payload, checks ROM hashes,
and leaves download mode active. The historical `private/flash_esphome.py` pins the
selected UF2 and stock backup hashes, checks the connected unit against the
backup, preserves the partition-sector tail and configuration/calibration
regions, and verifies written regions before booting.

Private evidence includes:

- `h5160-full-backup-20261103-160136.bin`, SHA-256
  `b7f0220685cea0f612fe2f760cc07265b5f171982ab5509bc72beea5b0f90082`,
  plus its verification JSON and hash sidecar.
- `rtl8720cf-rev3-rom.bin` and its hash sidecar.
- `esphome-govee-h5160-firmware.uf2`, SHA-256
  `bc3eef767dd0402477ac2a9aa5256500bc01e1e1771b1d57d92bef9063295cfc`.
- Serial transition, flash-install and first-boot logs. A completed installation
  is recorded by `h5160-flash-verification.json`; progress logs alone are not
  proof of a completed flash.
