# H7134 UART reference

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
minimum 80 ms spacing. Partial tails survive 10 s, but full-status freshness
is 15 s. Temperature-only replies do not refresh full-status connectivity.

## Complete extracted command registry

These are the stock table's two size fields, **not** a promise of a same-ID reply.
For example, an F1 request normally produces F2 status. Some SDK placeholders
are registered without a working product handler. Known actual directions and
payloads are specified below; unknown registrations stay U.

| Command | Stock TX bytes | Reply metadata | Meaning / current support |
|---|---|---|---|
| `F0` | 1 | 1 | I/T — rolling heartbeat |
| `F1` | 0 | 15 | I/T/L — empty query ->F2 |
| `F2` | 15 | 0 | I/T/L — 15-byte full status |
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
| `08` | 1 | 1 | I/T/L — fireplace panel event; not full light state |
| `09` | 1 | 1 | I/T/L — Auto output |
| `15` | 2 | 0 | I/T/L — target BE16 Fahrenheit×100 |
| `16` | 0 | 2 | I/T/L — temperature query/report BE16 Fahrenheit×100 |
| `17` | 3 | 3 | I/T — external temperature override/calibration path |

## Normal control payloads

| Command | Direction / payload | Meaning |
|---|---|---|
|01|W→M / M→W,0/1|Off/on; repeating OFF restarts MCU fan cooldown|
|02|W→M / M→W,one byte|1 Low,2 Medium,3 High; **4 Auto, 5 Fan-only**;0 accepted by stock dispatcher but no named user mode|
|03|W→M / M→W,0/1|Oscillation off/on; exposed as climate horizontal swing|
|04|W→M / M→W,BE16 word|Timer details below; not the 24h cutoff counter|
|05|W→M / M→W,0/1|Child Lock off/on|
|07|W→M / M→W,0/1|Display policy; polarity/status details below|
|09|W→M / M→W,one byte|Wi-Fi-selected Auto output; model-specific values below|
|15|W→M BE16; M→W target report|Target Fahrenheit×100; not Celsius on wire|
|16|W→M empty; M→W BE16|Current temperature Fahrenheit×100|
|17|Stock W→M 3 bytes|Enabled byte + BE16 external temperature (whole °F × 100); disabling sends three zeros. ESPHome mirrors AutoReflect changes; panel effect unverified.|
|F0|W→M / M→W 1 byte|Rolling heartbeat; component 1 s|
|F1|W→M empty|Request F2 status; component 5 s plus16 query|
|F7|W→M`01`; M→W 4 bytes|MCU firmware version `[selector,major,minor,patch]`; component queries firmware only|

Temperature °C=(raw/100−32)/1.8. Component valid temperature raw 1400..11300;
FFFF is invalid. Target accepts 4100..8600
(whole representation in centi-Fahrenheit). HA unit conversion is separate.

Auto 09:0 idle,1 fan-only,2 Low heat,3 Medium heat,4 High heat. ESPHome uses model
offset 1 for heating levels, whether the climate fan selection requests fixed
or staged heating. Home Assistant Heat/Cool sends only the lower heating
setpoint with `15`. The upper fan setpoint stays in ESPHome.

Timer 04 bit 14(`4000`) means enabled; low14 bits are0..1440 minutes. Nonzero start
uses minutes|4000. Cancel clears4000 in the previous cached word, preserving
other bits/duration. Bit15 is stock bookkeeping, not part of minutes. Component
writes hourly steps after live rounding observations, despite broader stock validation.

Display Sleep 07 polarity:0 sleep enabled,1 sleep disabled/desired on. F2 byte 8 bit 7
reports desired on; bit 6 reports actual visibility. These differ from H7131.

## F2 status: all 15 bytes

| Offset / bits | Meaning | Encoding |
|---|---|---|
|0|Power|0/1|
|1|Mode|1/2/3 manual;4 Auto;5 fan|
|2|Auto output|0 idle,1 fan,2 Low,3 Medium,4 High|
|3..4|Auto target|BE16 °F×100|
|5..6|Onboard temperature|BE16 °F×100|
|7 bit 0 (`01`)|Child Lock|0/1|
|7 bit 1 (`02`)|Oscillation|0/1|
|7 bits 2..7|Unmapped/reserved function flags|Do not reuse H7131 masks|
|8 bit 7 (`80`)|Desired display on|Display Sleep is inverse|
|8 bit 6 (`40`)|Actual Display visible|Direct report on this LCD model|
|8 bits 0..5|Unmapped|No claimed behavior|
|9|Stock lighting state|Not full channel brightness/color readback|
|10..11|Timer word|Enable4000, minutes3FFF; disabled publishes0|
|12..13|24h cutoff remaining|BE16 minutes,0..1440|
|14|Warnings/source metadata|Bits below|

## Fireplace panel event08

| M→W payload | Event interpretation |
|---|---|
|`80`|turn_on|
|`00`|turn_off|
|`03`|toggle|

Stock schedules also use80/00. The physical light has two orange PWM channels;
these events aren't RGB or full light-state commands. Component emits events;
owner's YAML intentionally toggles the fireplace for each event. Oscillation/
Child Lock uses a different button/command and mustn't be confused with 08.

## Warning byte (F2[14])

| Bit / mask | Meaning | Implementation / confidence |
|---|---|---|
|0 /01|Overheat|Thermal fault, inhibits heating|
|1 /02|24h automatic shutdown|Reports the MCU cutoff. An explicit restart is allowed, matching the stock power-on handler.|
|2 /04|Tip-over|Fault, inhibits heating|
|3 /08|Temperature/NTC fault|Fault, inhibits heating|
|4 /10|Unmapped|Outside the stock power-on fault mask `0x0D`|
|5..6 /60|Unmapped|No assigned meaning|
|7 /80|Panel/source-operation metadata|Traced stock source metadata, physical trigger unverified; not a fault or exposed Panel Interaction|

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
- [Full registry trace](private/untested-uart-evidence.txt)

H7131 and H7134 deliberately have separate documents: same outer framing does
not imply matching mode IDs, field offsets, display polarity or timer flags.
