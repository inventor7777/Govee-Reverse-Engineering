# H7131 UART reference

Updated 2026-11-03 from retained stock traces, labeled captures and current
component source. Byte offsets are **zero-based within the payload**, excluding
frame headers/checksum. Command/data bytes are hexadecimal; lengths, ranges and
ordinary numbers are decimal. `BE16/BE32` and `LE16/LE32` specify byte order.
`W` = Wi-Fi/ESPHome MCU; `M` = appliance/sensor controller.

**Evidence:** **I** = implemented/decoded by current source; **T** = traced in
stock code; **L** = confirmed by a labeled live capture/test; **U** = registered
but meaning or product behavior unverified. I/T does not imply a physical test.
Unknown/reserved fields are retained rather than assigned invented semantics.

## Electrical interface and framing

PA14 TX / PA13 RX, **9600 8N1**; separate log/download UART normally 115200.
W→M:`55 10 CMD LEN_BE16 PAYLOAD SUM8`; M→W:`AA 10 CMD LEN_BE16 PAYLOAD SUM8`.
SUM8 sums every preceding byte modulo 256. Payload max 20 bytes; TX queue 10 frames,
minimum 150 ms spacing. Partial tails survive 10 s, but full-status freshness
is 15 s. Temperature-only replies do not refresh full-status connectivity.

## Complete extracted command registry

These are the stock table's two size fields, **not** a promise of a same-ID reply.
For example, an F1 request normally produces F2 status. Some SDK placeholders
are registered without a working product handler. Known actual directions and
payloads are specified below; unknown registrations stay U.

| Command | Stock TX bytes | Reply metadata | Meaning / current support |
|---|---|---|---|
| `F0` | 1 | 1 | I/T — rolling heartbeat |
| `F1` | 0 | 14 | I/T/L — empty query ->F2 |
| `F2` | 14 | 0 | I/T/L — 14-byte full status |
| `F3` | 1 | 0 | I/T/L — network indicator |
| `F4` | 1 | 0 | I/T — binding status |
| `F5` | 1 | 0 | T — factory-test registration, not exposed |
| `F6` | 0 | 0 | U — generic factory/reset path, not exposed |
| `F7` | 1 | 4 | I/T — MCU version |
| `F8` | 1 | 1 | U — test/config path, not exposed |
| `01` | 1 | 1 | I/T/L — power |
| `02` | 1 | 1 | I/T/L — mode |
| `03` | 1 | 1 | I/T/L — oscillation |
| `04` | 2 | 2 | I/T/L — shutdown timer BE16 with model flags |
| `05` | 1 | 1 | I/T/L — child lock |
| `06` | 1 | 1 | U — registered one-byte entry, no normal product handler established |
| `07` | 1 | 1 | I/T/L — desired display/sleep policy |
| `09` | 1 | 1 | I/T/L — Auto output |
| `15` | 2 | 0 | I/T/L — target BE16 Fahrenheit×100 |
| `16` | 0 | 2 | I/T/L — temperature query/report BE16 Fahrenheit×100 |
| `17` | 3 | 3 | T — external temperature override/calibration path; not exposed |

## Normal control payloads

| Command | Direction / payload | Meaning |
|---|---|---|
|01|W→M / M→W,0/1|Off/on; repeating OFF restarts MCU fan cooldown|
|02|W→M / M→W,one byte|1 Low,2 Medium,3 High; **5 Auto, 4 Fan-only**;0 accepted by stock dispatcher but no named user mode|
|03|W→M / M→W,0/1|Oscillation off/on; exposed as climate horizontal swing|
|04|W→M / M→W,BE16 word|Timer details below; not the 24h cutoff counter|
|05|W→M / M→W,0/1|Child Lock off/on|
|07|W→M / M→W,0/1|Display policy; polarity/status details below|
|09|W→M / M→W,one byte|Wi-Fi-selected Auto output; model-specific values below|
|15|W→M BE16; M→W target report|Target Fahrenheit×100; not Celsius on wire|
|16|W→M empty; M→W BE16|Current temperature Fahrenheit×100|
|17|Stock W→M 3 bytes|Enabled byte +BE16 external temperature; disabling sends three zeros; source/units require care, not an exposed control|
|F0|W→M / M→W 1 byte|Rolling heartbeat; component 1 s|
|F1|W→M empty|Request F2 status; component 5 s plus16 query|
|F7|W→M`01`; M→W 4 bytes|MCU firmware version `[selector,major,minor,patch]`; component queries firmware only|

Temperature °C=(raw/100−32)/1.8. Component valid temperature raw 1400..11300;
FFFF is invalid. Target accepts 4000..8600
(whole representation in centi-Fahrenheit). HA unit conversion is separate.

Auto `09`: `0` idle, `1` Low heat, `2` Medium heat, `3` High heat.
Stock Wi-Fi firmware also requests `4` for fan-only under Auto (**T**).
In SW1.00.29, the `02 = 4` mode decoder maps Fan Only to internal mode `9`
(`0x9B0299A0`). The stock ECO handler's mode-`9` branch
(`0x9B029818` → `0x9B02983C`) queues `02 = 5` then `09 = 4`.
The original Wi-Fi flash backup contains the same handler and command table.
The MCU's physical response to this sequence is unverified. ESPHome uses
`02 = 4` for standalone Fan Only.

Auto runs in Wi-Fi. The climate fan selection sets fixed or staged heat output
while Home Assistant Heat/Cool is heating. ESPHome sends the lower setpoint
with `15` and keeps the upper fan setpoint local. The panel's boot target of
zero is treated as status only.

Timer 04 uses plain BE16 minutes0..1440,0 cancel. Status bit 15 may be bookkeeping;
reported minutes mask 7FFF. UI accepts whole-minute steps. Display Sleep 07 is
direct:0 disabled/display desired on, 1 enabled/display desired off.

## F2 status: all 14 bytes

| Offset / bits | Meaning | Encoding |
|---|---|---|
|0|Power|0/1|
|1|Mode|1/2/3 manual;4 fan;5 Auto|
|2|Auto output|0..4 status range, heating 1..3. Stock requests 4 for fan-only (T).|
|3 bit 7 (`80`)|Child Lock|0/1|
|3 bit 6 (`40`)|Oscillation|0/1|
|3 bit 5 (`20`)|Display Sleep desired|1 sleep enabled|
|3 bit 4 (`10`)|Display Temporarily Awake|Temporary manual wake, not general visibility|
|3 bits 0..3|Unmapped|No claimed behavior|
|4|Night-light button event|Nonzero triggers toggle; component clears its cached event byte|
|5..6|Shutdown timer|BE16, mask 7FFF, minutes|
|7..8|Auto target|BE16 °F×100;0 boot/unset can occur|
|9..10|Onboard temperature|BE16 °F×100|
|11..12|24h cutoff remaining|BE16 minutes,0..1440|
|13|Warnings/source flags|Bits below|

Night light PWM is local GPIO, **not UART08** (absent from this registry).
Derived actual Display lives in YAML: power AND (not sleep OR temporary wake).

## Warning byte (F2[13])

| Bit / mask | Meaning | Implementation / confidence |
|---|---|---|
|0 /01|Overheat|Thermal fault, inhibits heating|
|1 /02|24h automatic shutdown|Reports the MCU cutoff. An explicit restart is allowed, matching the stock power-on handler.|
|2 /04|Tip-over|Fault, inhibits heating|
|3 /08|Temperature/NTC fault|Fault, inhibits heating|
|4 /10|Unnamed guard bit|Retained in the stock power-on fault mask `0x1D`|
|5..6 /60|Unmapped|No assigned meaning|
|7 /80|Panel/source-operation metadata|Panel Interaction event; not a fault|

Control Inhibited is a **derived ESPHome condition**, not another wire bit:
missing/stale full status, invalid temperature or the model fault mask can assert it.
The cutoff flag remains visible separately and prevents restoring a saved heating mode at boot.
Never interpret every nonzero warning byte as a thermal fault. Received panel
OFF is followed without echoing another OFF, preserving the MCU cooldown.
## Network / pairing messages

| Wire command | W → M payload | Meaning |
|---|---|---|
| `F3` | `00` / `01` / `02` | Icon off / connecting / connected |
| `F4` | `00` / `01` | Binding starts / binding stops |

These are commands, not observed-icon feedback. Binding may blink, inhibit panel
interaction or be ignored while off; it is not a harmless cosmetic LED mode.
The `govee_heater.wifi_icon` action exposes these write-only operations.
No icon state is stored or published; YAML owns connection/display policy.
The shared indicator package refreshes its desired command every second.

## Evidence

- [Shared model offsets](/Volumes/config/esphome/Components/govee/heater/components/govee_heater/model.h)
- [Frame/timer/temperature helpers](/Volumes/config/esphome/Components/govee/heater/components/govee_heater/protocol.h)
- [Current decoder and command construction](/Volumes/config/esphome/Components/govee/heater/components/govee_heater/govee_heater.cpp)
- [Climate Auto mapping](/Volumes/config/esphome/Components/govee/heater/components/govee_heater/heater_climate.cpp)
- [Original static protocol trace](private/history/protocol-notes.txt)
- [Command-table extraction](private/command-table.json)

H7131 and H7134 deliberately have separate documents: same outer framing does
not imply matching mode IDs, field offsets, display polarity or timer flags.
