# H7126 UART reference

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

PA14 TX / PA13 RX, **19200 8N1**. Logger/download serial is separate,115200.
W→M:`55 CMD PAYLOAD SUM8`; M→W:`AA CMD PAYLOAD SUM8`.
**No on-wire length or product byte.** Command-specific lengths below are
required to parse the stream. SUM8 sums preceding wire bytes modulo 256.
Stock parser's synthetic internal length header isn't transmitted.
Current queue 10 frames, minimum 100 ms spacing, partial retention10 s, valid F2
freshness 30 s. Quiet/partial traffic is not fresh status.

## Complete extracted command registry

These are the stock table's two size fields, **not** a promise of a same-ID reply.
For example, an F1 request normally produces F2 status. Some SDK placeholders
are registered without a working product handler. Known actual directions and
payloads are specified below; unknown registrations stay U.

| Command | Stock TX bytes | Reply metadata | Meaning / current support |
|---|---|---|---|
| `F0` | 1 | 1 | I/T — rolling heartbeat |
| `F1` | 1 | 1 | I/T — request state with 01 |
| `F2` | 2 | 2 | I/T/L — packed2-byte status |
| `F3` | 1 | 0 | I/T/L — network status |
| `F4` | 1 | 0 | I/T — binding start/stop |
| `F5` | 1 | 1 | T — factory/config path, not exposed |
| `F6` | 0 | 0 | T — factory/reset path, not exposed |
| `F7` | 1 | 2 | I/T — compact version selector/reply |
| `F8` | 1 | 1 | T — factory/config path, not exposed |
| `01` | 1 | 1 | I/T/L — power 0/1 |
| `02` | 1 | 1 | I/T/L — packed mode/parameter |
| `03` | 0 | 0 | U — purpose/working product handler not established; not exposed |
| `04` | 2 | 2 | I/T — shutdown durationBE16 minutes |
| `05` | 0 | 0 | U — purpose/working product handler not established; not exposed |
| `06` | 0 | 0 | U — purpose/working product handler not established; not exposed |
| `07` | 1 | 1 | I/T/L — Display Sleep0/1 |
| `08` | 2 | 2 | U — two-byte setting, meaning unverified |
| `09` | 2 | 2 | T — shared Auto/Custom selector+parameter path, not exposed |
| `10` | 0 | 1 | U — one-byte reply entry, untraced |
| `11` | 1 | 1 | I/T — filter percent query01/report |
| `12` | 1 | 1 | T — RGB flag0/1, actual product use unverified |
| `13` | 1 | 1 | I/T — filter reset00 |
| `15` | 1 | 3 | T — work-time query,3-byte value; query argument not established here |
| `16` | 3 | 3 | T — 3-byte work-time/state write, not exposed |
| `17` | 1 | 2 | U — query metadata, meaning unverified |
| `18` | 2 | 2 | U — two-byte setting, meaning unverified |
| `1C` | 2 | 2 | T — selector/coefficient setting, not exposed |
| `1D` | 1 | 2 | U — coefficient/query metadata, behavior unverified |
| `1E` | 1 | 2 | U — query metadata, behavior unverified |

## Mapped payloads

| Command | Direction / payload | Meaning / limits | Evidence |
|---|---|---|---|
|01|W→M / M→W,0/1|Power off/on|I/T/L|
|02|W→M / M→W,one packed byte|`16`Sleep,`26`Low,`36`High; high nibblemode, low nibbleparameter6|I/T/L|
|02|Stock mode 4 (`40/46/4A/4F`)|Wi-Fi Custom schedule outputs with parameters0/6/10/15; not an exposed preset|T|
|04|W→M / M→W,BE16|Whole minutes0..1440,0 cancel; ACK is duration, not a proven countdown|I/T|
|07|W→M / M→W,0/1|Display Sleep off/on; direct polarity (different from H7123)|I/T/L|
|09|Registered two bytes|selector 1 Auto0..4 /selector 2 Custom1..15 shared SDK path; feature not established on product|T|
|11|W→M `01` / M→W one byte|Filter percentage0..100|I/T|
|12|W→M / M→W one byte|RGB flag0/1; hardware use not confirmed|T|
|13|W→M `00`|Filter reset; query11 afterward for actual life|I/T|
|15 /16|15 query /16 three-byte value|Work/filter-use24 bit; Wi-Fi state reconciliation traced, rate/units not measured here|T|
|1C|W→M two bytes|Selector1..3 plus one-byte coefficient0..250; formula/defaults unverified|T|
|F0|W→M / M→W,one byte|Rolling heartbeat,1 s in component|I/T|
|F1|W→M `01`; M→W one-byte request|Status query; W replies F2 only from a fresh cached report|I/T|
|F7|W→M `01`firmware /`02`hardware|Two-byte response below|I/T|

Version reply:byte 0 bit 7 firmware,bit 6 hardware; major=byte 0&3F,
minor=byte 1>>4,patch=byte 1&0F. No four-byte H7123 version layout here.

## F2 packed status: every bit

| Byte / mask | Meaning | Caveat |
|---|---|---|
|0 high nibble (`F0`)|Mode1 Sleep,2 Low,3 High,4 Custom schedule|Mode0 tolerated only when off|
|0 low nibble (`0F`)|Mode parameter|Normally6 for fixed modes; schedule values differ|
|1 bit 7 (`80`)|Panel Interaction event|Not Operation Error|
|1 bit 6 (`40`)|Power|1 on|
|1 bit 5 (`20`)|Display Sleep|1 enabled/desired dark|
|1 bit 4 (`10`)|Display Temporarily Awake|Not actual visibility by itself|
|1 bit 3 (`08`)|Unmapped|No invented fault|
|1 bit 2 (`04`)|Motor fault|Component binary sensor|
|1 bit 1 (`02`)|Filter Warning|Separate from expired|
|1 bit 0 (`01`)|Filter Expired|Separate from warning|

Filter Life is a separate11 reply, not embedded in F2. Display is derived in
YAML from power AND (not sleep OR temporary wake). No PM2.5 or lock fields mapped.
## Network / pairing messages

| Wire command | W → M payload | Meaning |
|---|---|---|
| `F3` | `00` / `01` / `02` | Icon off / connecting / connected |
| `F4` | `00` / `01` | Binding starts / binding stops |

These are commands, not observed-icon feedback. Binding may blink, inhibit panel
interaction or be ignored while off; it is not a harmless cosmetic LED mode.
The `govee_h7126.wifi_icon` action exposes these write-only operations.
No icon state is stored or published; YAML owns connection/display policy.
The shared indicator package refreshes its desired command every second.

## Evidence and examples

[Current decoder/control](/Volumes/config/esphome/Components/govee/h7126_purifier/components/govee_h7126/govee_h7126.cpp),
[29-entry command lengths](/Volumes/config/esphome/Components/govee/h7126_purifier/components/govee_h7126/protocol.h),
[stock table](private/uart-command-table.txt),
[full static findings](private/history/protocol-notes.txt).

`55 02 16 6D` Sleep; `55 02 26 7D` Low; `55 02 36 8D` High.
`55 11 01 67` filter query; `55 13 00 68` filter reset.

Reset Filter Life is exposed as the write-only `govee_h7126.reset_filter_life`
action (optional hub `id`), with a native YAML template button retaining the
existing HA control. UART payloads, queue checks and feedback are unchanged.
