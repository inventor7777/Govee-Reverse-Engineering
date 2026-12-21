# H6022 controller protocol

Evidence date: 2026-12-15. These are H6022 firmware traces, not H60B0 assumptions.
No application commands have been sent to this lamp during this analysis.
New traces use the secondary Freqchip application **1.00.14**, mapped at
`0x01000000` from raw flash offset `0x69000`. Addresses explicitly marked
primary in the core reference below are historical evidence, retained for
provenance; use the active handler column in [the controller registries](#controller-registries).
Realtek addresses use its FW1 map; its running slot has not been proven.
Generated decompilation, assembly evidence, inventories and projects stay private.

## Architecture and image versions

Keep the FR8018HD stock and replace the RTL8720CM Wi-Fi firmware. The Freqchip
contains the LED renderer, local music processing, BLE, buttons and settings.
Its H6022 board record specifies **132 LED positions and 15 logical segments**.
The cylinder renderer is specifically initialized with an **11 × 12 grid**
(`0100CD4C` → `01025D78`), matching the owner's cylindrical wrap description.
Physical top, seam and handedness remain unmeasured; the index transformation
is established below. Fifteen manual segments and 132 pixels are different APIs.

Two applications occupy raw offsets `000000` and `069000`, each using virtual
base `01000000`. Both have an H6022 board record and the same segment/position
counts. Realtek's saved BLE version is **1.00.14**, matching the secondary
Freqchip C0 info string (`01041AB6`, secondary mapping); the primary reports
1.00.10 (`01040176`). This identifies the last observed controller version,
and the installed ESPHome lamp also reported controller firmware 1.00.14.
Bootloader slot-selection semantics have not been established. Header word at +18 is
0 in primary and 1 in secondary; its selection semantics remain untraced.
The secondary adds `33 05 20` breathing-training control and A3 family `70`
configuration. Current tracing focuses on this last-observed active version.
Board record byte +15
(hex offset) also differs (01 versus 02); meaning not established.

Startup initialization tables supply four flash-to-RAM copies, including code
and initialized globals. The analysis reconstructs these; importing flash alone
leaves important data structures misleadingly empty.

## Application UART versus download UART

The controller initializes UART0 with pin selectors PA4 and PA5, baud selector 8,
and a 512-byte receive buffer. The vendor SDK defines selector 8 as 115200.
The datasheet assigns UART RX to PA4 and TX to PA5. Thus the static application
mapping is **PA4 RX / PA5 TX, 115200**; pad identity/continuity is not yet checked.
The owner's successful download wiring was PA2/PA3. Keep these interfaces
separate in notes; do not assume a download pad is the Wi-Fi control bus.

Both Realtek builds independently initialize **PA14 TX / PA13 RX, 115200 8N1**
(FW1 `9B03162C`, FW2 `9B044B14`). The expected cross-connection is Realtek
PA14 to Freqchip PA4, and Freqchip PA5 to Realtek PA13. Physical continuity
remains unchecked. See the [Realtek image analysis](realtek/README.md) for saved version evidence.

References: [vendor UART header](https://github.com/qdfreqchip/FR801xH-SDK/blob/master/components/driver/include/driver_uart.h),
[FR801xH datasheet](https://datasheet.lcsc.com/datasheet/pdf/a504dd90d3bf05f8f2114f6fd65fb370.pdf?productCode=C2688843).

## Outer transport

```text
55 01 LEN_LE32 COMMAND PAYLOAD SUM8
```

LEN counts payload bytes only. SUM8 is the sum of all preceding frame bytes
modulo 256. The parser checks length, checksum, resynchronizes and abandons
incomplete payloads after approximately 2 seconds. Its generic parser accepts a
nonzero second header byte, but application framing uses 01. Do not send large
packets just because the generic parser has a larger scratch buffer.

Active outer registry: `01041FD0`, dispatched by `0100AC98`.

| Command | Behavior traced | Response / caution |
|---|---|---|
| 81 | Device information | C0, 60-byte payload; identity strings included |
| 82 | Request full state | C1; request bytes `55 01 00 00 00 00 82 D8` |
| 83 | Dispatch 20-byte inner commands | Inner replies routed through response path |
| 86 + STATE | Global power; zero off, nonzero on | Feedback requested after accepted update |
| 87 + PERCENT | Global brightness; clamps above 100 | C2 brightness update path exists |
| 88 + R G B K_H K_L | Global color/CCT across all logical segments | Selects manual base 5/submode 0D; C3 color update path exists |
| A4 | Wi-Fi provisioning result → BLE EE11 | Nonzero result reports failure plus reason |
| A5 | Factory response/cache | Stores diagnostic reply status and clears scratch buffer |
| A6 | Wait for settings writes, clear INIT record, reboot | Device lifecycle operation |
| A8 | 22-byte Wi-Fi identity/version cache | Copied through SDK cache setter |
| AA | Wi-Fi time response | Rearranges hour/minute/second/weekday into SDK clock |
| AE | Wi-Fi connection/binding status | Caches 0/1; BLE AAAB reports 1/2 |
| AB | Auxiliary forwarded result | BLE EE08 boolean response |

A H60B0-style CA keepalive is **not in this 13-entry registry**. Do not copy it
into an H6022 driver without evidence of an additional supported path.

`0100AD18` emits C1 full state, C2 `[origin_flag, brightness]`, or C3
`[origin_flag, R, G, B, K_H, K_L]`. Flag semantics are not fully named.

The Realtek's frame builder is `9B02AABC`. Its parser caps payloads at
1024 bytes. During initialization, `9B026210` requests controller identity
and sends Wi-Fi identity using builder `9B028DD8`. The A8 builder sends
36 zero-padded bytes, with two eight-byte hardware/software version strings
and six MAC bytes. The Freqchip copies the first 22 bytes.

The Realtek calls this flag `report_flag`. Its C1 parser (`9B029A18`) names
bytes 4/5 BE16 `pactType` and byte 6 `pactCode`; these names do not establish
their complete meanings. Its frame parser (`9B029C30`) consumes C0/C1/C2/C3
and clears the corresponding request wait flags. **82 and 86 share a wait
flag**, so serialize status and power requests. Outer63/64 carry controller
pass-through replies and clear the outer83 wait flag; inspect the inner reply
and state rather than treating transport completion as successful execution.

The Realtek's cloud path base64-decodes inner records and forwards them without
a segment-index conversion. `9B02B3AC` queues outer83 and `9B02B60C` sends
it immediately. Wait-flag helpers are `9B02AD94` and `9B02A900`. The
Realtek's incoming CA handler requests time. Its generic 400-byte outer99 multipart sender has no matching
entry in either H6022 controller outer registry; it is not a verified upload API.

## Inner commands and acknowledgements

An inner command is exactly 20 bytes: family, command, up to 17 data bytes,
zero padding through byte18, then XOR of bytes0..18 at byte19. `01006918`
constructs replies in this format. Outer83 feeds complete blocks through
`0100682C`; queued processing/reassembly is a separate layer.

The registered handler's data pointer starts after the family/command bytes.
Many setters acknowledge with one data byte: **00 success, 01 rejected**.
Some setters always acknowledge zero after queuing an operation. An ACK is not
proof of visible output, accepted settings or retained state: use state readback.

## Basic controls and segment commands

All prefixes below are inner bytes before padding/XOR/outer83 wrapping.
Manual selection handler: primary `010097DC`, secondary `01009BA4`.

| Inner prefix | Parameters / effect |
|---|---|
| `33 01 STATE` | Global power, same underlying setter as outer86 |
| `33 04 PERCENT` | Global brightness; use 0..100 |
| `33 05 04 ID_LO ID_HI` | Native scene selection, LE16 scene ID |
| `33 05 0A ID_LO ID_HI` | Select stored/current DIY tag, LE16; not upload data |
| `33 05 0D R G B K_H K_L` | Set every segment's RGB/CCT and select manual mode |
| `33 05 15 01 R G B K_H K_L 00 00 00 MASK_LO MASK_HI` | Change selected segments; reserved gap is required |
| `33 05 15 02 PERCENT MASK_LO MASK_HI` | Change selected segments' brightness |
| `33 05 15 03 B0 ... B14` | Set all 15 individual brightness bytes |
| `33 05 15 04 PAGE RGB0 RGB1 RGB2 RGB3` | Four RGB triplets per write page; pages1..4, final page uses only three colors |
| `33 05 13 MODE SENSITIVITY ...` | Music selection; mode-specific optional fields, see below |
| `33 05 16 TYPE_LO TYPE_HI SENSITIVITY` | Advanced music type; only accepted when current music engine is FF; FF sensitivity preserves old value |
| `33 41 02 VALUE` | Power-on policy: 0 restores saved power, 1 forces on, 2 forces off at initialization |
| `33 05 20 01` / `33 05 20 02` | Start / stop the uploaded breathing-training program |

Segment index is bit0..14; mask is LE16; all segments = `FF 7F`. Kelvin is BE16.
Manual validation accepts Kelvin0 (RGB) or2700..6500 and brightness0..100.
RGB `01 01 01` is normalized to zero. The global0D path also treats RGBFFFFFF as
6500K on boards that report white-channel support. Physical white output/range
still needs confirmation. Do not interpret segment brightness0 as a separate
section power switch. Geometry, first segment and wrap direction are unknown.

Base mode is a shared controller resource: scene1, DIY3, music4, manual5,
graffiti6, abstract scene7, cylinder11, breathing training32. A segment color write selects manual
ownership and can replace a scene/music effect. Driver/UI must account for this.
Paged RGB writes update settings each page but defer mode activation until the
last page. A partial upload is not an atomic, fully applied scene.

## State readback

C1 is built through `0100AA6C`, independently traced from H60B0. Payload starts
with a 13-byte base, then whole20-byte AA blocks.

| Base offset | Meaning |
|---|---|
| 0 | 0D, base header length |
| 1 | Origin/report flag, not yet named |
| 2 | Global power (with callback override path) |
| 3 | Global brightness |
| 4..6 | Advertised protocol identifiers02,02,01; retain as raw |
| 7 | Native base mode |
| 8..10 | First segment RGB, or zero for CCT |
| 11..12 | First segment BE16 Kelvin, or zero for RGB |

Included nested blocks: AA05 active selection; AA11 sleep; AA12 wake; AA23 four
scheduled timers; AA41 power-on behavior; AA30 additional seven-byte settings.
When base mode5 is active, AAA5 pages1..5 are also present.

**AAA5 uses three segments per page**, unlike the four-segment write command.
Data byte0 is a 1-based page; bytes1..12 are three `[brightness,R,G,B]` records.
No per-segment Kelvin is supplied by this block. Do not pretend it reports it.
There is no H60B0 AA42 section-power block here. AAA3 query currently returns a
placeholder, not the full DIY configuration.

AA05 data byte0 is the current manual/effect submode. Active builder `01007FFE`:

| Submode | Following data bytes |
|---|---|
| 04 / 0A | Data1..2 LE16 scene / DIY identifier |
| 0D, RGB | Data1..3 first-segment RGB |
| 0D, CCT | Data4..5 BE16 Kelvin; data6..8 cached first RGB |
| 13 | Data1 engine,2 sensitivity,3 style,4 explicit-background flag,5..7 background RGB |
| 15 | Data1 color-gradient flag; data2..3 BE16 first Kelvin when board supports white |
| 16 | Data1..2 LE16 advanced music type; data3 sensitivity |

The query buffer is zeroed before building; unfilled positions remain zero.
The gradient flag therefore **can** be read through AA05 in manual submode15,
although AAA3 itself is a placeholder. AA05 is not a substitute for AAA5 pages.

## Schedules, settings and clock

All offsets below are relative to the data following the inner family/command.
These setters commonly ACK zero even when a downstream validator rejects them.

| Command | Traced handler | Layout established |
|---|---|---|
| `33 09` | 01009B30 | Seven SDK time bytes: hour, minute, second, weekday in first four; data4=1 also requests Wi-Fi time |
| `33 11` | 01009A54 | Data0 enable bit0; data1 start brightness; data2 configured minutes; data3 remaining minutes; data4 custom-color enable; data5..7 RGB; data8..9 BE16 Kelvin |
| `33 12` | 0100991C | Data0 enable bit0; data1 final brightness; data2 hour; data3 minute; data4 repeat flags; data5 ramp minutes; data6 custom-color enable; data7..9 RGB; data10..11 BE16 Kelvin |
| `33 23` | 0100982C | Data0 timer index0..3; data1 bit7 enable/bit0 target power; data2 hour; data3 minute; data4 repetition byte |
| `AA 23 FF` | 0100848A | Returns all four slots: selectorFF then four `[flags, hour, minute, repeat]` records |
| `AA 41` | 01008330 | Returns selector02 plus stored power-on policy |
| `33 30` / `AA 30` | 01009776 / 01008422 | Seven-byte worry-free night configuration, detailed below |
| `33 76` | 010096D4 | Preview sleep/wake: selector0=sleep, other=wake; brightness, custom-color enable, R,G,B, BE16 Kelvin |
| `33 36` | 010097DC | Selector0/1/2 maps to internal power-mask bit1/2/4; data1 enables/disables it |
| `33 A3` | 0100966C | Data0 sets manual color-gradient enable; AAA3 does not read this flag back |

Sleep rendering fades from the configured start brightness to1 over data2×60000
milliseconds (`0100E044`). Its second callback decrements remaining minutes,
turns power off at zero, disables sleep and emits event17 (`0100DFC0`). Data3 is
runtime remaining time, not a second configured duration. AA11 returns14 bytes:
the ten fields above followed by four zeros. Sleep's validator accepts configured
minutes10..240 and start brightness10..100. Custom color is used only when its
enable flag and stored color/temperature are nonzero.

Wake starts the ramp **before** the configured clock time by data5 minutes,
including an hour/day wrap, provided the light is off and sleep is inactive
(`0100D660`). The target time ends the wake operation. AA12 returns16 bytes:
the12 fields above and four zeros; enable is reported FF when the internal
active/override bit is set. Timer execution is suppressed while sleep or wake is
active (`0100E510`).

Wake and timer repeat bytes use bit7 as the day-mask mode. With bit7 clear the
day mask is ignored (daily); `80` means one shot and is disabled when consumed;
otherwise bits0..6 select SDK weekday1..7. The calendar name of weekday1 has not
been established. The SDK stores all seven clock bytes (`01001A04`), but its
one-second incrementer (`01001960`) updates only hour/minute/second/weekday.
The clock getter has one caller, `0100E3DC`, which passes the record to six
registered timer consumers: presleep, sleep, awaken, preawaken, timing and
worry_free_night (registry01047F54..01047F84). Their clock-dependent branches
read only bytes0..3. Bytes4..6 have no scheduling meaning in these consumers;
byte4=1 separately requests Wi-Fi time in the command handler. OuterAA builds
the first four clock bytes and zeros the remaining three (`0100A8DC`). A new
controller can send zeros there for an ordinary clock update; do not label
them month/date/year or timezone.

Power-on policy is applied by `0100D180`: value1 sets saved power on, value2
clears it, other values leave saved power unchanged. This also updates the
internal three-bit power mask. The three mask bits in3336 have no established
physical section names and are not the15 manual segments.

### Motion / slap activation and worry-free night

The owner confirms that physical hard-slap activation, sometimes unreliable,
is this same `worry-free night` feature. The image labels its driver
`motion sensor`. Sensor identity should remain unspecified until
the package marking or an authoritative register map establishes the part.

`33 30` writes, and `AA 30` reads, seven bytes:

| Data | Meaning | Default |
|---|---|---|
| 0 | Enable | 0 |
| 1,2 | Start hour, minute | 23,0 |
| 3,4 | End hour, minute | 7,0 |
| 5 | Sensitivity0..100 | 70 |
| 6 | Brightness on activation0..100 | 20 |

The scheduled window includes its start and excludes its end, supports midnight
wrap, and does nothing when start=end (`010150C0`). A suppression flag set by
events0D/12 stops sensing until cleared through event12. The configuration is
persisted under `worry-free param`; dirty writes compare before saving.

Sensitivity maps to raw threshold
`T = 30 + 4 * floor((100 - sensitivity) / 5)`, for0..100. Higher sensitivity
therefore lowers the threshold. Values change only every5 points; default70
gives54, sensitivity100 gives30, sensitivity0 gives110. Out-of-range values use
50 in the runtime path; send only0..100. `01014D8C` writes register27=11 and
register28=T, and stores `floor(T/20)` for software filtering.

Driver reads use bus address argument4E, register01 must return13, and XYZ are
three12-bit values read from registers02..07. Initialization retries identity
three times, writes reset/configuration registers, and marks the sensor absent
on failure (`010149DC`). The bus helper's address convention has not been
established, so4E is not yet a claimed7-bit I²C address.

The enabled callback (`01014A94`) is scheduled with interval20, retains40 samples
per axis, mirrors negative12-bit readings, and reads interrupt register09. On an
interrupt it acknowledges register20=11, applies a100/300 tick quiet interval,
compares rolling averages to select an axis, and examines its peak/trough span.
It emits event14 when pulse width exceeds `floor(T/20)+1` samples **or** more
than7 samples deviate from the baseline by `floor(T/20)+50`. Thus the hardware
threshold alone does not determine whether a sharp slap is accepted. Every
interrupt refreshes the quiet timestamp, even if the software test rejects it.

The normal night consumer (`01015034`) requires sensing enabled, global power
off, and at least10000 ticks since a power-off event. It powers on at configured
brightness and emits event13. It does not toggle an already-on light off.
Assembly confirms that the event value is1. `0100AE2C` forwards event13 to
Wi-Fi as **outer4A with payload `01 00`**, giving a stock-controller activation
notification usable by ESPHome. Complete frame: `55 01 02 00 00 00 4A 01 00 A3`.
This reports accepted activation, not each raw accelerometer interrupt.
Factory mode1 also consumes event14 to cycle diagnostic outputs (`0101235E`).
Ordinary touch-button power toggling is a separate callback (`0100B070`). These
are separate code paths; the owner's identification of the slap feature agrees
with the normal night-activation consumer.

## Effects and uploads

The inventory script extracts 28 legacy/native scene entries, 12 DIY engines and
20 music engines from each image. Names are firmware labels, not verified app
labels. These registries do not establish the entire app scene catalog.

A3 registered subcommands:01/02 abstract scenes;03 graffiti;04 DIY;
08 auxiliary forwarding;41 music palette;42 advanced music;58 cylinder;
70 breathing training. The subcommand is the first **reassembled** byte, not
the fragment sequence byte. Formats below start after that subcommand.

### Fragment transport

Active reassembler `0100555C` independently confirms this format:

| Fragment | Bytes before XOR |
|---|---|
| First | `A3 00 01 N` + first15 logical bytes |
| Middle | `A3 SEQUENCE` + next17 logical bytes |
| Last | `A3 FF` + final17 logical bytes, padded with zeros |

Logical bytes are `[SUBCOMMAND, DATA...]`. N counts all fragments, including
first and last. A minimal upload uses two fragments. Middle sequence numbers
start1; the final FF stands in for N−1. The receiver checks each20-byte XOR,
ordered indices, and final fragment count. The first fragment's byte2 is ignored
by this branch; use01 as established for the shared transport. Reassembly uses
one shared buffer; serialize uploads and provisioning. Final padding is not a
length field; each command's own lengths/counts delimit its program.

Outer83 supplies these blocks to the same queue as BLE through `0100682C`.
Concatenated blocks are split at20-byte boundaries. An incomplete outer payload
does not become an accepted upload. Generic outer99 is still unsupported here.
There is a separate SDK A4 large-packet path with16-bit indices (`01005898`),
but no H6022 A4 inner family in its application dispatch; it is not a substitute
for A3. A1 provisioning uses its own start/data/end scheme with16-byte chunks.

### Staging versus activation

A303, A304, A301/02 and A358 store configuration and set a **pending renderer**
byte at RAM20004561. They do not themselves call the base-mode activation setter.
On the next `33 05 04 ID_LE16` or `33 05 0A TAG_LE16`, `01009BA4` consumes and
clears this pending byte, uses its five-entry callback table at0104171C, then
calls `0100B7BC` with the corresponding base6/3/7/11 (or4 for legacy music).
The ID/tag is still saved. Without a pending upload,04 selects an ordinary
registered native scene and0A selects ordinary DIY.

Therefore stage → check ACK → activate with the intended scene/DIY identifier
is the traced sequence for these recipes. Configuration setters mark data dirty
and may update an already-running matching renderer; this is separate from
selecting its base mode. Because some upload handlers set the pending byte before
validation, a failed upload can leave pending selection state; do not blindly
follow a failed ACK with a normal scene selection. A341/A342 only update music
configuration, without setting this pending byte: use the explicit330513/16
music-selection path. A370 has its own explicit330520 start/stop commands.

### Graffiti and ordinary DIY

`A3 03` (`01008F4C`) carries:
`effect, speed, background_brightness, background_RGB[3], group_count`, then
`[pixel_count, R,G,B, pixel_indices[pixel_count]]` per group. It builds a132-pixel
RGB buffer and stages renderer6. RGB010101 becomes zero. Use indices0..131; the
vendor parser's comparison also admits132, outside the physical pixel range.
Speed and background brightness are validated0..100 (`0100C2BC`).

`A3 04` (`01008DC0`) normally carries:
`engine, variant, speed, RGB_byte_count, RGB_triplets...`.
RGB_byte_count is bytes, not colors; the copied count is floor(bytes/3). Runtime
validation limits palette to10 colors and speed0..100. EngineFF appends a byte
count followed by `[engine, variant]` pairs (at most4). `0100C060` selects the
first pair; `0100BED8` passes variant as the callback's first byte and selects
the registry entry by engine. When a callback signals completion, the pair
index advances modulo pair count and its2048-byte scratch state is cleared.
Thus the second byte is an engine-specific variant, not another speed or a
duration. This stages renderer3.

| Engine | Variant handling in the active registered callback |
|---|---|
| 00 gradual | 1 selects the shared breath/gradual helper with flag1;0 initializes a uniform palette color;2 initializes spatial palette bands |
| 01 jump | 0 versus nonzero selects the shared helper's boolean mode |
| 02 blink | 0→mode0,1→mode1,other→mode2 |
| 03 marquee | 3→shared strip mode0,4→mode2,other→mode3 |
| 08 streaming | 9→shared strip mode0,other→mode1 |
| 0E mew | 0D→mode0,other→mode1 |
| 52 decorated | 0D→mode1,0E→mode0,39→modeF0,other→modeFF |
| 05 breath,0A chase,09 rianbow,0F flame,53 shimmer | Callback does not consume the variant byte |

These branch values are established by callbacks0101D794..0101DCC4 and
01022F28..01023102; the shared helpers determine their visual behavior.
Use firmware registry labels and raw variant values until app labels or optical
behavior are checked. Breath engine05 here is ordinary DIY breathing, separate
from training base32/A370.

Type04 instead translates legacy music IDs07→06,08→03,06→04; data2 becomes
sensitivity, data3 is RGB byte count, data4 onward is palette, and base4 is
staged. Other legacy IDs retain the cached engine. Do not treat that fallback
as a newly supported music engine.

### Cylinder graphics (A358)

`01008828` requires marker5A, caches a program in a520-byte configuration and
stages renderer11. Wire data is:
`5A, background_RGB[3], background_brightness, mix_flag, layer_count, layers...`.
The upload handler walks layers with `next = start + LE16(length) + 2` and
rejects a walked total ≥423. The renderer independently requires ≤3 layers and
program length≤512 (`01025D78`). Parser acceptance and renderer success are
separate checks; a successful upload ACK alone cannot establish valid output.

Each supported layer has this layout (offsets from its LE16 length prefix):

| Offset | Field |
|---|---|
| 0..1 | LE16 record length, excluding this prefix |
| 2 | Record kind; this renderer handles03 |
| 3..4 | LE16 group-block length L, including group-count byte |
| 5 | Number of pixel/color groups |
| 6 onward | `[count, R,G,B, positions[count]]` per group |
| 5+L onward | Eleven-byte animation trailer, below |

| Trailer offset | Meaning traced through renderer |
|---|---|
| 0 | Motion speed; zero prevents stepping |
| 1 | Brightness factor: `(min(value,100)*90)/100+10` |
| 2 | Motion direction, table below |
| 3 | Layer playback mode:0 parallel,1 sequential |
| 4 | Layer priority; parallel layers sort in descending order |
| 5..6 | LE16 sequential dwell time, compared with millisecond tick |
| 7 | Retained byte: copied to layer field5; not read by the traced renderer |
| 8 | Initial signed x offset |
| 9 | Initial signed y offset |
| 10 | Initial four-step phase counter, used by direction0 |

`01025830` steps direction1:y−1;2:y+1;3/9:x−1;4/10:x+1;
5:x−1,y−1;6:x+1,y−1;7:x−1,y+1;8:x+1,y+1.
Each axis wraps at its grid extent. Direction0 increments the phase modulo4
instead of moving coordinates; the later phases substitute background color.
These are software-axis names, not verified physical up/down/clockwise labels.

The main callback `0100CD24` (tail-calls the renderer) derives a step counter
interval from `(1180-11*speed)/20`, with extra smoothing/minimum handling for
direction0. This is a renderer-call count, not itself a millisecond duration.
Global mix_flag0 forces all layers parallel;1 forces sequential; other values
preserve per-layer playback modes and combine parallel layers with a sequential
subset. Equal-priority parallel overlaps can average colors.

The retained trailer7 byte lands at `20004EB5 + 24*layer`. Its initializer
(`01025D78`), animation stepper (`01025830`), pixel compositor (`01025918`),
parallel/sequential composers (`01025BF4` / `01025B48`) and main callback
(`0100CD24`) account for the layer execution path. None uses layer offset5
as a control. Preserve it when replaying an app program; it is not an identified
sensor, fade or direction setting. The whole520-byte configuration has explicit
save/load paths under `graf cylinder configs` (`0100CE54` / `0100CE94`), so a
copied-but-unused byte can still survive in stored configuration. This proves
save/load support, not that an immediate power cut after an ACK is safe.

For an uploaded position p in0..131, let `y=p//12` and `x=p%12`.
The RGB buffer index is `x*11 + (10-y)` (`01025918`). With animation enabled,
the renderer applies signed x/y offsets and wraps at12/11 before that transform.
This is a transposed grid with the11-element axis reversed, not proof of a
particular physical seam. Overlap can average existing/new RGB; background is
brightness-scaled and pure white has an additional65% renderer scale.

### Music palette and engine settings

Music setter13 accepts mode and sensitivity (0..100 validated downstream).
Modes03/04/06 use data4 as background mode: zero enables automatic background,
nonzero uses data5..7 RGB; mode03 additionally consumes data3 as its style field.
Sensitivity is data2. These offsets include the leading13 submode byte.

A341 data is `[engine, palette_count, RGB_triplets..., flags...]`. It explicitly
handles33,38,39,54,55,63,64,65. The cached engine is changed first; unsupported
IDs log an error but still reach the downstream setter with cached parameters.
Reply data is `[engine, status]`, status0 accepted/1 rejected.

| Engine | Trailing flag(s), from validator labels |
|---|---|
| 33 hopping2d | state |
| 38 rhythm2d | dynamic |
| 39 energy2d | dynamic |
| 54 spectrum2d | mult_color_flag |
| 55 brush2d | disperse_effect_flag |
| 63 separate2d | interval_flag, direction_flag |
| 64 ribbon2d | state, direction_flag |
| 65 meteor2d | direction_flag |

The common initialized structure is color count,30-byte palette, auto flag,
then flags. A341 sets auto=0. All these validators check palette count≤10
except energy2d's validator, which only checks structure size. Enforce≤10 on
the host for all engines. Their flag validators mostly log rather than reject
unknown enums, so do not invent tighter enum ranges without renderer evidence.
The registry points to **an operations table** `[init, parameter_check, render]`,
not a direct render callback; [the music operations table](#music-operations-tables) lists all 20.

### Advanced music (A342)

`01008908` decodes the following ordered fields into the FF engine structure.
LE16 lengths are bytes; RGB is3 bytes. `para_len` is logged rather than used as
a complete bounds check. Reply data is `[type, status]`.

```text
type, para_len_LE16, direction,
move_range_min_LE16, move_range_max_LE16,
fade_in_out, return_group_count,
[return_direction, return_position_LE16] × return_group_count,
spot_form, spot_brightness_min, spot_brightness_max,
spot_count_min, spot_count_max, segment_count,
spot_length_min, spot_length_max, spot_color_form,
palette_count, RGB[palette_count],
color_switch, color_switch_time, color_switch_speed, color_switch_order,
beat_brightness_min, beat_brightness_max,
action_speed_min, action_speed_max, speed_form,
background_color_form, [RGB if form==1], background_brightness,
eliminate, shift, accumulation_count, tail_level
```

Checks in `01015DC0`: type1..6, direction≤6, move min≥1 and max≥min;
return groups≤10 with direction≤6 and positions≤132; spot form≤5;
spot brightness0..100 with max≥min; count/length ranges ordered;
color form≤4, palette≤8; color-switch≤3, switch-speed1..5, order≤2;
beat brightness≤100; action-speed min1..5 and max nonzero;
speed/background forms≤2, background brightness≤100, tail-level≤5.
Additional type/direction checks restrict spots to132 pixels or the requested
segment count and restrict lengths to the corresponding segment capacity.
Some vendor checks are asymmetric; host validation should require ordered,
bounded speed ranges rather than copying omissions.

### Abstract scenes (A301 / A302)

Both commands use `010090FC` → `0100B260` → `0101AF08`, stage renderer7 and ACK
0 only when the priority gate and program check accept the upload.
A301's first data byte packs item-byte count in low4 bits, encoding form in
bits4..6, and an auxiliary flag in bit7. Form0 expands a set of5-byte base
records against a following set of item-byte-count parameter records; form1
stores successive `(5+item-byte-count)` records. Expansion produces10-byte
internal records. The validator limits expanded count to51.

A302 copies a512-byte area program, walks up to10 areas and requires each area's
`ic_choose_type`≤3. Helpers `01019422` / `01019472` locate variable records and
palettes before `01019588` / `01019E34` compile them. The following layout and
operational names come from their consumers, rather than app scene labels.

The reassembled data starts with an area count, then
`[length_u8, content[length]]` for each area. Offsets below are **within content**.
Let N=content[5], K=6+6*N and C=content[K+3].

| Content offset | Role |
|---|---|
| 0 high/low nibble | Number of partitions covered / starting partition |
| 1 | Pattern selector (`ic_choose_type`),0..3 |
| 2..3 | BE16 pattern parameter; interpreted differently by each pattern |
| 4 low/high nibble | Brightness mode / spatial interpolation curve |
| 5 | Number N of six-byte brightness-envelope records |
| 6..K−1 | N records `[high,low,shape,transition,high_hold,low_hold]` |
| K | Low nibble: palette mode; top two bits: palette progression direction in spatial modes |
| K+1 | Palette transition control |
| K+2 | Palette hold count |
| K+3 | Palette color count C |
| K+4 onward | C RGB triplets;010101 is translated to black |
| K+4+3*C | Three-byte pattern-motion descriptor |
| K+7+3*C | Three-byte whole-area motion descriptor |
| K+10+3*C | Compositing priority |
| K+11+3*C | Joint descriptor: kind,count, optional selector if count≠0, schedule byte |

The partition count/start are bounded against the working span and at most10
partitions; the renderer distributes remainder pixels symmetrically. This
partitioning is not the15-bit manual-segment mask. Joint kind1 renders selected
sections independently; other kinds combine their span before rendering. The
optional joint selector is copied into the descriptor, but no subsequent read
was found in `01019E34` or `0101AF7C`. Keep it raw rather than inventing a role.

Pattern0 fills the chosen span; pattern1 limits the colored span using the low
byte of the BE16 parameter; pattern2 chooses a random count between bounds from
the two parameter bytes, then chooses distinct random positions (`01019C28`,
at most25 positions); pattern3 repeats lit and unlit spans using
the high and low parameter bytes respectively. Pattern2 uses a persistent
position table; it is a scatter pattern, not a direct LED-coordinate list.

Brightness mode2 creates a spatial envelope (`01019680`); modes0/1/3 use the
uniform time-varying envelope (`0101A394`). Spatial curve0 is linear,1 quadratic,
2 cubic. Shape0/2 creates a one-way spatial ramp with0 reversed; shape1/3
mirrors the ramp, with1 reversing the halves. Uniform rendering starts at high
for shapes0/1 and low for2/3, then follows different high/low hold/transition
sequences. TransitionFF skips interpolation; values≤200 advance one intensity
step after a delay derived from200−value; values201..254 advance value−199
steps at a time. Holds and these delays are renderer counts, not seconds.

Palette mode0 uses a uniform color that changes through the palette
(`0101A794`); modes1/2 use spatial color bands and mode3 interpolates adjacent
colors (`0101A9DC`). Pattern-dependent parameters choose the band lengths.
Palette transition0 holds the current palette position; FF switches immediately.
Values1..245 gate interpolation with245−value;246..254 increase its step.
The top two bits of K choose forward versus reverse palette progression in
the spatial palette branch; bits4/5 have no identified consumer there.

Both motion descriptors are `[flags,step,gating]`: a nonzero high nibble enables
motion. For the **pattern** descriptor, low-nibble0/2 rotates,1/3 bounces,
4/6 enters/leaves through a blank span and5/7 bounces through that blank span;
2/3/6/7 also reverse the pixel buffer. Step is used as step+1, with a span-bound
check; gating advances position after a counter reaches255−gating. These
operations move a rendered strip before its final placement (`0101AF7C`).
For the **whole-area** descriptor, low-nibble0/2 selects opposite rotations
and1/3 their bounce variants, step+1 is the displacement and gating uses the
same counter threshold. These are strip operations, not physical cylinder-axis
labels.

Larger priority values win overlapping nonblack pixels. Equal-priority RGB
contributions add with saturation at255; they are not averaged in this engine.
PriorityFF additionally marks the area's moving span for an explicit final
overwrite. Schedule0 disables the area, FF runs continuously, and1..254 groups
areas into ordered time slots. Areas sharing a slot run together; the slot's
duration is the longest compiled brightness/motion cycle in that group
(`01019E34`). There is no app scene-name lookup in these bytes.

A301's expanded ten-byte record can also be named further: repeat count,
transition control, brightness, LE16 hold count, then five color/auxiliary bytes.
The renderer copies the last five plus brightness into its six-byte working
color record (`01019D64`). RepeatFF is inexhaustible; zero skips a record.
TransitionFF switches immediately; values<234 gate single-step interpolation
with233−value and234..254 use larger steps. The header's bit7 controls whether
global brightness participates in the output scaling, with a minimum20 in that
branch. The last two color/auxiliary bytes remain raw: this RGB path does not
establish a separate white-channel meaning for them.

Abstract scenes have their own persistence lifecycle: leaving the renderer
queues `01019D2C`, which compares the513-byte compiled program and writes
`abstr_effect` only when changed (`01019CC4` / `01019D00`). State4 reloads that
record on return; pending raw uploads are compiled through a separate state3
path. Thus a stored scene can outlive the upload, but upload ACK is not proof
of completed persistence. The offline [area decoder](freqchip/scenes.py)
checks variable-record boundaries and preserves unassigned bits. It does not
claim to emulate every optical combination or validate every renderer limit.

### Breathing training (A370 / 330520)

A370 configures up to4 phases (`0100814C`). Data offsets:

| Offset | Meaning |
|---|---|
| 0..1 | LE16 declared length |
| 2 | Global training brightness |
| 3..4 | LE16 rounds |
| 5 | Speed; zero is interpreted as10 by timing helpers |
| 6 | Auto-off inverse: zero enables auto-off |
| 7 | Phase-report enable (nonzero enables BLE phase reports) |
| 8 | Training type |
| 9 | Phase count1..4 |
| 10 onward | Length-prefixed phase records |

Each phase record is `[LE16 length, code, duration, field2, field3, color_count,
RGB_triplets..., optional_flag, optional_LE32]`. Its length excludes the prefix;
next record starts at prefix+2+length. Color storage is capped at8. The optional
five-byte suffix is consumed only when both record and declared lengths cover
it. Phase records occupy36 bytes in the runtime configuration: code/duration
at0/1, field2/field3 at2/3, palette count at4, RGB at5..28, suffix flag at29
and suffix LE32 at32. The upload normalizes the suffix flag to boolean.
`0101C658` reads only count and RGB; timing/phase selection (`0101C6D4`,
`0101C71E`, `0101CE92`) reads code/duration; `0101CC30` dispatches only on code
and uses those palettes and global settings. Field2/field3 and the optional
suffix do not drive these execution paths. Treat them as retained compatibility
fields for1.00.14, with no established optical effect. Apparent reads at2/3
in some decompilations refer to RGB fallback/output buffers, not those phase
fields; assembly argument tracking distinguishes them.

Timing helpers `0101C6D4` / `0101C71E` use phase duration in
`duration*10000/speed` milliseconds. They insert `3000/speed` milliseconds
between phases except a code3→code2 transition. Code1/2/3 have distinct renderer
branches: code1 blends two palette colors, ramps brightness10→100 and adds a
spatial reveal during its first200ms (`0101C998`); code2 fills with one color,
with an optional80..100 pulse for global types1/3 (`0101C9F4`); code3 runs a
spatial clearing/reveal branch (`0101CB20`). Naming these inhale/hold/exhale
would still be an app-label inference. The built-in default is type1, three
phases1/2/3 lasting4/7/8 at speed10, brightness50 and8 rounds (`0100B930`).
That initialization and setter are RAM-based; no breathing-configuration
flash save/load path was identified alongside the cylinder/abstract writers.

Start `33 05 20 01` saves previous base/submode and selects training base32.
Stop `33 05 20 02` marks a user stop and restores the saved mode, falling back
to manual5/15 when necessary. Completion restores the previous mode and, when
auto-off is enabled, powers off (`0101D0E6`).

BLE notifications are inner `EE 31`: subtype1 `[phase_code,next_code]`,
subtype2 `[total_seconds_LE16]`, subtype3 `[round_LE16]`, subtype4 no further
data (break). Builders `0100A6F8` / `0100A760` / `0100A7C4` / `0100A828`
require a connected BLE link and use BLE send `01006740`; they are **not proven
UART notifications**. Do not wait for them to complete a Wi-Fi transaction.

### Identity, queries, placeholders and diagnostics

This table completes the48-entry dispatch inventory alongside the controls,
schedules and uploads above. Payload offsets are data-relative.

| Command | Request / response behavior |
|---|---|
| 330E,33EE,AA00 | One zero response byte; no light operation |
| 330F,AA0E | Empty response payload, padded in ordinary inner framing |
| AA01 | Current power boolean, with optional board callback override |
| AA04 | Current global brightness |
| AA05 |17-byte active selection summary |
| AA06 | Seven ASCII software-version bytes:1.00.14 |
| AA07 02 | Selector + reversed8-byte SDK identifier |
| AA07 03 | Selector + hardware-version string |
| AA07 04 | Selector + seven software-version bytes |
| AA07 06 | Selector + six BLE MAC bytes |
| AA07 other | No reply |
| AA0F | Logical segment count15 |
| AA14 | Wi-Fi MAC in first6 of17 response bytes; missing cache requests Wi-Fi info and returns no reply |
| AA20 / AA21 | Wi-Fi hardware/software7-byte versions in17-byte reply; same cache-miss behavior |
| AA40 | Physical LED count, BE16=0084 (132) |
| AAA3 | One zero placeholder; not full gradient/DIY readback |
| AAA5 PAGE | Three manual segments per1-based page; see state section |
| AAAB | Cached Wi-Fi state0→1,1→2; unknown triggers outerCE request and defers reply |
| AAEF | Advertised protocol identifiers02,02,01, offsets13/14/15 hex in the board record |
| 33FF MODE | Set factory mode; mode4 also stores data1; queues factory runtime; always-zero ACK |
| AAFF | Factory mode query/diagnostic; selector08 adds aging flag; selector03 requests Wi-Fi diagnostic versions and may wait |
| A111 | Reassembled Wi-Fi provisioning record, forwarded to Wi-Fi MCU; keep credentials private |
| A308 | Auxiliary payload with BE16 length at data1..2 and bytes from data3; forwarded through outerCB, not a light effect |

AAFF selector03 includes a subselector and7 diagnostic version bytes when the
Wi-Fi response arrives. Its factory query path is not appropriate for periodic
light polling. A111 is lifecycle/provisioning, not needed for a replacement
ESPHome Wi-Fi controller.

A111 input layout (`0100914C`), for completeness: SSID length byte and SSID,
password length byte and password, then run_mode, time_offset, auxiliary byte,
another auxiliary byte, BE16 domain length, domain bytes, wifi_type. The Wi-Fi
outerC4 record rearranges the four fixed bytes into run_mode, first auxiliary,
time_offset, second auxiliary, then a **one-byte** domain length and domain.
The two auxiliary bytes are forwarded but have no firmware log label. The
handler's zero ACK precedes the eventual Wi-Fi result, reported via BLE EE11;
it does not mean credentials were accepted. No live credential values belong in
this public reference.

The forwarding boundary is the full meaning established **in the selected
Freqchip image**: neither auxiliary byte is decoded into a lighting control.
Do not expose them as ESPHome effect options. Naming their Wi-Fi-side semantics
requires a peer decoder trace; the running Realtek slot remains unconfirmed.

The AAEF/C1 identifier bytes are read from board-record offsets13/14/15 hex by
`0100FB68` / `0100FB80` / `0100FB98`. Their callers are the AAEF reply, C1
builder and BLE advertising setup/update (`010128F0` / `01012A0E`); they do not
select an LED renderer or geometry. Existing Realtek peer analysis names the
first pair as BE16 `pactType`=0202 and the last byte `pactCode`=01. Those names
establish protocol identity, not a decoded feature-bit mask. The132-pixel and
15-segment counts have separate board-record getters. Preserve the identifiers
in forwarded status instead of deriving lighting capabilities from their bits.

The generic offline codec intentionally does not encode music/DIY programs yet.

## OTA lifecycle evidence

The owner reports lighting effects freezing during app firmware updates.
Active `0101482C` handles OTA events: event4 logs `ota start` and invokes
runtime operation2; events6/7 log `ota had over` and invoke operation3 on the
the `OTA` runtime module. Event5 only logs current activity. These active event
numbers supersede the older primary-image numbers. The runtime gate can reject
ordinary color/effect updates while a higher-priority operation owns output.
This establishes explicit OTA lifecycle handling, not an independently identified
UART freeze command.

The suspension mechanism is traced: `010145AC` registers OTA's start/stop/render
callbacks as the no-op `01013C74`, with a1000ms render interval. The task map at
`01043FE8` gives OTA priority10, factory restore15 and DreamView slave20; ordinary
tasks default50. Lower numbers win. `010142D0` stops the previous task and saves
it for restoration when starting OTA. `010141F0` consequently runs the no-op OTA
renderer while the already-transmitted LED output remains displayed. This
explains the reported frozen effect without requiring an explicit light-freeze
UART command. OTA stop restores prior work through the runtime manager.

The BLE service has explicit `Can not send ble msg when ota` guards in the
active send paths (`01006740`, `0100695C`). The Freqchip contains its own update support. These
findings do not establish whether the owner's app update reached it directly
over BLE, was forwarded by the Realtek, or only updated the Wi-Fi processor.
Frozen effects alone cannot distinguish those routes. Further exports are in
the private active-image function exports.

## Trace boundaries and ESPHome implementation

All48 registered inner entries and all13 outer entries have been classified.
The20 music parameter-check operations have been followed, including the eight
2D option layouts. This is command coverage, not a claim that1850 exported
functions have all been semantically reconstructed. The follow-up field trace
now maps abstract-area structure, brightness/palette modes, strip motion,
compositing and slot scheduling, and identifies the cylinder/abstract save/load
lifecycle. Clock tail bytes have no scheduling consumer; the three board bytes
are advertised protocol identifiers. Cylinder trailer7, breathing phase2/3 and
suffix, abstract joint selector and palette bits4/5 are retained without a
control read in the described execution paths. Keep those raw when replaying
programs; absence of a consumer is not an invented app meaning.

Remaining semantic limits are the exact app labels, two A301 color/auxiliary
bytes, joint-selector intent, optical names for DIY variants and Wi-Fi provisioning
auxiliaries beyond their forwarding boundary. Physical seam/top, segment-mask
placement, optical timing and power-loss persistence timing need bench evidence.
The sensor's package/model and weekday1's calendar name remain unconfirmed.
The firmware establishes software coordinates and save/load support; it cannot
prove how a particular board was mounted or whether a write finished before a
power cut. These boundaries are narrower than the former untraced area-program
layout, and do not require repeating core app captures.

The [H6022 component](/Volumes/config/esphome/Components/govee/h6022_table_lamp/README.md)
on the configuration share implements the global light, native effect selects,
schedule/night profiles, diagnostics and recipe actions. It has a separate
H6022 transport/state profile, polls82 and parses C1/C2/C3 and inner replies.
Segment controls remain out of scope at the owner's request. Settings publish
readback; uploads serialize staging, terminal ACK and activation. The component
reference owns its complete native entity/action contract and test evidence.

The offline [codec](freqchip/codec.py) covers those basic writes, strict framing,
and AAA5 readback. [Extended helpers](freqchip/extended.py) cover upload
fragmentation, night settings, accepted-activation reports and cylinder indices
without device I/O. They are references for implementation,
not a hardware-tested ESPHome component. Packet parsing tests cover checksums,
truncation, the reserved mask gap, temperature bounds and all15 status slots.

The smallest useful later bench check is application-UART continuity/direction,
one status query, one global RGB/CCT change, then scene/music and night settings.
Use a passive capture of those changes and a restoration command. Extensive
scene-by-scene app captures are unnecessary for the statically established core;
geometry, active version, app labels and optical behavior still need evidence.

## Controller registries

The [inventory script](freqchip/analyze_controller.py) extracts the firmware
names, IDs and handlers from the secondary image (1.00.14). See the command
descriptions above for behavior and partially mapped fields.

### Main dispatch

| Family / command | Active handler |
|---|---|
| 33 01 | 0100A1C0 |
| 33 04 | 0100A160 |
| 33 05 | 01009BA4 |
| 33 09 | 01009B30 |
| 33 0E | 0100872E |
| 33 0F | 01008736 |
| 33 11 | 01009A54 |
| 33 12 | 0100991C |
| 33 23 | 0100982C |
| 33 36 | 010097DC |
| 33 30 | 01009776 |
| 33 76 | 010096D4 |
| 33 A3 | 0100966C |
| 33 EE | 01008704 |
| 33 FF | 01009634 |
| 33 41 | 010095F6 |
| AA 00 | 01008732 |
| AA 01 | 010086B4 |
| AA 04 | 010095C4 |
| AA 05 | 01008684 |
| AA 06 | 01009588 |
| AA 07 | 010094C8 |
| AA 0E | 01008760 |
| AA 0F | 01008652 |
| AA 11 | 010085D0 |
| AA 12 | 01008538 |
| AA 14 | 01009494 |
| AA 20 | 01009462 |
| AA 21 | 01009430 |
| AA 23 | 0100848A |
| AA 30 | 01008422 |
| AA 40 | 010088D0 |
| AA A3 | 010083EA |
| AA A5 | 01008366 |
| AA AB | 010093D4 |
| AA EF | 01009390 |
| AA FF | 010092D4 |
| AA 41 | 01008330 |
| A1 11 | 0100914C |
| A3 01 | 010090FC |
| A3 02 | 010090FC |
| A3 03 | 01008F4C |
| A3 04 | 01008DC0 |
| A3 08 | 01008D6C |
| A3 41 | 01008C7C |
| A3 42 | 01008908 |
| A3 58 | 01008828 |
| A3 70 | 0100814C |

### Legacy/native scene entries

Names below are active-image registry labels. Registry presence does not prove
that every ID is selected by the same wire command; see the command descriptions above.

| ID (hex) | Firmware name |
|---|---|
| 63 | whitelight |
| 27 | get_up |
| 26 | nightlight |
| 25 | illum |
| 24 | work |
| 23 | read |
| 22 | relax |
| 16 | rainbow |
| 15 | chase |
| 10 | energetic |
| 0F | snowflake |
| 0A | breath |
| 09 | candle |
| 08 | blink |
| 07 | romance |
| 05 | appointment |
| 04 | movie |
| 01 | sunset |
| 00 | sunrise |
| 03 | gradual |
| 2F | scene_starry_sky |
| 2E | scene_waves |
| 2D | scene_cheerful |
| 2C | scene_forest |
| 2B | scene_sea |
| 2A | scene_rainbow |
| 29 | scene_snow |
| 28 | scene_fire |

### DIY engines

Names below are active-image registry labels. Registry presence does not prove
that every ID is selected by the same wire command; see the command descriptions above.

| ID (hex) | Firmware name |
|---|---|
| 0A | chase |
| 08 | streaming |
| 03 | marquee |
| 02 | blink |
| 01 | jump |
| 00 | gradual |
| 05 | breath |
| 53 | shimmer |
| 52 | decorated |
| 0E | mew |
| 09 | rianbow |
| 0F | flame |

### Music engines

Names below are active-image registry labels. Registry presence does not prove
that every ID is selected by the same wire command; see the command descriptions above.

| ID (hex) | Firmware name |
|---|---|
| FF | ab_music |
| 37 | dayandnight |
| 35 | accumulate |
| 34 | paino_keys_common |
| 29 | dynamism |
| 32 | separate |
| 31 | bright |
| 30 | bloom |
| 06 | scroll |
| 04 | spectrum |
| 05 | energy |
| 03 | rhythm |
| 65 | meteor2d |
| 64 | ribbon2d |
| 33 | hopping2d |
| 55 | brush2d |
| 63 | separate2d |
| 54 | spectrum2d |
| 39 | energy2d |
| 38 | rhythm2d |

### Music operations tables

The fourth registry word points to three operations, **init / parameter check /
render**, rather than directly to an effect callback. This corrects the earlier
inventory field named `callback`; the analyzer now emits `ops_table` and
`operations`. All20 parameter-check functions were examined for palette counts,
structure sizes and labeled options. Lighting algorithms remain in the stock
controller and do not need to be reimplemented by ESPHome.

| ID | Name | Init | Check | Render |
|---|---|---|---|---|
| FF | ab_music | 01016178 | 01015DC0 | 01016CA0 |
| 37 | dayandnight | 01021094 | 01020B3C | 01022378 |
| 35 | accumulate | 01020B78 | 01020BC0 | 01021444 |
| 34 | paino_keys_common | 01020BFC | 01020C44 | 01021858 |
| 29 | dynamism | 01020C80 | 01020CC8 | 01021BB8 |
| 32 | separate | 01020D04 | 01020D4C | 01021130 |
| 31 | bright | 01020D88 | 01020DD0 | 01022174 |
| 30 | bloom | 01020E0C | 01020E54 | 010208FC |
| 06 | scroll | 01020E90 | 01020ED8 | 010206E8 |
| 04 | spectrum | 01020F14 | 01020F5C | 01020444 |
| 05 | energy | 01020F98 | 01020FE0 | 01020274 |
| 03 | rhythm | 0102100C | 01021058 | 01021F74 |
| 65 | meteor2d | 01026E60 | 01026A04 | 0102653A |
| 64 | ribbon2d | 01026A74 | 01026940 | 0102729C |
| 33 | hopping2d | 01026AB0 | 01026AEC | 01027E18 |
| 55 | brush2d | 01026B5C | 01026B98 | 01026F46 |
| 63 | separate2d | 01026C08 | 010268A8 | 0102756A |
| 54 | spectrum2d | 01026C44 | 01026C8C | 01027924 |
| 39 | energy2d | 01026CFC | 01026D44 | 010277A0 |
| 38 | rhythm2d | 01026DA4 | 01026DF0 | 01027C58 |
