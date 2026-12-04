# H7122 UART reference

Updated 2026-11-12 from retained stock traces, labeled captures and current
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

## Capturing stock UART dumps through GoveeShell

The debug console has separate verbosity and subsystem-mask settings. To show
raw appliance UART TX/RX alongside Debug messages:

```text
log print 4
log enable mcu
```

`log info` reports verbosity, but not the MCU mask. `log disable mcu` disables
raw dumps again. The MCU mask is bit `0x04`; its shell enable/disable dispatch
and the UART TX mask check were traced in the retained slot-1 firmware. Both
`uart send:` and `recv:` hex dumps resumed after `log enable mcu` on the live
Wi-Fi1.00.36 unit on 2026-11-12. Evidence is retained in
`private/uart-logging-enable-20261112.bin`. Cloud upload verbosity was unchanged.
Do not rely on these runtime settings surviving a reboot or vendor update.

## Complete extracted command registry

These are the stock table's two size fields, **not** a promise of a same-ID reply.
For example, an F1 request normally produces F2 status. Some SDK placeholders
are registered without a working product handler. Known actual directions and
payloads are specified below; unknown registrations stay U.

| Command | Stock TX bytes | Reply metadata | Meaning / current support |
|---|---|---|---|
| `F0` | 0 | 1 | I/T — empty W heartbeat; M returns 1 byte |
| `F1` | 0 | 0 | I/T — request status; bidirectional request path |
| `F2` | 11 | 11 | I/T/L — 11-byte status |
| `F3` | 1 | 0 | I/T/L — network state |
| `F4` | 1 | 0 | I/T/L — binding start/stop |
| `F5` | 1 | 1 | T/L — factory-test signaling; 00 enters blinking, 04 lights fan-level icon and locks touch (possibly delayed); not exposed |
| `01` | 1 | 1 | I/T/L — power 0/1 |
| `02` | 1 | 1 | I/T/L — manual speed/preset selector |
| `03` | 1 | 1 | U — SDK entry, no mapped product behavior |
| `04` | 1 | 1 | I/T/L — timer enable/cancel only; not an hours setter |
| `05` | 1 | 1 | I/T/L — child lock0/1 |
| `06` | 1 | 1 | U — SDK entry, no mapped product behavior |
| `07` | 1 | 1 | I/T/L — desired display state0/1 |
| `08` | 0 | 0 | U — zero-length placeholder |
| `09` | 1 | 1 | I/T/L — Custom speed encoding1..50, mapped to13 app levels below |
| `10` | 0 | 1 | U — one-byte response metadata only |
| `F6` | 0 | 0 | T — restore-factory/reset request; not implemented; see handler trace below |
| `F7` | 1 | 4 | I/T — version selector/reply |
| `13` | 0 | 0 | I/T/L — panel filter-reset notification and confirmed outgoing reset |
| `14` | 0 | 1 | I/T/L — one-byte air-quality query/report |

### Factory handlers: corrected F6 identification

The retained slot-1 `device_cmd_rsp_handle` decompilation distinguishes these
paths directly. F5 logs `DEV_CMD_TEST_FACTORY` (literal pointer at
`9B027258` → `9B80E1CB`). Its one-byte response values 1 and 2 dispatch
factory-test routines; exact physical test behavior remains unverified.

F6 logs `DEV_CMD_REST_FACTORY` (`9B02786C` → `9B80E3BD`). Its response branch
sets the network indication to disconnected, waits 200 ms, and calls cleanup/
reset routines. It is a restore-factory/reset path, **not** the BLE-update
notification previously recorded here. Exact configuration erasure and the
effect of sending F6 in the opposite direction have not been verified.
Neither factory-test nor reset behavior is exposed by the component or tested
as a complete workflow. F5 values 00/04 were tested on a live appliance below;
the F6 reset path was not tested.
Evidence: `private/ghidra/uart-timer-decompiled.c`, F5/F6 branches in
`device_cmd_rsp_handle`; literal strings checked against the full stock backup.

F5 is also sent during ordinary UART startup synchronization: the timer callback
at `9B027C18`, after the link-ready check at `9B0265FC`, sends table entry 5
(`F5`, one byte) with `00` when `9B025380` returns false, or `04` when true.
That predicate checks the factory marker at `100092E0` against `11031920`.
This startup mode notification does not by itself prove a factory test runs.
"Normal" here describes the Wi-Fi firmware's factory-marker branch, not a
verified panel normal-operation/exit command. The later standalone tests below
show that F5 00 itself causes panel blinking.

The registered factory callback `_factory_notify_event_handle` (`9B024A30`)
also sends F5 notifications with values `01`, `02`, `03`, `04`, `10`, `11`,
`12`, `13`; individual test-event meanings remain unverified. Incoming F5
value `01` calls factory-test startup (`9B025738`); value `02` sets the factory
state to 5 (`9B02575C`) and sends F5 `00` when the factory-marker predicate is
false. The stock `iot_test -test` shell path can call these same start/stop
routines. These findings are static traces, not live test results; see
`private/factory-f5-send-paths-disassembly-20261112.txt`.

#### Live F5 normal-mode notification on GR Purifier

On 2026-11-12, sent `55 12 F5 00 01 00 5D` exactly once through GR Purifier's
native API UART action, after recording a 12-second passive baseline. TX was
confirmed in the device's UART action log. During the following 22 seconds,
no F5 reply was logged; ordinary F2/14 replies continued. The full F2 payload
remained `01 01 01 00 00 00 00 0A 00 00 00` before and after the command.
This establishes no observed immediate reply/status change on the running
controller; it does not establish whether the notification matters at startup
or has an unreported internal effect. No test-mode values were sent.
Evidence: `private/f5-normal-mode-live-20261112.log`.

#### Live F5 factory-mode announcement on GR Purifier

Sent `55 12 F5 00 01 04 61` once at 14:15:43 America/Chicago on 2026-11-12,
then normal-mode `55 12 F5 00 01 00 5D` at 14:16:03. Both TX frames were logged.
No F5 reply was logged; ordinary F2/14 responses continued during both periods.
F2 was `01 01 01 00 00 00 00 0A 01 00 00` throughout the post-command window,
including after F5 00. Unlike the earlier normal-only test, display byte8 was
01, but the short passive baseline contained no full status, so this cannot
be attributed to F5 04. The owner saw no immediate effect from F5 04, but after
the subsequent F5 00 all panel buttons blinked white. A tap temporarily restored
normal appearance, then blinking resumed. Thus F5 00 is **not a verified exit**
from the state produced by this sequence. It was a normal-mode announcement,
not a factory reset. Do not add the sequence or assume a harmless startup banner
based on Wi-Fi-side handler names alone. No additional test values were sent.
Evidence: `private/f5-factory-mode-live-20261112.log`; follow-up passive logs in
`private/f5-after-blinking-passive-20261112.log`.

The owner subsequently reported that the blinking cleared during the passive
follow-up. That session only subscribed to ESPHome logs: it sent no custom
UART commands. The component's existing polling/indicator automations continued.
Self-completion/time-out or an existing periodic command remains possible;
no specific command has been established as the cause of clearing.

#### Owner-isolated F5 00/04 panel behavior

The owner subsequently sent the exact frames individually on GR Purifier:

| W → M frame | Observed panel behavior |
|---|---|
| `55 12 F5 00 01 00 5D` | Panel enters blinking state |
| `55 12 F5 00 01 04 61` after entering blinking | Fan-level icon illuminated; touch controls do not respond |
| `55 12 F5 00 01 00 5D` again | Blinking resumes, fan-level icon clears, UART and touch controls respond |

These are direct owner observations, not a recorded UART-reply capture. They
establish that 00 is not a simple return-to-ordinary-display command and 04
changes the panel's interaction state. The owner's initial report that 04 alone
had no effect was subsequently corrected: after a delay it also reached the
fan-icon/touch-locked state. A prerequisite blinking state is therefore **not
established**. The owner perceived a faster response when already blinking,
but exact latency and its cause have not been measured. The panel was then
left locked for passive UART observation; no further test commands were sent.
No meaning is assigned to untested F5
values. Exact blink duration, automatic exit criteria and the complete stock
factory handshake remain unresolved. Do not automatically add F5 00 to startup
based solely on the Wi-Fi firmware's normal/factory marker distinction.

During a subsequent 35-second passive capture while the owner reported the
fan-icon/touch-locked state, normal F2/14 polling replies continued. No F5
reply or error appeared. F2 remained
`01 01 01 00 00 00 00 0A 01 00 00`, with PM2.5 subsequently changing to `09`.
The ordinary child-lock field F2[6] remained 00 despite the reported touch lock;
the factory interaction state is not represented by that field in this capture.
Evidence: `private/f5-locked-passive-20261112.log`. No custom UART commands were
sent during this session, and the panel was left in the owner's selected state.

## Normal control payloads

| Command | W → M payload | M feedback / interpretation | Evidence |
|---|---|---|---|
| `01` | `00` off, `01` on | Same-ID1 byte and F2[0] | I/T/L |
| `02` | `01` Low, `02` Medium, `03` High, `04` Sleep, `05` Auto, `06` Custom | F2 mode **uses different IDs**, below | I/T/L |
| `04` | `00` cancel, `01` enable panel timer indicator | Does not carry hours/minutes; status bytes 3..5 | I/T/L |
| `05` | `00` unlock, `01` lock | ACK one byte; F2[6] | I/T/L |
| `07` | `00` desired display off, `01` desired on | ACK one byte; F2[8]; Display Sleep entity is inverted | I/T/L |
| `09` | Encoded Custom speed1..50, using the 13-level lookup table below | Generic handler label CONST_HUMI; conversion traced and five encoded levels wire-confirmed | T/L |
| `14` | Empty | One-byte raw air quality; also F2[7] | I/T/L |
| `F0` | Empty | One-byte heartbeat | I/T |

Do not repeat power-on with every speed write: it restarts the panel RGB startup
animation. Stock avoids redundant power-on; component suppresses it as well.

## F2 status: every byte

| Offset | Meaning | Encoding / caveat |
|---|---|---|
|0|Power|0 off/1 on|
|1|Reported mode|1 manual,2 Custom,3 Auto,4 Sleep; **not outbound02 values**|
|2|Mode parameter|Manual1..3; Custom encodings1..50 map to13 app levels (table below); Auto1..3 observed|
|3|Timer state/delay|Physical cycle changes0/1; app5h timer reports2 with bytes4/5 both0; not a remaining-minute count|
|4|Timer hour candidate/selected field|Physical2/4/8h selections observed; meaning beyond selection unresolved|
|5|Second timer hour candidate|Same2/4/8 values observed; no verified countdown readback|
|6|Child lock|0/1|
|7|Air quality|Single byte inµg/m³, app unit confirmed; separate category at offset10|
|8|Desired display|Whole0/1 byte, not split temporary-wake/visibility bits|
|9|Warning flags|Bit0 (`01`): Filter Expired (0%); bit1 (`02`): Filter Warning (5%). Expired reset live-confirmed;5% mask traced in stock logger.|
|10|Air-quality category|0 Green/Excellent,1 Blue/Good,2 Yellow/Moderate,3 Red/Poor; stock log prints raw+1|

## Current ESPHome mapping (2026-11-12)

The mounted component now maps13 Custom levels to the speed slider and exposes
Low/Medium/High/Sleep/Auto as presets. Custom writes are command02/06 followed
by command09's encoded level, then F1; queue capacity is checked for the complete
operation. Preset/manual status uses the distinct F2 mode/parameter encoding.
Auto remains appliance-controlled. No redundant power-on is added to speed changes.

PM2.5 uses the byte at F2[7] and14 replies with confirmed app unitsµg/m³.
Air Quality text comes directly from F2[10]. Filter Expired/Warning independently
use F2[9] masks01/02. Reset Filter Life sends empty13 then F1 and waits for real
MCU status. No calculated remaining-time sensor or timer policy has been added.
Host checks and GR MCP compile passed; no OTA as part of this implementation.

## Stock Custom-button capture (2026-11-12)

With Display Sleep enabled, the user tapped Custom while the display was asleep.
The stock debug console logged this checksum-valid unsolicited report:

```text
AA 12 F2 00 0B 01 02 32 00 00 00 00 1E 00 01 00 0D
```

This confirms power on, reported Custom mode `02`, parameter `32` (50 decimal),
air raw `1E` (30), and display byte `00`. Stock logs independently label those
values `power:1`, `mode:2`, `parm:50`, `air:30`, `led:0`.
No outgoing power/mode command precedes this report within the capture. The
Wi-Fi firmware then refreshes network indication with `F3 02` and starts its
network-display timer. This is evidence of reacting to panel state changes,
not yet a separately identified touch event or actual-display-awake field.
The capture contains only one complete F2 report and no sleep-expiry transition;
the later timer-tap test establishes no wake-only input is available. Custom parameter50 did not by
itself establish its scale; the later 13-level conversion trace below resolves it.

Evidence: `private/captures/h7122-20261112-112638.bin`. The earlier idle capture
`h7122-20261112-112346.bin` reports power off/manual speed2 and display byte01;
it is not a controlled before/after pair for display wake.

## Custom speed conversion: 13 app levels (2026-11-12)

The labeled capture `private/captures/h7122-20261112-114720.bin` contains app
commands `3A 05 02 NN ... XOR8` for levels 1 through 13, then 1 again. These
are decoded MQTT/BLE-style commands printed by the debug console, **not raw
appliance UART frames**. Level1 first enters reported Custom mode2 via the
SHIFT handler; subsequent changes invoke the generically named CONST_HUMI
handler. The running firmware identifies itself as Wi-Fi1.00.36, whereas the
earlier Custom-button capture reported1.00.27; do not assume an unchanged build.

The retained stock slot-1 conversion function `0x9B023A20` uses the 13-byte
table at `0x9B80C728` for app-to-controller conversion, and the 50-byte reverse
table at `0x9B80C6F6` for controller-to-app conversion. The tables round-trip
all 13 supported levels:

| App Custom level | UART command09 parameter, decimal | Hex |
|---|---|---|
|1|1|`01`|
|2|5|`05`|
|3|16|`10`|
|4|20|`14`|
|5|23|`17`|
|6|26|`1A`|
|7|30|`1E`|
|8|33|`21`|
|9|36|`24`|
|10|39|`27`|
|11|42|`2A`|
|12|46|`2E`|
|13|50|`32`|

These are discrete speed encodings, not thirteen consecutive UART values.
This explains the earlier Custom status parameter50: it maps to app level13.
Command09 frames derived from the traced mapping use the normal additive
UART checksum; for example level1 is `55 12 09 00 01 01 72` and level13 is
`55 12 09 00 01 32 A3`. The level13 frame was subsequently wire-confirmed; see the raw UART capture
below. The level1 command09 example remains derived. The table evidence/checks are retained in
`private/custom-speed-evidence-20261112.json`. No component change or upload
was performed as part of this capture analysis.

### Raw UART confirmation (2026-11-12)

Capture `private/captures/h7122-20261112-115343.bin` confirms these actual
transmitted commands, same-ID acknowledgements and corresponding F2[2] values:

| App level from traced lookup | Command09 parameter | Actual W → M frame |
|---|---|---|
|2|5|`55 12 09 00 01 05 76`|
|3|16|`55 12 09 00 01 10 81`|
|5|23|`55 12 09 00 01 17 88`|
|9|36|`55 12 09 00 01 24 95`|
|13|50|`55 12 09 00 01 32 A3`|

Before those writes, stock sends `55 12 02 00 01 06 70` twice (select Custom).
The initial full report has reported mode2/parameter1. All six F2 reports stay
in Custom mode2, with parameter values1,5,16,23,36,50. All extracted TX/RX frame
lengths and additive checksums pass. This confirms command09 changes the actual
controller's Custom parameter, not just Wi-Fi cached state or an MQTT echo.
The remaining app-to-UART table entries remain statically traced rather than
individually wire-tested. No redundant power-on command appears in this capture.

## Air-quality categories and native Auto behavior (2026-11-12)

The user confirmed the app reports the numeric air value in **µg/m³**, with no
scale conversion observed. F2[7] and the one-byte14 reply carry this value;
the capture reaches repeatedFF=255 readings. A one-byte field cannot convey
values above255; these observations do not establish sensor accuracy or an
invalid-value sentinel.

The user observed Green→Blue→Red→Yellow while disturbing the sensor in
`private/captures/h7122-20261112-121741.bin`. Earlier green captures anchor raw
color0. The new capture has three checksum-valid F2 reports:

| Observed color / manual category | F2[10] raw | F2[7] µg/m³ at report | F2[1] mode | F2[2] Auto speed |
|---|---|---|---|---|
|Blue / Good|01|40|03|01|
|Red / Poor|03|136|03|03|
|Yellow / Moderate|02|108|03|02|

Green / Excellent is raw00. The stock diagnostic prints this field plus1, so
its displayed color2/4/3 must not be copied as the wire values. Category names
follow the [H7122 manual's LED Indicators table](https://manuals.plus/m/c6fe7666c49430119b90825e342425e8d25ad9ee0e77b39591d3053bffb7c359).
These report samples are not the exact numeric transition thresholds.

The controller changes its reported Auto speed1→3→2 without any intervening
Wi-Fi speed/mode/power write. Clean TX frames contain only14 queries, F0
heartbeats and F3 network-icon updates; the other text-interleaved TX dumps
are also F3 updates. This confirms the **panel/appliance MCU adjusts Auto
speed itself** in this test, unlike the previously traced H7123 Wi-Fi policy.
Do not copy H7123's software Auto algorithm into H7122. All complete extracted
frames pass length and additive-checksum checks. The detailed threshold,
hysteresis and startup/calibration behavior remain unknown.

## Filter-expired flag and panel reset (2026-11-12)

The user physically reset the filter during
`private/captures/h7122-20261112-115525.bin`. The panel emitted:

```text
AA 12 13 00 00 CF
AA 12 F2 00 0B 01 02 01 00 00 00 00 14 00 00 00 D1
```

The first frame is the zero-payload command13 reset notification. The F2 report
matches the earlier Custom-level1 report byte-for-byte except F2[9], which
changes01→00. Stock's decoded warnings change from `remaining0%:1` (earlier
capture) to `remaining0%:0`; `remaining5%` is0 after reset as well. This confirms
F2[9] bit0 as Filter Expired. No remaining-life percentage or5% warning bit is
established by this physical-reset test; the5% bit was subsequently traced below. The opposite direction was subsequently verified on GR Purifier, below.
All complete extracted hex frames pass length/additive-checksum checks.

### Stock 5% warning mask — static trace (2026-11-12)

`9B0261BC` is the stock warning logger. Both fields read the cached warning
byte at device-structure offset `0x10`, populated from F2 payload offset9 by
the receive handler `9B02687C` (payload copied to structure offset7):

| Field | Instructions | Label string | Meaning |
|---|---|---|---|
|F2[9] bit1 (`02`)|`9B0261DE` load; `9B0261E0` UBFX bit1, width1|`9B80DB07`: `剩余5%% :%d`|5% remaining / Filter Warning|
|F2[9] bit0 (`01`)|`9B0261EC` load; `9B0261EE` AND1|`9B80DB18`: `剩余0%% :%d`|0% remaining / Filter Expired|

This establishes the warning mask directly, without process-of-elimination
inference. Use independent bit tests, not equality against the whole byte.
It does not establish whether the panel keeps bit1 asserted once bit0 activates,
or its exact threshold comparison/rounding. A live5% transition has not been
captured. Focused instructions are retained in
`private/filter-warning-disassembly-20261112.txt`; the UTF-8 labels were read
directly from the same verified stock image. No appliance writes were needed.

### Remote filter reset on GR Purifier (2026-11-12)

Sent the complete frame `55 12 13 00 00 7A` through GR's existing native API
UART action. The controller acknowledged command13 with an empty payload and
reported F2[9] changing01→00:

```text
Before: 01 01 01 00 00 00 00 0A 00 01 00
Reply:  cmd=13 len=0
After:  01 01 01 00 00 00 00 0A 00 00 00
```

This confirms an outgoing reset clears the expired flag on GR's MCU firmware
1.03.09 / hardware1.00.02. The physical-reset bench capture used firmware1.04.02.
The component now exposes this as Reset Filter Life, confirmed through subsequent
full status rather than optimistic flag clearing. Raw API
logs are retained in `private/gr-filter-reset-20261112.log`.

## ESPHome Panel Timer text sensor

`text_sensor.panel_timer` exposes MCU feedback only, with no clock, elapsed-time
calculation or optimistic acknowledgement handling:

| F2[3] | F2[4] | State |
|---|---|---|
|0|Any|Off|
|1|0|On|
|1|2 /4 /8|2H /4H /8H|
|2|Any|On (app-timer mode)|
|Other /unsupported combination|—|Unknown|

The sensor updates on complete F2 reports. Selected-hour labels do not count
down. It remains last-known state if reports stop; MCU Connected separately
indicates full-status freshness. The existing timer buttons remain unchanged.
GR's hardware YAML exposes it as Panel Timer. Host fixtures cover all labels,
unknown values, elapsed time without feedback and truncated-frame rejection.

## Native timer ownership / unresolved mapping

The traced stock **app** countdown lives in Wi-Fi RAM: app33/11 carries enable
and BE16 minutes, but UART04 gets only00/01. At expiry, Wi-Fi sends ordinary
01/00. The panel independently reports2/4/8h choices through F2. Both candidate
hour fields stayed02 after more than30 min of a physical2h timer. No verified
remaining-time field or remote duration setter exists; do not invent one.
A local software countdown would be YAML policy, not an additional UART mapping.
### Five-hour app timer capture (2026-11-12)

In `private/captures/h7122-20261112-115724.bin`, the user sets an app timer to5h.
The only non-query/heartbeat UART write is `55 12 04 00 01 01 6D`: timer
**enable**, with no duration. The controller reports
`AA 12 F2 00 0B 01 02 01 02 00 00 00 14 00 00 00 D3`, meaning timer state02
at F2[3] and zero in both hour-candidate fields F2[4]/[5]. This live result
matches the traced Wi-Fi-owned app countdown:300 minutes stay on the Wi-Fi
side, while the panel receives only the enable command. This test does not
establish the semantics of every timer-state value or test actual5h expiry.

### App remaining-time observation (2026-11-12)

During `private/captures/h7122-20261112-120636.bin`, the user observed the app
countdown changing from1h57m to1h56m for the panel-started2h timer. Every complete
UART frame in this capture is either an F0 heartbeat or a14 air-quality query/
reply; there are no F2 reports or duration/countdown fields. All extracted frames
pass length and additive-checksum checks.

Thus the app can display a countdown without receiving updated remaining minutes
from the controller during this interval. A countdown based on the last panel selection is consistent with this
observation. The capture alone does not identify its owner; the subsequent
static trace below establishes the Wi-Fi-side calculation. It does not establish
a native UART remaining-time query or verify agreement at actual timer expiry.

### Wi-Fi remaining-time calculation — static trace (2026-11-12)

Rechecked the retained slot-1 stock firmware against its saved Ghidra decompilation
and raw Thumb instructions. The Wi-Fi MCU calculates remaining seconds; it does
not require changing minute fields from the panel:

| Path | Address | Confirmed behavior |
|---|---|---|
| F2 receive handler | `9B02687C` | When panel timer hours change and F2[3] is01, passes F2[4] to the countdown adapter |
| Panel countdown adapter | `9B0287E0` | Multiplies hours by60; passes minutes to manager `9B0299D4` with source3 |
| Countdown initializer | `9B029998` | Stores selected minutes and sets expiry to current time + minutes×60 |
| Duration/expiry getters | `9B023618` / `9B023624` | Read minutes at RAM `10009148` and64-bit expiry at `10009150` |
| App query handler | `9B01F12C`, calculation `9B01F600–9B01F66C` | App command `AA 11`: returns enabled flag, original minutes and calculated remaining seconds |

App-protocol response fields, indexed from its `AA 11` header (not UART):
byte2 enabled; bytes3–4 selected minutes BE16; bytes5–7 remaining seconds BE24.
The subtraction is explicit: load expiry, read current time, subtract, clamp
out-of-range results (greater than86,400 seconds, including negative64-bit
results) to0, and write the three remaining-time bytes. These are distinct
namespaces: app11 is not a new appliance UART query.

Thus a panel-started2h timer can appear as1h57m in the app while UART still
reports2/2. It is a Wi-Fi-maintained countdown seeded by panel feedback, rather
than a minute-resolution panel readback. The app may animate between replies;
that UI behavior was not inspected. Accuracy after Wi-Fi reboot or missed panel
reports, and agreement with the panel's actual expiry, remain unverified.

Evidence: `private/ghidra/uart-timer-decompiled.c` (F2 handler, panel adapter,
countdown manager and app11 branch), independently checked against the original
dump with `inspect_firmware.py`. The focused instruction listing is retained at
`private/panel-countdown-readback-disassembly-20261112.txt`.

### Physical timer cycle and display sleep (2026-11-12)

In `private/captures/h7122-20261112-115830.bin`, the user cycled Off→2h→4h→8h→Off,
then left the panel to sleep. Four checksum-valid F2 reports show:

| Panel timer | F2[3] state | F2[4] | F2[5] |
|---|---|---|---|
|2h|01|02|02|
|4h|01|04|04|
|8h|01|08|08|
|Off|00|00|00|

No timer-setting command from Wi-Fi precedes these unsolicited changes. This
confirms controller-originated physical timer selections, distinct from the
app's timer-state02/zero hour fields. It still does not identify countdown
resolution or an outgoing duration setter.

F2[8] remains00 throughout. Near the end, after the final timer-Off report,
Wi-Fi sends `55 12 F3 00 01 00 5B` (icon off) without a new F2 or separate
panel sleep report. This directly verifies the icon-off command that was only
inferred from the earlier network-display timer log. The capture supports
Wi-Fi timing its icon to follow panel sleep, not a newly identified actual
visibility field. Several icon-on writes during the button changes are
interleaved with stock text and cannot all be extracted as clean frame lines.

### Timer-button wake capture (2026-11-12)

`private/captures/h7122-20261112-120315.bin` contains a timer-button tap while
Display Sleep is enabled. The controller reports the ordinary2h timer status
`01 02 01 01 02 02 00 14 00 00 00`; F2[8] remains00. There is no separate wake
notification. The user confirms every available touch also changes a control;
there is no wake-only tap to isolate. Do not expose a fabricated actual-display
state from this capture. A remote panel-duration setter is not a requested
feature; the mapped enable/cancel command remains useful on its own.

## Network / pairing messages

| Wire command | W → M payload | Meaning |
|---|---|---|
| `F3` | `00` / `01` / `02` | Icon off / connecting / connected |
| `F4` | `00` / `01` | Binding starts / binding stops |

These are commands, not observed-icon feedback. Binding may blink, inhibit panel
interaction or be ignored while off; it is not a harmless cosmetic LED mode.
The `govee_h7122.wifi_icon` action exposes these write-only operations.
No icon state is stored or published; YAML owns connection/display policy.
The shared indicator package refreshes its desired command every second.

### Stock network-indicator sleep timer

In `private/captures/h7122-20261112-114532.bin`, the user observed the display
go dark at the end. At 11:45:44 the stock log reports
`_netdisplay_LedDisplay_timer(52): stopLedDisplay_timer`, followed by
`DEV_CMD_CHK_WIFI`. There is no printed F2 report or raw UART hex dump in this
capture; it does not establish a display-off status bit or the transmitted F3
payload. Heartbeat/air-quality handlers continue, so the appliance link is active.

The previously traced slot-2 routine at `0x9B01F798` configures this network-display
timer for `0x399E` = 14,750 ms. Its callback at `0x9B01FB8C` clears network-display
flags and calls the network indicator update routine. Together with the earlier
Custom-button capture, this supports Wi-Fi-side temporary icon timing; it does
not prove that the Wi-Fi chip controls the whole panel's sleep timer.
See `private/display-handling-evidence.txt` for the retained instructions.

## Versions and status exchange

| Direction | Command / payload | Interpretation |
|---|---|---|
| W → M | `F7 01` / `F7 02` | Query firmware / hardware |
| M → W | `F7 [selector,major,minor,patch]` | Four bytes; formatted `major.minor.patch` |
| W → M | `F1`, empty | Request complete F2 status |
| M → W | `F1`, empty | Request W's cached status; W sends F2 only if fresh |

Partial ACKs do not establish full-status freshness. Explicit commands and
unsolicited reports can share command IDs; do not treat every RX as a request.

## Evidence and examples

- [Current implementation](/Volumes/config/esphome/Components/govee/h7122_purifier/components/govee_h7122/govee_h7122.cpp)
- [Framing/parser](/Volumes/config/esphome/Components/govee/h7122_purifier/components/govee_h7122/protocol.h)
- [Stock timer trace](private/timer-and-fan-evidence.txt)
- [Original static map](private/history/protocol-notes.txt), both stock slots
- [Complete registry trace](private/untested-uart-evidence.txt)

`55 12 02 00 01 02 6C` selects Medium without another power-on.
`55 12 04 00 01 00 6C` cancels the panel timer indicator.

### ESPHome timer actions

`govee_h7122.custom_timer_enable: {}` sends `04 01`, enabling the custom timer
indicator without setting a duration. `govee_h7122.timer_cancel: {}` sends
`04 00`, canceling the MCU timer and indicator. Both then request `F1` status.
The actions accept an optional hub `id`. Component timer buttons are removed;
YAML wraps cancel in a native template button. `text_sensor.panel_timer` remains
the sole timer feedback (Off/On/2H/4H/8H), with no inferred remaining minutes.

Reset Filter Life is exposed as the write-only `govee_h7122.reset_filter_life`
action (optional hub `id`), with a native YAML template button retaining the
existing HA control. UART payloads, queue checks and feedback are unchanged.
