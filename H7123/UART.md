# H7123 UART reference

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

Appliance UART: **PA14 TX → controller RX, PA13 RX ← controller TX, 9600 8N1**.
Separate logger/download UART: PA16 TX / PA15 RX, normally 115200 8N1.
Header labels are board-dependent; these are SoC assignments.

| Direction | Frame |
|---|---|
| W → M | `55 12 CMD LEN_H LEN_L PAYLOAD SUM8` |
| M → W | `AA 12 CMD LEN_H LEN_L PAYLOAD SUM8` |

Length is BE16, payload maximum 20 bytes, total N+6. SUM8 is the additive sum
of every preceding frame byte modulo 256, **not XOR**. Current TX queues hold
10 frames. A partial frame may survive 10 s to tolerate delayed Realtek RX; only
valid full status refreshes the 30 s MCU connection deadline.

TX spacing 100 ms.

## Complete extracted command registry

These are the stock table's two size fields, **not** a promise of a same-ID reply.
For example, an F1 request normally produces F2 status. Some SDK placeholders
are registered without a working product handler. Known actual directions and
payloads are specified below; unknown registrations stay U.

| Command | Stock TX bytes | Reply metadata | Meaning / current support |
|---|---|---|---|
| `F0` | 1 | 1 | I/T/L — one-byte heartbeat |
| `F1` | 0 | 12 | I/T/L — empty status request ->F2 |
| `F2` | 12 | 0 | I/T/L — 12-byte full status |
| `F3` | 1 | 0 | I/T/L — network indicator |
| `F4` | 1 | 0 | I/T/L — binding commands |
| `F5` | 1 | 0 | T — factory-test registration, product behavior not mapped |
| `F6` | 0 | 0 | U — generic factory/BLE path, no user control |
| `F7` | 1 | 4 | I/T/L — MCU firmware/hardware version |
| `F8` | 1 | 1 | U — factory/config/test path; not exposed |
| `01` | 1 | 1 | I/T/L — power 0/1 |
| `02` | 1 | 1 | I/T/L — mode 1..6 |
| `03` | 0 | 0 | U — purpose/working product handler not established; not exposed |
| `04` | 2 | 2 | I/T/L — timer BE16 minutes |
| `05` | 1 | 1 | I/T/L — Pet Lock |
| `06` | 0 | 0 | U — purpose/working product handler not established; not exposed |
| `07` | 1 | 1 | I/T/L — desired display 0/1 |
| `08` | 0 | 0 | U — purpose/working product handler not established; not exposed |
| `09` | 2 | 2 | I/T/L — Auto output / Custom level subtypes |
| `10` | 0 | 1 | U — one-byte reply entry; meaning not established |
| `11` | 0 | 1 | I/T/L — filter percentage query/report |
| `12` | 4 | 4 | T — four-byte registered setting; product meaning unverified |
| `13` | 1 | 1 | I/T/L — reset filter life/counter |
| `14` | 0 | 2 | I/T/L — PM2.5 query/BE16 response |
| `15` | 0 | 4 | I/T/L — filter-use query ->16 |
| `16` | 4 | 0 | I/T/L — BE32 filter-use report; registered write not exposed |
| `1C` | 3 | 3 | I/T/L — selector+BE16 wear coefficient write |
| `1D` | 1 | 3 | I/T/L — coefficient selector query/report |

## Control / report payloads

| Command | Direction | Payload | Meaning / limits |
|---|---|---|---|
|01|W→M / M→W|`00` / `01`|Off/on; full feedback F2[0]|
|02|W→M / M→W|One byte 1..6|1 Low,2 Medium,3 High,4 Sleep,5 Auto,6 Custom|
|04|W→M / M→W|Two bytesBE16|Minutes =word&7FFF,0..1440;0 cancel; bit 15 is a handling-path flag, **not** enabled|
|05|W→M / M→W|0/1|Pet Lock off/on|
|07|W→M / M→W|0/1|Desired display off/on; Display Sleep is inverse|
|09|W→M|`01 output`|Auto output0..4 stock path; base mapping uses1 Low,2 Medium,3 High,4 Sleep|
|09|W→M / M→W|`02 level`|Custom1..15; select mode 6 first|
|11|W→M empty / M→W one byte|0..100|Filter life percent|
|12|Registered W→M / M→W|4 bytes|Unverified four-byte setting; no implemented entity|
|13|W→M|`00`|Reset Filter Life; confirmed sets100% and clears use counter|
|14|W→M empty / M→W BE16|Unsigned concentration|PM2.5 µg/m³ per owner app/BLE observation|
|15|W→M|Empty|Query accumulator; response command16|
|16|M→W|4bytesBE32|Weighted filter-use accumulator; not elapsed lifetime|
|16|Registered W→M|4 bytes|Counter/state write path not exposed or tested|
|1C|W→M / M→W|`selector high low`|Wear coefficient0..250, selectors1..6 below|
|1D|W→M / M→W|`selector` / `selector high low`|Query/read coefficient|
|F0|W→M / M→W|One byte|Component sends0 every 1 s; captured stock uses changing values|

Coefficient selectors/defaults:1 Low=100,2 Medium=110,3 High=120,4 Sleep=100,
5 Auto=100,6 Custom=100. Reset Wear Coefficients sends six 1C writes and 1D queries;
there is no separate reset opcode. Low~100 counts/s and High~120 counts/s were
measured on LR. KR expired unit returned **1,080,000,000** (`40 5F 7E 00`) twice
unchanged, with life0%, expired on, warning off. Likely saturation threshold;
firmware cap and exact percentage formula remain unverified. Filter reset clears
it. ESPHome transports numeric sensors as float32; raw UART retains all 32 bits.

## F2 status: every byte and bit

| Offset | Meaning | Encoding |
|---|---|---|
|0|Power|0/1|
|1|Mode|1 Low,2 Medium,3 High,4 Sleep,5 Auto,6 Custom|
|2|Custom level|0..15 reported; writes1..15; presets don't imply a Custom level|
|3|Pet Lock|0/1|
|4..5|Timer word|BE16 masked7FFF;0..1440 min remaining, also reported by the Shutdown Timer number|
|6 bit 7 (`80`)|Desired display on|Display Sleep is inverse|
|6 bit 6 (`40`)|Display Temporarily Awake|Manual wake during sleep; **not actual visibility by itself**|
|6 bits 0..5|Unmapped/reserved|No invented meaning|
|7..8|PM2.5|BE16 concentration, µg/m³|
|9|Air-quality category|0 Excellent/green;1 Good/blue;2 Moderate/yellow;3 Poor/red;4 Preprocessing/white boot pulse|
|10|Filter Life|0..100%|
|11 bit 0 (`01`)|Filter Expired|Independent from warning|
|11 bit 1 (`02`)|Filter Warning|Stock low-life warning; can be off when expired|
|11 bit 7 (`80`)|Panel Interaction|Flagged panel state change; native event per flagged report|
|11 bits 2..6|Unmapped/reserved|Not exposed as faults|

Derived Display in YAML: power AND (not Display Sleep OR temporary wake).
Base Auto policy lives in **YAML on Wi-Fi** (`auto_mode_output`), sends 09/01 output: category0→4,1→1,2→2,3→3,4→4.
High Efficiency/room-size countdown and eco logic also live in stock Wi-Fi policy;
they are not a separate MCU mode. Mode6 means Custom15-level control.
## Network / pairing messages

| Wire command | W → M payload | Meaning |
|---|---|---|
| `F3` | `00` / `01` / `02` | Icon off / connecting / connected |
| `F4` | `00` / `01` | Binding starts / binding stops |

These are commands, not observed-icon feedback. Binding may blink, inhibit panel
interaction or be ignored while off; it is not a harmless cosmetic LED mode.
The `govee_h7123.wifi_icon` action exposes these write-only operations.
No icon state is stored or published; YAML owns connection/display policy.
The shared indicator package refreshes its desired command every second.

## Versions and status exchange

| Direction | Command / payload | Interpretation |
|---|---|---|
| W → M | `F7 01` / `F7 02` | Query firmware / hardware |
| M → W | `F7 [selector,major,minor,patch]` | Four bytes; formatted `major.minor.patch` |
| W → M | `F1`, empty | Request complete F2 status |
| M → W | `F1`, empty | Request W's cached status; W sends F2 only if fresh |

Partial ACKs do not establish full-status freshness. Explicit commands and
unsolicited reports can share command IDs; do not treat every RX as a request.

## Examples / evidence

| Operation | Complete W→M frame |
|---|---|
|Custom level 15 (after mode 6)|`55 12 09 00 02 02 0F 83`|
|Auto High output|`55 12 09 00 02 01 03 76`|
|Query filter use|`55 12 15 00 00 7C`|
|Reset filter life|`55 12 13 00 01 00 7B`|

[Current decoder/control](/Volumes/config/esphome/Components/govee/h7123_purifier/components/govee_h7123/govee_h7123.cpp),
[framing](/Volumes/config/esphome/Components/govee/h7123_purifier/components/govee_h7123/protocol.h),
[stock registry](private/untested-uart-evidence.txt),
[Auto trace](private/auto-efficiency-stock-trace.txt),
[KR expired counter](private/kr-filter-use-query-20261103.json),
[KR follow-up](private/kr-filter-use-followup-20261103.json).

Reset Filter Life is exposed as the write-only `govee_h7123.reset_filter_life`
action (optional hub `id`), with a native YAML template button retaining the
existing HA control. UART payloads, queue checks and feedback are unchanged.
Reset Wear Coefficients is a YAML template button setting the six number
entities to 100/110/120/100/100/100 (Low/Medium/High/Sleep/Auto/Custom),
waiting for two queue slots before each write/readback pair. No component
reset action, default values or reset state machine remains.
