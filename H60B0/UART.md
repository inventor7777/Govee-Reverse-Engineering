# H60B0 UART reference

Updated 2026-11-03. Device directory is H60B0 (formerly H6080).

Canonical complete map, formerly `freqchip/COMMANDS.md`. Payload offsets are
zero-based; command bytes are hexadecimal. Historical capture sections below
are retained, with current corrections stated explicitly.

Interface: PA14 TX/PA13 RX,115200 8N1; separate Realtek logger/download UART.
The PA13 board pad was labeled UART0 TXD; header names are not SoC truth.


This is the consolidated record of **every entry in the extracted main command registry**, plus additional commands identified outside that registry. It is not a claim that every command in the entire firmware has been discovered or decoded. Unknown entries are deliberately retained.

## Evidence and notation

- **Capture + traced**: matched stock-app UART captures and controller code. This does not mean an independently constructed packet has been tested.
- **Traced**: behavior established from controller code; no new physical command test.
- **Partial**: purpose/path identified, payload or behavior still incomplete.
- **Unknown**: registered handler found; purpose not established.
- All command bytes and addresses are hexadecimal. Percentages and counts are decimal unless prefixed `0x`. Handler addresses refer to the primary flash image.
- Firmware SHA256: `403d3613344f38d9f83c49063a222593e4328804df1e5984b6d8efc005c40cdf`.
- Sources: [inventory](private/freqchip/controller-inventory.json), [decompiled handlers](private/freqchip/ghidra/functions), and stock captures in the parent directory.

## Controller trace and captures

The 1 MiB backup is `private/freqchip/h60b0-fr8018hd-full-backup-20261102.bin`.
The primary image spans flash offsets `0x00000–0x68FFF`. The second image
starts at `0x69000`. Both use a virtual flash base of `0x01000000` and
RAM base of `0x20000000`. The command tables use the primary image.
See the [offline tools](freqchip/README.txt) for the Ghidra import and inventory.

Board record `01049954`, selected by `01013F18`, assigns ring slots 0–7 to
RGBIC channel 0, projector slot 8 to RGBIC channel 1 and the CCT downlight
to channel 2. `01014100` returns projector slot 8, `01014134` returns ring
count 8 and `01013FA0` returns nine RGBIC slots in total.

Capture `h60b0-20261102-164318.bin` records controller-to-Wi-Fi traffic:
four C1 reports and four 63 replies. The preceding capture at 16:30:20
did not decode. For recipe uploads, capture the Wi-Fi-to-controller line.

## Framing

Outer UART frame: `55 01 LEN_LE32 CMD PAYLOAD SUM8`, at 115200 8N1. `SUM8` is the sum of preceding bytes modulo 256. Inner commands are padded to 19 bytes, then append their XOR as byte 20.

For `A3` rows below, the second byte denotes the **first reassembled logical payload byte**, not the fragment sequence byte. See fragmentation below.

The parser at `010051D8` abandons incomplete payloads after roughly two seconds.
`01007758` splits outer83 payloads into 20-byte blocks. `010064EA` checks
inner XOR and reassembles A3.

## Outer commands and responses

| Command | Direction | Meaning / payload | Evidence |
|---|---|---|---|
| `81` | Wi-Fi → controller | Device-information request; response `C0` | Traced |
| `82` | Wi-Fi → controller | Full status request, empty payload; complete frame `55 01 00 00 00 00 82 D8` | Capture + traced |
| `83` | Wi-Fi → controller | One or more 20-byte inner commands | Capture + traced |
| `86` | Wi-Fi → controller | Overall power, one state byte | Traced |
| `87` | Wi-Fi → controller | Global brightness, one percentage byte | Capture + traced |
| `88` | Wi-Fi → controller | Global RGB plus big-endian Kelvin | Traced |
| `63` | Controller → Wi-Fi | Nested command acknowledgements | Capture + traced |
| `C0` | Controller → Wi-Fi | Fixed60-byte identity:UUID,SKU,SW/HW strings; offsets below | Traced |
| `C1` | Controller → Wi-Fi | Full state: 13-byte base plus nested `AA` blocks | Capture + traced |
| `C2` | Controller → Wi-Fi | Global brightness report | Traced |
| `C3` | Controller → Wi-Fi | Global color report | Traced |
| `CA` | Controller → Wi-Fi | Keepalive | Capture + traced |

## Main registered inner commands

| Command | Purpose | Payload / remaining questions | Evidence | Handler |
|---|---|---|---|---|
| `33 01` | Overall power | State byte; 00 off, 01 on | Traced | [`0100F00C`](private/freqchip/ghidra/functions/0100f00c.c) |
| `33 04` | Global brightness | One percent byte; clamps above99 to100 | Traced | [`0100EFAC`](private/freqchip/ghidra/functions/0100efac.c) |
| `33 05` | Global scene / DIY / music / manual selection | See subcommands below | Capture + traced | [`0100E9CC`](private/freqchip/ghidra/functions/0100e9cc.c) |
| `33 09` | Set controller time | HOUR MINUTE SECOND WEEKDAY META_FLAG META0 META1; local clock, metadata meaning pending | Partial | [`0100E93C`](private/freqchip/ghidra/functions/0100e93c.c) |
| `33 0E` | Zero-result stub | Returns one zero byte | Traced | [`0100CE76`](private/freqchip/ghidra/functions/0100ce76.c) |
| `33 0F` | Empty-result stub | Returns an empty result | Traced | [`0100CE7E`](private/freqchip/ghidra/functions/0100ce7e.c) |
| `33 11` | Immediate sleep countdown settings | ENABLE START_BRIGHTNESS FADE_MIN REMAINING_MIN USE_COLOR RGB KELVIN_BE16 | Capture + traced; field roles resolved in schedule trace below | [`0100E860`](private/freqchip/ghidra/functions/0100e860.c) |
| `33 12` | Scheduled wake settings | ENABLE FINAL_BRIGHTNESS HOUR MINUTE REPEAT DURATION USE_COLOR RGB KELVIN_BE16 | Capture + traced; use-color flag resolved below | [`0100E728`](private/freqchip/ghidra/functions/0100e728.c) |
| `33 23` | Configure four timer slots | SLOT FLAGS HOUR MINUTE REPEAT; flag bit7 enable, bit0 ON/OFF action; repeat80 one-shot,80|weekday mask recurring | Capture + traced | [`0100E638`](private/freqchip/ghidra/functions/0100e638.c) |
| `33 30` | Section power | SECTION STATE; 01 projector, 02 ring, 03 downlight; STATE 00/01 | Capture + traced | [`0100E5B4`](private/freqchip/ghidra/functions/0100e5b4.c) |
| `33 76` | Sleep/wake preview | Selector0 sleep,nonzero wake; brightness,use-color,RGB,KelvinBE16 | Traced | [`0100E510`](private/freqchip/ghidra/functions/0100e510.c) |
| `33 A3` | Manual color-gradient enable | First byte stored as manual gradient flag; app label not captured | Traced | [`0100E4A8`](private/freqchip/ghidra/functions/0100e4a8.c) |
| `33 EE` | Zero-result stub | Returns one zero byte | Traced | [`0100CE4C`](private/freqchip/ghidra/functions/0100ce4c.c) |
| `33 FF` | Factory/service operation control | Factory effects and production-test paths; not ordinary light control | Traced; service subcommands partial | [`0100E46E`](private/freqchip/ghidra/functions/0100e46e.c) |
| `33 41` | Power restoration configuration | 02 VALUE; 00 restore, 01 on, 02 off | Capture + traced | [`0100E430`](private/freqchip/ghidra/functions/0100e430.c) |
| `AA 00` | Zero-result stub | Returns one zero byte; no actuator behavior | Traced | [`0100CE7A`](private/freqchip/ghidra/functions/0100ce7a.c) |
| `AA 01` | Overall power query | Includes linked-device power callback if registered | Traced | [`0100CFAC`](private/freqchip/ghidra/functions/0100cfac.c) |
| `AA 04` | Global brightness query | One percent byte | Traced | [`0100CFFC`](private/freqchip/ghidra/functions/0100cffc.c) |
| `AA 05` | Read current native mode/settings | Scene / DIY / music / manual, depending on base mode | Traced | [`0100CE1C`](private/freqchip/ghidra/functions/0100ce1c.c) |
| `AA 06` | Firmware version string | ASCII `1.00.12` in this image | Traced | [`0100E3F4`](private/freqchip/ghidra/functions/0100e3f4.c) |
| `AA 07` | Selected identity query | Selectors2 UUID,3 hardware,4 firmware,6 BLE MAC | Traced | [`0100E334`](private/freqchip/ghidra/functions/0100e334.c) |
| `AA 0E` | Empty-result stub | Returns an empty result | Traced | [`0100CEA8`](private/freqchip/ghidra/functions/0100cea8.c) |
| `AA 0F` | RGBIC slot count | 9 on H60B0; distinct from physical LED count | Traced | [`0100CDEA`](private/freqchip/ghidra/functions/0100cdea.c) |
| `AA 11` | Read sleep countdown settings | See status-building handler | Traced | [`0100CD68`](private/freqchip/ghidra/functions/0100cd68.c) |
| `AA 12` | Read scheduled wake settings | See status-building handler | Traced | [`0100CCD0`](private/freqchip/ghidra/functions/0100ccd0.c) |
| `AA 14` | Wi-Fi MAC query | Queries cached Realtek identity; requests missing data via outerC8 | Traced | [`0100D02E`](private/freqchip/ghidra/functions/0100d02e.c) |
| `AA 20` | Wi-Fi hardware version query | Cached ASCII Wi-Fi hardware version | Traced | [`0100D4C0`](private/freqchip/ghidra/functions/0100d4c0.c) |
| `AA 21` | Wi-Fi software version query | Cached ASCII Wi-Fi software version | Traced | [`0100D060`](private/freqchip/ghidra/functions/0100d060.c) |
| `AA 23` | Read four timers | Full field semantics pending | Partial | [`0100CC22`](private/freqchip/ghidra/functions/0100cc22.c) |
| `AA 40` | Physical LED count query | Big-endian16-bit count; not segment count | Traced | [`0100D768`](private/freqchip/ghidra/functions/0100d768.c) |
| `AA A3` | DIY-related query placeholder | This handler does not return complete uploaded DIY settings | Traced | [`0100CBEA`](private/freqchip/ghidra/functions/0100cbea.c) |
| `AA A5` | Read RGBIC slots | 1-based page; up to four brightness,R,G,B entries | Traced | [`0100CB68`](private/freqchip/ghidra/functions/0100cb68.c) |
| `AA AB` | Wi-Fi readiness query | Cached Wi-Fi status; requests unknown status via outerCE | Traced | [`0100E2D8`](private/freqchip/ghidra/functions/0100e2d8.c) |
| `AA EF` | Board capability descriptor | Three model-config bytes; individual trait labels unassigned | Partial | [`0100E294`](private/freqchip/ghidra/functions/0100e294.c) |
| `AA FF` | Factory/production status query | Operation state plus supported test-status selectors | Traced; service subcommands partial | [`0100E234`](private/freqchip/ghidra/functions/0100e234.c) |
| `AA 41` | Read power restoration setting | Subtype 02 and restoration value | Traced | [`0100CB32`](private/freqchip/ghidra/functions/0100cb32.c) |
| `AA 42` | Read section power and manual settings | Power byte: global `80`, projector `40`, ring `20`, downlight `10`; then projector Kelvin, motor speed, downlight Kelvin/brightness | Capture + traced | [`0100CAA0`](private/freqchip/ghidra/functions/0100caa0.c) |
| `A1 11` | Wi-Fi provisioning transfer | SSID,password,mode,offset,domain,wifi type; forwards outerC4 | Traced | [`0100E0AC`](private/freqchip/ghidra/functions/0100e0ac.c) |
| `A3 01` | Abstract scene upload | Reassembled logical payload; structure not fully mapped | Partial | [`0100DFD4`](private/freqchip/ghidra/functions/0100dfd4.c) |
| `A3 02` | Abstract scene upload | Same handler as A3 01; variant semantics pending | Partial | [`0100DFD4`](private/freqchip/ghidra/functions/0100dfd4.c) |
| `A3 0A` | Abstract scene upload | Same handler as A3 01; variant semantics pending | Partial | [`0100DFD4`](private/freqchip/ghidra/functions/0100dfd4.c) |
| `A3 5A` | Mixed scene upload | Primary layered RGB program + secondary motor/palette program; [field trace](private/scene-interpreter-trace.txt) | Structure decoded; rendering partial | [`0100E024`](private/freqchip/ghidra/functions/0100e024.c) |
| `A3 03` | Graffiti upload | Structure not fully mapped | Partial | [`0100DE44`](private/freqchip/ghidra/functions/0100de44.c) |
| `A3 08` | Service base-URL transfer | Forwards outerCB; stock Wi-Fi updates service URL | Traced | [`0100DDF0`](private/freqchip/ghidra/functions/0100ddf0.c) |
| `A3 41` | Music palette/configuration upload | MODE COUNT RGB-triplets plus mode-specific fields | Capture + traced | [`0100DB14`](private/freqchip/ghidra/functions/0100db14.c) |
| `A3 42` | Advanced parameterized music upload | Structure not fully mapped | Partial | [`0100D7A0`](private/freqchip/ghidra/functions/0100d7a0.c) |
| `A3 58` | DIY effect upload | TYPE + type-specific body; see below | Capture + traced | [`0100D4F4`](private/freqchip/ghidra/functions/0100d4f4.c) |
| `AC 03` | Aggregated capability/status query | Seven default selectors plus requested extras; variable-length response | Traced; raw capability labels partial | [`0100F6E8`](private/freqchip/ghidra/functions/0100f6e8.c) |

## Subcommands of `33 05`

| Prefix / payload | Meaning | Evidence |
|---|---|---|
| `33 05 04 ID_LO ID_HI` | Select native scene by little-endian ID | Traced |
| `33 05 0A ID_LO ID_HI` | Activate previously uploaded DIY configuration with separate tag ID | Capture + traced |
| `33 05 13 MODE SENSITIVITY` | Select music mode and sensitivity, 0–100 | Capture + traced |
| `33 05 16 …` | Special music update path gated on music mode `FF`; full fields pending | Partial |
| `33 05 2C …` | Manual section configuration; layouts below | Capture + traced |

Handler: [`0100E9CC`](private/freqchip/ghidra/functions/0100e9cc.c). These commands select a **global** base mode: scene `01`, DIY `03`, music `04`, manual `05`. A manual edit can leave the active effect.

## Manual section configuration

Every row starts with `33 05 2C`. `K_H K_L` is big-endian Kelvin; `MASK_LO MASK_HI` is a little-endian segment mask.

| Remaining bytes | Meaning | Evidence / caveat |
|---|---|---|
| `01 01 R G B K_H K_L` | Projector RGB/CCT | Capture + traced |
| `01 02 PERCENT` | Projector brightness | Capture + traced |
| `01 03 SPEED` | Projector motor speed | Capture + traced; motor setter clamps above 100 |
| `02 01 R G B K_H K_L MASK_LO MASK_HI` | Ring segment RGB/CCT | Whole-ring captured; mask layout traced |
| `02 02 PERCENT MASK_LO MASK_HI` | Ring segment brightness | Whole-ring captured; mask layout traced |
| `03 01 K_H K_L` | Downlight CCT only | Capture + traced; minimum 2700 K in handler |
| `03 02 PERCENT` | Downlight brightness | Capture + traced |
| `03 03 K_H K_L` | Downlight exclusive mode | Capture + traced: forces brightness 100, enables downlight, disables ring/projector |
| `04/05 01 R G B K_H K_L MASK_LO MASK_HI` | Combined RGBIC color/CCT | Traced; global slots 0–8 |
| `04/05 02 B0 … B8` | Nine individual RGBIC brightness values | Traced |
| `04/05 03 PAGE RGB0 RGB1 RGB2 RGB3` | Paged RGB updates; page starts at 1 | Traced; final page completes update |
| `04/05 04 PERCENT MASK_LO MASK_HI` | Combined masked brightness | Traced |

Ring occupies slots/bits 0–7; projector slot/bit 8. Downlight has its own CCT channel. `04` also updates RGBIC section power; `05` preserves section power. Native section-power interlocks remain in force. Physical segment order is unverified.

## Additional module commands outside the main registry

| Command | Meaning | Evidence / remaining questions | Handler |
|---|---|---|---|
| `AA 72` | Preset counts: color count, scene count | Capture + traced | `010124C8` |
| `AA 73` | Paged color presets: four TYPE+3-byte entries | Capture + traced; TYPE 0 RGB, 1 BE16 Kelvin + padding | `010124C8` |
| `AA 74` | Paged scene presets: four LE16 ID + two auxiliary bytes | Capture + traced; auxiliary meaning pending | `010124C8` |
| `33 77` | Delete scene preset by LE16 ID | Captured Leisure deletion `11 00` + traced | `010124C8` |
| `33 78` | Replace order using COUNT then existing LE16 scene IDs | Capture + traced; maximum six | `010124C8` |
| `A3 0B` | Upload favorites/presets; type 1 scene, type 2 colors | Partial; limits seen: 6 scenes, 8 colors | `010124C8` |

## A3 fragmentation and decoded uploads

| Fragment | Bytes before XOR |
|---|---|
| First | `A3 00 xx N` + 15 logical bytes; capture uses `xx=01`, ignored by this reassembler |
| Middle | `A3 SEQUENCE` + 17 logical bytes; sequence starts at 1 |
| Last | `A3 FF` + 17 logical bytes |

`N` counts all fragments. Concatenate first bytes `[4:19]`, then later `[2:19]`. Each fragment retains its own XOR. Logical trailing padding is not an independent length field.

| Logical payload | Meaning | Evidence |
|---|---|---|
| `58 TYPE SUBMODE SPEED COUNT RGB…` | Ordinary standalone DIY configuration | Traced; not a universal layout for every type |
| `58 0D TYPE LENGTH BODY TYPE LENGTH BODY` | Advanced DIY (firmware Combination) | Sea captured + traced |
| `41 83 COUNT RGB…` | Stippling palette | Capture + traced |
| `41 33 COUNT RGB… BG_R BG_G BG_B REL_BRIGHTNESS` | Hopping palette/background/relative brightness | Capture + traced |

For ordinary Combination tracks, body is `SUBMODE SPEED COUNT RGB…`; first track additionally ends with motor direction and speed. First track maps to projector, second to ring. Twilight (`08`) has a different two-palette layout.

Sea uses Gradual on the projector (speed 89, motor direction 1, motor
speed 15) and Colorful on the ring (speed 100), both with green/blue/cyan.
Both tracks use submode 0. Combination renderer `0101FDF8` selects the
track using channel XOR 1. Motor directions 1 and 2 map to hardware values
0 and 1. Direction 3 alternates every five seconds. Activation
`33 05 0A 62 00` sets the separate LE16 tag 98. The upload begins with
family byte `58`.

## Registered effect IDs

These are firmware registry names, not necessarily app labels or the complete modern scene catalog. Presence in a registry is not a physical test.

### DIY

| ID (hex) | Firmware name | App mapping / notes |
|---|---|---|
| `01` | `gradual` | Sea projector track |
| `02` | `breath` |  |
| `03` | `flash` |  |
| `04` | `rainbow` |  |
| `05` | `colorwall` |  |
| `06` | `flow` |  |
| `07` | `alternate` |  |
| `08` | `twilight` | Two palettes; ordinary encoder does not apply |
| `09` | `spread` |  |
| `0A` | `colorful` | Sea ring track |
| `0B` | `blink` |  |
| `0C` | `jump` |  |
| `0D` | `combination` | Two-track Combination; Sea captured |

### Music

| ID (hex) | Firmware name | App mapping / notes |
|---|---|---|
| `30` | `bloom` | Bloom — app cycle + checksum-valid upload; activation independently confirmed for Hopping/Stippling |
| `31` | `bright` | Shiny — app cycle + checksum-valid upload; activation independently confirmed for Hopping/Stippling |
| `33` | `dynamism` | Hopping — app cycle + checksum-valid upload; activation independently confirmed for Hopping/Stippling |
| `51` | `liuying` | Luminous — app cycle + checksum-valid upload; activation independently confirmed for Hopping/Stippling |
| `53` | `separate` | Flowing Light — app cycle + checksum-valid upload; activation independently confirmed for Hopping/Stippling |
| `72` | `rhythm` | Rhythm — app cycle + checksum-valid upload; activation independently confirmed for Hopping/Stippling |
| `82` | `combiation` | Combined tracks; incomplete layout |
| `83` | `paniting_effect` | Stippling — app cycle + checksum-valid upload; activation independently confirmed for Hopping/Stippling |
| `FF` | `ab_music` | Advanced parameterized music; incomplete layout |

### Legacy scenes

| ID (hex) | Firmware name | App mapping / notes |
|---|---|---|
| `01` | `gradual` |  |
| `02` | `breath` |  |
| `03` | `rainbow` |  |
| `04` | `flash` |  |
| `05` | `colorwall` |  |
| `06` | `flow` |  |
| `07` | `alternate` |  |
| `08` | `twilight` |  |
| `09` | `spread` |  |
| `0A` | `colorful` |  |
| `0B` | `relax` |  |
| `0C` | `read` |  |
| `0D` | `work` |  |
| `0E` | `illumination` |  |
| `0F` | `morning` |  |
| `10` | `night` |  |
| `11` | `leisure` |  |
| `12` | `colorful_cloud` |  |
| `13` | `moonlight` |  |
| `14` | `bluesky` |  |
| `15` | `moon` |  |
| `16` | `fog` |  |
| `63` | `white` |  |

## Status fields useful for a component

| Report / field | Meaning | Evidence |
|---|---|---|
| `C1` base byte 2 | Overall power | Traced |
| `C1` base byte 3 | Global brightness | Traced |
| `C1` base byte 7 | Global native base mode | Traced |
| `C1` base bytes 8–10 / 11–12 | Projector RGB / BE16 Kelvin | Traced |
| `AA 42` data byte 0 | Bits `80` overall on, `40` projector, `20` ring, `10` downlight (corrected by live ring toggle) | Capture + traced |
| `AA 42` subsequent data | Projector BE16 Kelvin, motor speed, downlight BE16 Kelvin, downlight brightness | Capture + traced |
| `AA A5` pages | Up to four brightness,R,G,B entries; three pages for nine slots | Traced; emitted in manual base 5 |

## Remaining scope

Core manual, music options exposed in the app, Sleep/Wake, timers, identity and clock synchronization are mapped. Scene/DIY structural formats are decoded in the later sections; obscure fields and untested combinations retain explicit limits. Segment order is accepted as inferred and persistence testing is out of scope per owner. Later sections supersede historical capture-era unknowns. No new lamp commands were sent to produce this reference.

## Ring segment capture — 2026-11-02 13:19

Source: [capture evidence](private/segments-protocol.txt), [decoded packets](private/segments-20261102-decoded.json). The serial log contains extensive corruption; complete packets below pass inner XOR, while partial rows are not promoted to validated frames.

| App action | Decoded command fields | Evidence |
|---|---|---|
| All ring segments red | Red/all-segment fragments visible | Partial; whole packet damaged |
| Segment 1 blue | `33 05 2C 02 01 00 00 FF 00 00 01 00` | Complete base64 packet, valid XOR; mask bit 0 |
| Segment 2 green | Mask `02 00`, green byte and checksum tails consistent | Partial; agrees with firmware bit 1 |
| Segment 3 dimmer | `33 05 2C 02 02 15 04 00` | Complete base64 packet, valid XOR; 21%, mask bit 2 |
| Segment 3 further dimmer | Mask `04 00`, checksum tails consistent with 1% | Partial; final value tentative |

The first three app segment labels match `1 << (segment - 1)`; segments 4–8 and physical orientation remain untested.

## App music-mode cycle — 2026-11-02 13:22

[Capture evidence](private/music-cycle-protocol.txt) and [decoded packets](private/music-cycle-20261102-decoded.json). All seven IDs have intact XOR-valid music-upload first fragments. Activation packets also survive for six; Stippling activation was established in the earlier dedicated capture.

| App mode | ID (hex) | Firmware registry name |
|---|---|---|
| Hopping | `33` | `dynamism` |
| Stippling | `83` | `paniting_effect` |
| Flowing Light | `53` | `separate` |
| Luminous | `51` | `liuying` |
| Bloom | `30` | `bloom` |
| Rhythm | `72` | `rhythm` |
| Shiny | `31` | `bright` |

Actual capture starts Stippling then Hopping, reversing the first two in the owner's stated order; their identities are already independently confirmed. Remaining sequence matches. Sensitivity remains 67%. Engines `82`/`FF` were not selected; they should not be presented as extra app modes based on this capture.

## Bloom Dynamic / Calm — 2026-11-02 13:25

[Capture evidence](private/bloom-protocol.txt), [decoded packets](private/bloom-20261102-decoded.json). Four distinct configurations survive with both fragment XORs valid.

| Logical upload | Meaning | Evidence |
|---|---|---|
| `41 30 COUNT RGB… 00` | Bloom, Dynamic | Byte captured; owner corrected app label |
| `41 30 COUNT RGB… 01` | Bloom, Calm | Byte captured; owner corrected app label |

Style is the byte **immediately after COUNT RGB triplets**. Raw style sequence is 1 → 0 → 1 → 1 with purple removed; owner subsequently confirmed Calm → Dynamic → Calm → remove purple, correcting their initial reversed labels. Color count 7 → 7 → 7 → 6. Purple is `8B00FF`. Sensitivity stays 67%; activation remains `33 05 13 30 43`. Do not interpret the extra byte as brightness or generalize its meaning to other modes without evidence.

## Rhythm Calm / Dynamic — 2026-11-02 13:27

[Capture evidence](private/rhythm-protocol.txt), [decoded packets](private/rhythm-20261102-decoded.json). Owner sequence Calm → Dynamic → Calm → remove purple corresponds to style bytes 1 → 0 → 1 → 1, with both fragment XORs valid at each step.

| Logical upload | Meaning | Evidence |
|---|---|---|
| `41 72 COUNT RGB… 00` | Rhythm, Dynamic | Capture matched |
| `41 72 COUNT RGB… 01` | Rhythm, Calm | Capture matched |

Purple removal deletes `8B00FF`, changing count 7 to 6 and preserving Calm. Style immediately follows the palette. **Correction:** the owner explicitly confirmed Bloom uses the same polarity; initial reversed Bloom labels are superseded.

## Shiny Calm / Dynamic — 2026-11-02 13:29

[Capture evidence](private/shiny-protocol.txt), [decoded packets](private/shiny-20261102-decoded.json). All four distinct uploads have complete XOR-valid fragments.

| Logical upload | Meaning | Evidence |
|---|---|---|
| `41 31 COUNT RGB… 00` | Shiny, Dynamic | Capture matched |
| `41 31 COUNT RGB… 01` | Shiny, Calm | Capture matched |

Calm → Dynamic → Calm → remove purple produces style bytes 1 → 0 → 1 → 1 and palette counts 7 → 7 → 7 → 6. Removed color `8B00FF`. Same polarity as Rhythm and Bloom (owner corrected the original Bloom labels).

## Starry Sky / Meteor scenes — 2026-11-02 15:14

[Capture evidence](private/scenes-protocol.txt), [fragments and payload differences](private/scenes-20261102-decoded.json).

| Operation | Command / format | Evidence |
|---|---|---|
| Starry Sky | `33 05 04 FD 35`, scene ID `35FD` | Activation XOR valid; preceding 10-fragment `A3 5A` upload incomplete |
| Meteor | `33 05 04 FE 35`, scene ID `35FE` | Activation XOR valid; preceding 13-fragment initial upload missing fragment 1 |
| Meteor Fast | Upload modified `A3 5A` recipe, then same `35FE` activation | All 13 fragments recovered and XOR valid |
| Meteor new palette | Upload modified `A3 5A` recipe, then same `35FE` activation | All 13 fragments recovered and XOR valid |

`5A LENGTH_BE16 FIRST_PROGRAM SECOND_PROGRAM` is confirmed by handler `0100E024`. Meteor uses first-program length 159; secondary program starts at logical offset 162 (including family byte). Fast changes multiple fields, including four secondary fields from 65 to 85. Palette edit changes the first program while preserving the entire secondary program. Detailed field semantics remain partial; offsets are specific to this Meteor recipe. These IDs identify captured app scenes, not proof of factory availability without an upload.

## Effect Presets menu and deletion — 2026-11-02 15:23 / 15:25

[Capture evidence](private/preset-deletions-protocol.txt), [decoded packets](private/preset-deletions-20261102-decoded.json).

| Operation | Command / response fields | Evidence |
|---|---|---|
| Query preset counts | `AA 72` → `AA 72 COLOR_COUNT SCENE_COUNT` | Captures + handler |
| Query color page | `AA 73 PAGE`; four TYPE+3-byte entries | TYPE `00` RGB; `01` Kelvin BE16 plus padding |
| Query scene page | `AA 74 PAGE`; four ID_LE16+2 auxiliary-byte entries | Auxiliary field still unnamed |
| Delete Leisure preset | `33 77 11 00` | Valid XOR; preset count subsequently 6 → 5 |
| Update scene order | `33 78 05 03 00 0D 36 27 36 FD 35 09 36` | Valid XOR; five remaining IDs |
| Replace entire color preset list | A3 logical `0B 02 COUNT [TYPE DATA0 DATA1 DATA2]…` | Complete two-fragment captured upload + handler |

The color deletion removes **5400 K**, replacing six entries with 2700, 3400, 4000, 4900, 6500 K. This changes controller-resident presets; removing a compiled scene's preset entry does not remove its rendering implementation. Power-cycle persistence was not tested.

## Add Meteor to Effect Presets — 2026-11-02 15:28

[Capture evidence](private/meteor-preset-add-protocol.txt), [complete upload](private/meteor-preset-add-20261102-decoded.json). All 13 fragments have valid XOR.

| Logical field | Value | Meaning |
|---|---|---|
| Family / subtype | `0B 01` | Add scene preset |
| Scene ID LE16 | `FE 35` | Meteor `35FE` |
| Auxiliary LE16 | `00 00` | Meaning pending |
| Recipe family | `5A` | Mixed scene |
| Recipe length LE16 | `D0 00` | 208 bytes |
| Recipe | 208 bytes | Exactly matches prior Fast + edited-palette Meteor recipe, excluding its family byte and padding |

Then `33 78 06 03 00 0D 36 27 36 FD 35 09 36 FE 35` orders six presets, Meteor last. Both add and order operations have success ACKs. This captures full uploaded-scene addition; built-in-only addition and power-cycle retention remain untested.

## Add built-in Leisure preset — 2026-11-02 15:30

[Capture evidence](private/leisure-preset-add-protocol.txt), [decoded fragments](private/leisure-preset-add-20261102-decoded.json).

| Logical upload | Meaning | Evidence |
|---|---|---|
| `0B 01 11 00 00 00 FF 00 00` | Add Leisure ID `0011`, auxiliary `0000`, built-in sentinel `FF`, zero recipe length | Both fragments XOR-valid; success ACK |

Unlike Meteor's `5A` + 208-byte recipe, Leisure uses a reference to compiled effect code and uploads no recipe. The app then sends `33 78` with six ordered IDs, Leisure last. This verifies built-in-only addition; power-cycle persistence remains untested. Pre-add query lists five scenes without Meteor, so this capture does not imply more than six slots.

## Scheduled OFF timer and enable toggle — 2026-11-02 15:34

[Capture evidence](private/timer-protocol.txt), [decoded commands](private/timer-20261102-decoded.json).

| Prefix before padding/XOR | Meaning |
|---|---|
| `33 23 00 80 01 00 8F` | Slot 0, enabled, turn OFF at 01:00, repeat field `8F` |
| `33 23 00 00 01 00 8F` | Same timer disabled |
| `33 23 00 80 01 00 8F` | Same timer enabled again |

All three inner packets are complete and XOR-valid. Setter `0100E638` confirms slot, flags, hour, minute, repeat layout. FLAGS bit7 enables; bit0 selects OFF (`0`) or ON (`1`). Repeat-day mapping remains unconfirmed. Query `AA 23 SLOT` reads one slot; `AA 23 FF` reads all four. Actual timer firing and power-cycle retention not tested.

## Timer ON/OFF action and weekday selection — 2026-11-02 15:35

[Capture evidence](private/timer-action-protocol.txt), [decoded packets](private/timer-action-20261102-decoded.json).

| Command prefix | Meaning | Evidence |
|---|---|---|
| `33 23 00 81 01 00 8F` | Slot 0, enabled, turn ON at 01:00 | Complete XOR-valid packet |
| `33 23 00 80 01 00 8F` | Slot 0, enabled, turn OFF at 01:00 | Complete XOR-valid packet |

Action is FLAGS bit0; enable is bit7. Owner confirms `8F` corresponds to Monday–Thursday for both timer captures. It sets low bits 0–3 and bit7; Monday-first ordering and a high-bit recurring flag are plausible but not independently established. Individual weekday mapping and no-repeat encoding still need evidence.

## Timer Monday-only / Sunday-only — 2026-11-02 15:37

[Evidence](private/timer-weekdays-protocol.txt), [decoded commands](private/timer-weekdays-20261102-decoded.json). Both commands pass inner XOR.

| Command prefix | App selection | Confirmed weekday bit |
|---|---|---|
| `33 23 00 80 01 00 81` | Monday only | `01`, bit 0 |
| `33 23 00 80 01 00 C0` | Sunday only | `40`, bit 6 |

Together with Monday–Thursday `8F`, this supports Monday-first bits 0–6. Intermediate-day ordering is inferred, not individually captured. Repeat byte bit7 (`80`) remains set in every weekday test; the later no-repeat capture below establishes `80` with no days selected. Its precise high-bit role remains unverified.

## Timer no-repeat — 2026-11-02 15:39

[Evidence](private/timer-no-repeat-protocol.txt), [decoded command](private/timer-no-repeat-20261102-decoded.json).

| App selection | Repeat byte | Captured weekday mask |
|---|---|---|
| No repeat | `80` | `00` |
| Monday only | `81` | `01` |
| Sunday only | `C0` | `40` |
| Monday–Thursday | `8F` | `0F` |

No-repeat command is `33 23 00 80 01 00 80`; complete packet passes XOR and receives success ACK. **Correction:** repeat-byte bit7 is not itself a weekly-repeat flag: it remains set for no-repeat. Its exact role is still untraced; preserve `80` in commands matching these captures. Weekday flags occupy the low seven bits. Actual firing/auto-clear behavior remains untested.

## Wake-up schedule — 2026-11-02 15:41

[Capture evidence](private/wake-protocol.txt), [decoded command](private/wake-20261102-decoded.json). Inner XOR **and full outer checksum** valid; success ACK.

| Command field (after `33 12`) | Captured value | Meaning |
|---|---|---|
| Enable | `01` | Enabled (bit0) |
| Final brightness | `64` | 100% |
| Hour / minute | `06 00` | Completion time 06:00; app shows ramp starting 05:50 |
| Repeat | `81` | Monday only |
| Duration | `0A` | 10 minutes |
| Use custom color | `01` | Select supplied color; resolved in later renderer trace |
| RGB | `FF 00 00` | Red |
| Kelvin BE16 | `00 00` | Zero in this RGB capture |

Full prefix: `33 12 01 64 06 00 81 0A 01 FF 00 00 00 00`. Setter `0100E728` confirms field assignments and final-brightness terminology. Owner confirms app shows a 05:50 ramp start for completion at 06:00 with duration 10 minutes. Actual timed execution, participation of individual light sections and power-cycle retention remain untested.

## Sleeping countdown — 2026-11-02 15:43

[Evidence](private/sleep-protocol.txt), [decoded command](private/sleep-20261102-decoded.json). Owner confirms immediate start; full inner packet XOR valid and success ACK.

| Field after `33 11` | Value | Meaning |
|---|---|---|
| Enable | `01` | Enabled |
| Starting brightness | `1E` | 30%; firmware explicitly calls this start brightness |
| Fade duration / remaining minutes | `0F 0F` | Fade lasts15 minutes; independent shutdown countdown starts at15 |
| Use custom color | `01` | Nonzero selects supplied color instead of default orange (subject to RGB guard) |
| RGB | `00 00 FF` | Blue |
| Kelvin BE16 | `00 00` | Zero in this RGB capture |

Prefix: `33 11 01 1E 0F 0F 01 00 00 FF 00 00`. Setter `0100E860` and apply function `0101178C` start the routine immediately when enabled and powered. This is a countdown, with no scheduled clock time or weekday mask. Fade completion and cancellation were not tested.

## Saved “White” profile — 2026-11-02 15:45

[Evidence](private/white-profile-protocol.txt), [decoded commands](private/white-profile-20261102-decoded.json). Incoming MQTT sends global brightness 100%, followed by `ptReal` containing **11 ordinary commands**, forwarded in one `83` UART batch (220-byte payload). No profile ID or dedicated profile activation appears in this batch.

| Order | Command prefix | Meaning |
|---|---|---|
| Before batch | Outer `87 64` | Global brightness 100% |
| 1 | `33 30 03 01` | Downlight ON |
| 2 | `33 30 02 01` | Ring ON |
| 3 | `33 30 01 00` | Projector OFF |
| 4 | `33 05 2C 01 03 32` | Projector motor speed 50 |
| 5 | `33 05 2C 03 01 0E 74` | Downlight 3700 K |
| 6 | `33 05 2C 03 02 64` | Downlight brightness 100% |
| 7–8 | `33 05 2C 05 03 PAGE` | Pages 1–2: all eight ring slots RGB `FF CE 92` |
| 9 | `33 05 2C 05 03 03` | Page 3: projector slot RGB `FF 8D 0B` |
| 10 | `33 05 2C 05 02 64…` | All nine RGBIC slot brightnesses 100% |
| 11 | `33 05 2C 01 01 FF AE 54 0A 8C` | Projector RGB `FF AE 54`, CCT 2700 K |

All 11 inner commands recovered as intact XOR-valid packets from repeated copies. The global-brightness outer frame is checksum-valid; the full 220-byte outer batch is text-corrupted and cannot independently pass checksum validation. Target `05` preserves section power; stored projector settings do not mean it was enabled. The final projector setter supersedes its earlier paged RGB value.

This supports **cloud-delivered manual-setting recipes**, distinct from A3 scene/DIY uploads. It does not distinguish app-side expansion from server-side expansion or prove where profiles are stored. Physical final state and offline profile application remain untested.

## Sleeping and schedule internals — resolved by controller trace

[Detailed field map and evidence](private/sleep-schedules-trace.txt). These are offline code findings, not live tests.

- Sleeping byte4 is **fade duration**, byte5 is **remaining shutdown minutes**, byte6 is **use custom color**. The renderer fades from configured brightness to1%; a separate countdown powers the lamp off at zero. `AA11` returns the changing remaining field. With custom color disabled, the renderer uses default orange `FF3200`. A nonzero RGB triplet is also required for its custom-color branch, even when Kelvin is supplied.
- To cancel, retain valid settings and clear enable. This posts the native stop event; the stop callback does not directly switch overall power off. Physical outcome remains untested.
- Timer repeat `80` is **one-shot**. `80|weekday_mask` selects recurring days, Monday bit0 through Sunday bit6; `FF` means daily. A repeat byte with bit7 clear ignores weekdays and remains daily in this firmware, so it is not an alternate one-shot encoding.
- One-shot enable is cleared at the matching time. Ordinary timers are skipped while Sleeping is enabled or the wake effect is active; a one-shot is consumed even if blocked.
- Wake starts duration minutes before its configured completion time, provided the lamp is off and Sleeping is disabled. Its code handles a one-hour borrow and hour00→23 wrap; it does not justify arbitrary multi-hour ramps or adjusted weekday semantics across midnight.
- Clock command: `33 09 HOUR MINUTE SECOND WEEKDAY META_FLAG META0 META1`. Weekday1–7 is Monday–Sunday. Controller ticks local time itself; no calendar date or timezone is used in this schedule path. `META_FLAG=1` additionally echoes `META0 META1` in outer `C7`; their purpose is unresolved.

Current scope: music complete for app-exposed options; remaining ring segment order accepted as inferred; persistence testing deferred by owner; DIY and scenes last.

## Wake-up: one hour / daily / custom-color flag — 2026-11-02 16:02

[Evidence and H5106 clock comparison](private/wake-hour-protocol.txt), [decoded command](private/wake-hour-20261102-decoded.json). Full inner XOR passes; outer text is corrupted.

Command: `33 12 01 33 06 00 00 3C 01 00 00 FF 00 00` plus padding/XOR.

| Field | Value | Meaning |
|---|---|---|
| Enable | `01` | Enabled |
| Final brightness | `33` | 51% |
| Completion time | `06 00` | 06:00 |
| Repeat | `00` | Every day, without weekday filtering |
| Ramp duration | `3C` | 60 minutes; calculated start05:00 |
| Use custom color | `01` | Supplied blue rather than default warm color |
| RGB / Kelvin | `00 00 FF / 00 00` | Blue |

**Daily encoding clarification:** `00` is now app-captured daily behavior, not merely an inferred legacy path. `80` remains one-shot; `80|weekday_mask` is recurring selected weekdays; `FF` also matches every day. Renderer `01011EB0` proves Wake-up byte8 selects supplied color, with the same nonzero-RGB guard as Sleeping. Default wake color is `FF AE 54`. It ramps from1% to the configured final brightness. The app only offers whole hours in this mode, but the wire stores minutes (`3C`=60).

H5106 time synchronization is a different protocol: outer `AA` sends `SEC MIN HOUR DAY MONTH YEAR_LE16 WEEKDAY`, then outer `23` sends epoch plus timezone offset. H60B0 inner `33 09` uses `HOUR MIN SEC WEEKDAY META_FLAG META0 META1`. Both use Monday=1..Sunday=7, but the payloads are not interchangeable. H60B0's optional metadata remains unidentified.

## Identity and clock completion / remaining capture list — 2026-11-02

[Detailed trace and command classification](private/identity-clock-completion.txt), [stock Wi-Fi consumer evidence](private/identity-clock-consumer-trace.txt). All findings here are offline.

**C0:** send empty outer `81`; response `C0` has60 payload bytes. Fixed ASCII fields: UUID offset0,width20; SKU offset20,width8; controller software offset28,width8; controller hardware offset36,width24. Software is `1.00.12` in this image. UUID is eight identity bytes formatted as16 hex digits, not the six-byte Wi-Fi MAC. Bound strings to their fields.

**Clock correction:** H60B0 also accepts the same outer `AA` eight-byte calendar payload as H5106: `SEC MIN HOUR DAY MONTH YEAR_LE16 WEEKDAY`. Its handler uses only time and weekday. H5106's separate outer `23` epoch/offset packet is not registered here. Controller get-time request `C6` is answered by stock Wi-Fi with outer `AA`.

The alternate inner command is fully labeled: `33 09 HOUR MIN SEC WEEKDAY SET_TIMEZONE OFFSET_HOURS OFFSET_MINUTES`. If `SET_TIMEZONE=1`, controller emits `C7` with the two offset bytes. Stock Wi-Fi interprets each as signed8-bit, computes `hours*60+minutes`, and saves the timezone offset. These bytes are no longer unknown. ESPHome can supply local time through outer `AA` and manage timezone itself.

The formerly unknown main handlers have been classified above. Most are duplicate getters, provisioning/service forwarding, factory tests, or model capability queries. Raw capability trait names and factory subcommand internals are not all labeled; this is not a claim that every byte of every service packet has been decoded.

**Capture queue, excluding DIYs:**

1. A clean reapplication of **Starry Sky**, if a complete replay recipe is wanted; the first capture lost three fragments. Meteor recipes are already complete.
2. If visible in the app, a **gradient/transition switch** off→on→off capture to attach its app label to `33 A3`. No hunt required if the app has no such option.
3. If visible, one explicit **Sleep/Wake Preview** action to attach its app trigger to `33 76`. Normal Sleep/Wake schedules are already mapped.

No further captures required for identity, clock, ordinary timers or known manual/music controls. Full editable-scene grammar remains offline decoding work beyond replay, not something solved by repeatedly capturing the same known settings. DIYs remain last. No persistence/segment-verification test requests.

### Starry Sky capture completed — 2026-11-02 16:15

The new capture and the earlier15:14 capture together recover all10 Starry Sky
fragments. Every shared sequence matches; no bytes were guessed or repaired.
The complete logical5A recipe has a129-byte primary program and its secondary
program starts at logical offset132. See [complete capture evidence](private/starry-sky-20261102-decoded.json).
This supersedes the missing-Starry-Sky capture item above.

Owner reports no Sleep/Wake Preview control in the app. Leave33 76 as a traced
service/preview command for optional later manual testing; no app capture needed.
33 A3 is confirmed as a manual-color gradient flag, but whether its visible effect
is spatial blending or temporal smoothing is not yet established. App label also
remains uncorrelated; do not describe it as a confirmed transition control.

### Color bar application — 2026-11-02 16:19

Capture161937 advertises four app commands: three manual combined RGBIC color
pages (`33 05 2C 05 03`, page indexes1/2/3), then segment brightness
(`33 05 2C 05 02`). The brightness block survives XOR validation and sets
all nine slots to100%. Color-page text is damaged and is not a complete validated
recipe. No explicit `33 A3` gradient toggle is observed. This changes segment
colors; it does not demonstrate changing the gradient setting. Existing renderer
interpolation remains unverified. [Evidence](private/color-bar-20261102-decoded.json).

### Universe scene catalogue — clean direct UART, 2026-11-02 16:46

Owner selected all17 Universe scenes in screenshot order. All3416 bytes form17
valid outer83 frames; every inner block XOR validates and every A3 upload
reassembles completely. Each frame uploads one logical5A recipe followed by
its33 05 04 scene-ID activation. No missing or repaired bytes. Starry Sky is
byte-identical to the earlier reconstructed recipe, independently confirming it.

| Scene | ID | Fragments | Primary program bytes |
|---|---|---:|---:|
| Starry Sky | `0x35FD` | 10 | 129 |
| Meteor | `0x35FE` | 13 | 159 |
| Milky Way | `0x35FF` | 9 | 110 |
| Space Walk | `0x3600` | 10 | 113 |
| Cosmic Echoes | `0x3601` | 7 | 88 |
| Interstellar Voyage | `0x3602` | 15 | 155 |
| Vast Cosmos | `0x3603` | 11 | 133 |
| Mercury | `0x3604` | 7 | 78 |
| Earth | `0x3605` | 9 | 102 |
| Mars | `0x3606` | 7 | 74 |
| Jupiter | `0x3607` | 10 | 103 |
| Saturn | `0x3608` | 9 | 110 |
| Uranus | `0x3609` | 8 | 84 |
| Venus | `0x3E04` | 4 | 39 |
| Neptune | `0x3E05` | 10 | 114 |
| Earth B | `0x3E06` | 4 | 42 |
| Nebula | `0x3E07` | 4 | 45 |

[Full recipes, source SHA256, offsets and original command blocks](private/universe-scenes-20261102-decoded.json).
Original raw file archived under captures/h60b0-20261102-164628.bin.
Names follow the owner's screenshot/capture order; the wire carries numeric IDs.
These are complete captured recipes for replay, not proof that all scene-script
fields have been decoded or that stored native IDs can reproduce these without
their uploaded recipes. Custom app settings can affect a scene's captured recipe.

### Earth scene speed — 2026-11-02 16:49

Clean capture of Normal/Fast/Slow/Normal for Earth (`0x3605`). Four complete
recipes, unchanged ID and lengths. RestoredNormal exactly matches firstNormal
and the Universe catalogue. App changes five primary-program positions and the
same speed field in each of three secondary records, rather than one global byte.

| Logical offset | Normal | Fast | Slow |
|---:|---:|---:|---:|
| 14 | 201 | 204 | 198 |
| 20 | 201 | 204 | 198 |
| 52 | 201 | 204 | 198 |
| 64 | 204 | 209 | 204 |
| 84 | 204 | 206 | 201 |
| 112 | 40 | 60 | 20 |
| 123 | 40 | 60 | 20 |
| 134 | 40 | 60 | 20 |

Secondary speed is20/40/60 for Earth Slow/Normal/Fast. Meteor used65/85 for
Normal/Fast, so absolute values depend on the recipe. Primary values also need
updating; a universal speed transform is not yet decoded. All three exact Earth
variants are retained for replay. [Trace](private/earth-speed-protocol.txt),
[raw frames and byte differences](private/earth-speed-20261102-decoded.json).

### iMazing app-data inspection — 2026-11-02

Export contains46 cached scene catalogues, with base64 recipes and structured
`speedInfo.sceneSpeedAdjustable`/`config` per-page color/brightness speed arrays
and defaults. Useful schema clues for coordinated edits, but no standard H60B0
catalogue or its exact StarrySky/Earth IDs13821/13829 found in those records.
Do not substitute other-model recipes. Recovered H60B0 saved DIY models Sea and
Deep Night with Stars, including effect strings; storage differs from wire format.
No app executable present. [Inspection](private/app-data/INSPECTION.txt),
[speed schema examples](private/app-data/speed-schema-examples.json).

### Fresh iMazing export comparison — 2026-11-02

Second export contains53 changed files and202 changed preference values.
H60B0 now appears in the speed-supported SKU list and has a refreshed
`ComponentRequestInfo_6_1_12` request record, but no scene catalogue/recipes.
The46 legacy catalogues are unchanged. Both ZIPs contain zero Library/Caches
files; absence of modern definitions may reflect excluded cache data or RAM
storage, not failure to open scene categories. [Comparison](private/app-data-fresh/INSPECTION.txt).

### Scene interpreter decoded structurally — 2026-11-02

`analyze_controller.decode_scene()` now parses all 17 Universe recipes into
primary layers, brightness keyframes, RGB palettes, movement controls, targets/
synchronization and secondary records. Length boundaries account for every byte.
Unknown semantics remain explicitly raw;20 offline tests pass.

Earth's speed edits are now classified: logical14/20/52/84 are brightness ramp
codes;64 is spatial movement;112/123/134 are motor-speed percentages.
Brightness uses variable delay below/equal200, variable level-step above200,
and255 for instant. Movement has a separate lookup and counter period. Color
transitions use another encoding; there is no universal speed byte.

[Detailed field map and firmware references](private/scene-interpreter-trace.txt),
[all17 decoded scenes and Earth variants](private/scene-programs-decoded.json).
Secondary motor and palette behavior is now traced: direction/reversal interval,
0–100 motor speed, brightness, five palette effects and step duration. The field
previously labelled possible Kelvin is a duration in 100 ms units;0/1 holds the
step indefinitely. White-channel palette sentinels are decoded separately from
primary RGB. Space Walk reverses every5 seconds; Interstellar Voyage every10.
Pixel-level composition and app preset indexing remain partial. No physical
commands were sent during this trace.


### Offline encoder + live edited-scene test — 2026-11-02

`scene_codec.py` now rebuilds decoded scenes, edits a selected primary palette,
brightness endpoints or motion code, and edits secondary motor speed/palette.
All17 Universe uploads and four Earth variants reconstruct byte-for-byte,
including the complete UART83 envelope. All28 helper tests pass.

The CLI emits a JSON bundle with decoded fields, logical bytes, full UART frame,
and a LAN `ptReal` message. It does not send anything. [Usage](freqchip/README.txt).

Verified on the stock lamp:Earth layer0 RGB `005FFF` -> `FF0000`, no other recipe
bytes changed. Sent over the stock LAN API; full edited UART frame appeared
exactly on the Wi-Fi->controller tap. Eight seconds later original Earth was
sent and also matched exactly. Owner confirmed visible red -> blue, flawlessly.
No adapter TX connection was needed. No controller ACK was captured on that
one-direction tap. [Live result](private/scene-editor-earth-red-live.json),
[validation summary](private/scene-editor-validation.json).
Other edited controls are offline-tested; their physical behavior was not tested
in this pass. Recipe flash persistence and exact app preset indexing remain open.


### Natural scene capture — 2026-11-02 18:46:30

Archived all 3904 bytes;28 valid outer frames,184 valid inner checksums,
no discarded bytes. Owner order maps to24 scenes:22 uploaded recipes and
two built-in activations. All26 recipe uploads decode and re-encode, including
the complete UART frame, byte-for-byte. Dusk and Desert each repeat three times
with identical recipe bytes; these are duplicates, not additional named scenes.

| Scene | ID (hex) | Activation | Layers |
|---|---|---|---|
| Forest | 360A | Recipe upload + ID | 2 |
| Ocean | 360B | Recipe upload + ID | 3 |
| Sunset Glow | 360C | Recipe upload + ID | 2 |
| Aurora | 360D | Recipe upload + ID | 1 |
| Rainbow | 0003 | Built-in ID only | — |
| Cornfield | 360E | Recipe upload + ID | 2 |
| Glacier | 360F | Recipe upload + ID | 2 |
| Bonfire | 3610 | Recipe upload + ID | 4 |
| Stream | 3611 | Recipe upload + ID | 3 |
| Cherry blossoms | 3612 | Recipe upload + ID | 3 |
| Waterfall | 3613 | Recipe upload + ID | 2 |
| Firefly | 3614 | Recipe upload + ID | 2 |
| Snowing | 3615 | Recipe upload + ID | 3 |
| Moonlight | 0015 | Built-in ID only | — |
| Dusk | 3E08 | Recipe upload + ID | 1 |
| Desert | 3E09 | Recipe upload + ID | 1 |
| Star | 3E0A | Recipe upload + ID | 2 |
| Water Drop | 3E0B | Recipe upload + ID | 2 |
| Sunset | 3E0C | Recipe upload + ID | 1 |
| Sunrise | 3E0D | Recipe upload + ID | 1 |
| Aurora A | 3E0E | Recipe upload + ID | 1 |
| Aurora B | 3E0F | Recipe upload + ID | 1 |
| Aurora C | 3E10 | Recipe upload + ID | 1 |
| Sunny | 3E11 | Recipe upload + ID | 1 |

[Full recipes, decoded fields and original frames](private/natural-scenes-20261102-decoded.json).
Raw capture: `captures/h60b0-20261102-184630.bin` (under H60B0/private).
Rainbow ID0003 and Moonlight ID0015 require no A3 recipe in this capture.
Their renderer internals have not been analyzed here. Name mapping follows
the owner’s supplied sequence; no physical replay was performed.
The offline editor CLI still defaults to the Universe catalogue; Natural
recipes can use the existing Python decode/edit/encode functions.
Regression suite:29 tests passed, including every Natural recipe/frame round-trip.


### Festival scene capture — 2026-11-02 18:51:02

All24 named scenes are complete uploaded family5A recipes. All4252 bytes parse:
24 outer checksums and 203 inner checksums valid, no discarded bytes.
Every logical recipe and complete UART frame rebuilds byte-for-byte with the
existing decoder/encoder; no format changes needed. Names follow owner order.

| Scene | ID (hex) | Primary layers | Secondary records |
|---|---|---|---|
| Classic Christmas | 84F8 | 2 | 2 |
| New Years | 3616 | 3 | 3 |
| Christmas | 3617 | 2 | 2 |
| Candy Cane | 3618 | 2 | 2 |
| Christmas Bell | 3619 | 3 | 3 |
| Halloween | 361A | 2 | 2 |
| Graveyard | 361B | 1 | 1 |
| Easter | 361C | 1 | 1 |
| Thanksgiving | 361D | 1 | 1 |
| Carnival | 361E | 5 | 5 |
| Valentine's Day | 361F | 3 | 3 |
| Father's Day | 3620 | 2 | 2 |
| Mother's Day | 3621 | 2 | 2 |
| Saint Patrick's Day | 3622 | 3 | 3 |
| Birthday | 3623 | 4 | 4 |
| Family Day | 3624 | 1 | 1 |
| Party | 3625 | 4 | 4 |
| Dance Party | 3626 | 3 | 3 |
| Candlelight | 3627 | 2 | 2 |
| Ghost | 3E12 | 1 | 1 |
| Christmas B | 3E13 | 1 | 1 |
| Halloween B | 3E14 | 1 | 1 |
| Heartbeat | 3E15 | 1 | 1 |
| Mother's Hug | 3F33 | 1 | 1 |

[Full recipes and decoded fields](private/festival-scenes-20261102-decoded.json).
Raw capture: `captures/h60b0-20261102-185102.bin` (under H60B0/private).
Classic Christmas uses ID84F8; Mother’s Hug uses ID3F33. These are valid
noncontiguous scene IDs, not inferred offsets in a sequential registry.
Carnival reaches five primary layers and five secondary records.
No physical replay performed. The offline editor CLI still defaults to
Universe; these records can use the existing Python scene functions.


### Emotion scene capture — 2026-11-02 18:53:25

All1460 bytes parse:10 outer checksums and 69 inner checksums valid,
no discarded bytes. All uploaded recipes decode and rebuild with the existing
codec, including complete UART frames, byte-for-byte. Names follow owner order.

| Scene | ID (hex) | Activation | Primary layers | Secondary records |
|---|---|---|---|---|
| White Light | 0063 | Built-in ID only | — | — |
| Leisure | 0011 | Built-in ID only | — | — |
| Soothing | 3628 | Recipe upload + ID | 3 | 3 |
| Mysterious | 3629 | Recipe upload + ID | 2 | 2 |
| Healing | 362A | Recipe upload + ID | 1 | 1 |
| Peaceful | 362B | Recipe upload + ID | 1 | 1 |
| Spiritual | 362C | Recipe upload + ID | 2 | 2 |
| Joyful | 362D | Recipe upload + ID | 4 | 4 |
| Meditation | 362E | Recipe upload + ID | 2 | 2 |
| Dreamland | 362F | Recipe upload + ID | 1 | 1 |

[Full recipes and decoded fields](private/emotion-scenes-20261102-decoded.json).
Raw capture: `captures/h60b0-20261102-185325.bin` (under H60B0/private).
No physical replay performed. The offline editor CLI still defaults to Universe;
uploaded records can use the existing Python scene functions.


### Funny scene capture — 2026-11-02 18:54:35

All440 bytes parse:10 outer checksums and 18 inner checksums valid,
no discarded bytes. Nine scenes use built-in IDs; Crossing uploads a family5A
recipe. Crossing decodes and rebuilds byte-for-byte, including its full UART
frame. Names follow owner order.

| Scene | ID (hex) | Activation |
|---|---|---|
| Gradient | 0001 | Built-in ID only |
| Breathe | 0002 | Built-in ID only |
| Twinkle | 0004 | Built-in ID only |
| Graffiti | 0005 | Built-in ID only |
| Flow | 0006 | Built-in ID only |
| Alternate | 0007 | Built-in ID only |
| Gleam | 0008 | Built-in ID only |
| Cover | 0009 | Built-in ID only |
| Colorful | 000A | Built-in ID only |
| Crossing | 3630 | Recipe upload + ID |

[Full commands and decoded Crossing recipe](private/funny-scenes-20261102-decoded.json).
Raw capture: `captures/h60b0-20261102-185435.bin` (under H60B0/private).
Crossing has two opposing moving RGB layers targeting selector0, plus two
secondary records. First secondary record reverses the motor every10 seconds
at90% speed and uses a red/green/blue fade palette. Those values are decoded
from the capture; visible rendering has not been replay-tested here.
Built-in activation commands are captured; their editable parameters are not
established by this capture. The editor CLI still defaults to Universe.


### Soothing scene capture — 2026-11-02 18:56:00

All1832 bytes parse:19 outer checksums and 84 inner checksums valid,
no discarded bytes. Owner order maps to17 scenes:13 uploaded recipes and four
built-in activations. Moonlit Night repeats three times with identical recipe
bytes. All15 recipe uploads rebuild byte-for-byte, including full UART frames.
Names follow owner order after grouping consecutive repeated IDs.

| Scene | ID (hex) | Activation | Primary layers | Secondary records |
|---|---|---|---|---|
| Colorful Clouds | 0012 | Built-in ID only | — | — |
| Moonlight Sprinkles | 0013 | Built-in ID only | — | — |
| Floating Mist | 3765 | Recipe upload + ID | 1 | 1 |
| Radiance | 3766 | Recipe upload + ID | 1 | 1 |
| Wheat Wave | 3767 | Recipe upload + ID | 1 | 1 |
| Mild | 3768 | Recipe upload + ID | 1 | 1 |
| Meditation | 3769 | Recipe upload + ID | 2 | 2 |
| Refreshing | 376A | Recipe upload + ID | 1 | 1 |
| Clear Sky | 376B | Recipe upload + ID | 1 | 1 |
| Moonlit Night | 376C | Recipe upload + ID | 1 | 1 |
| Fascination | 376D | Recipe upload + ID | 1 | 1 |
| Spring Tour | 376E | Recipe upload + ID | 2 | 2 |
| Dreamlike | 376F | Recipe upload + ID | 1 | 1 |
| Blue Sky & White Clouds | 0014 | Built-in ID only | — | — |
| Dense fog | 0016 | Built-in ID only | — | — |
| Sleep | 3E16 | Recipe upload + ID | 1 | 1 |
| Yoga | 3E17 | Recipe upload + ID | 1 | 1 |

[Full commands and recipes](private/soothing-scenes-20261102-decoded.json).
Raw capture: `captures/h60b0-20261102-185600.bin` (under H60B0/private).
Soothing / Meditation is ID3769; Emotion / Meditation is ID362E. Names alone are
not unique catalogue keys. Keep category/ID when selecting a recipe.
No physical replay performed. The editor CLI still defaults to Universe.


Scene catalogue page order confirmed by owner: **Universe, Natural, Festival, Emotion, Funny, Soothing**.
Each catalogue and scene entry records its category. Use category + name for
human labels, and scene ID for wire identity; names alone can collide.


### App edit validation captures — 2026-11-02 18:59–19:00

Classic Christmas ID84F8: two complete uploads,336 bytes, all checksums valid.
Only nine RGB palette entries change across primary layers0/1. Palette counts,
brightness, movement, motor and secondary records remain identical. White in
layer1 remains FFFFFF. Existing decoder/encoder reproduces both full frames.
[Palette edits and decoded fields](private/classic-christmas-palettes-20261102-decoded.json).

Snow (Natural / Snowing ID3615): five complete uploads,1040 bytes, all checksums
valid. Default speed2 and the subsequent speed2 are byte-identical. Only primary
layers1/2 brightness ramp codes and secondary motor/effect speed fields change.
All palettes, geometry, movement flags, lengths and activation IDs stay fixed.
All three secondary records receive the same settings shown below.

| App selection | Layer1 ramp code | Layer2 ramp code | Motor % | Secondary breathe speed code |
|---|---|---|---|---|
| Default / speed2 | 204 | 201 | 35 | 50 |
| Speed1 | 201 | 198 | 20 | 50 |
| Speed2 | 204 | 201 | 35 | 50 |
| Speed3 | 206 | 204 | 50 | 65 |
| Speed4 | 209 | 206 | 35 | 50 |

These are observed app uploads, not a proposed interpolation formula. In
particular speed4 returns motor/secondary effect speed to default values while
raising the primary ramp codes. Do not assume a monotonic global speed setting.
[All five stages and field differences](private/snowing-speed-20261102-decoded.json).
No commands were sent during this analysis; visual timing was not measured.
Built-in scenes have no app edit controls, per owner confirmation; custom edit
support for them is outside scope.


### DIY Simple Gradient — controlled edits, 2026-11-02 19:05:08

Owner confirms DIY Simple targets projector and RGBIC ring together. Three
complete uploads,204 bytes; three outer checksums and nine inner XORs valid.
No discarded bytes. Each edit reuploads the complete recipe and reactivates
DIY tag9 with `33 05 0A 09 00 58`; tag remains unchanged across edits.

Standalone logical layout, confirmed against upload parser0100D4F4:
`58 01 SUBMODE SPEED COUNT RGB... ZERO_PADDING`.
App Gradient maps to firmware `gradual`, effect01. Submode remains00 here;
its alternate meanings are not established by this capture.

| Stage | Submode | Speed | Palette |
|---|---|---|---|
| Gradient, minimum | 00 | 1 | FF0000, 0000FF |
| Maximum | 00 | 100 | FF0000, 0000FF |
| Blue replaced with green | 00 | 100 | FF0000, 00FF00 |

Only logical offset3 changes for speed (1 ->100). Only offsets9/10 change
for blue ->green. No target selector or motor fields appear in this ordinary
standalone recipe; do not treat its padding as undiscovered motor settings.
The minimum two-fragment transport leaves21 trailing zero bytes, unlike the
at-most16 alignment padding used for larger scene payloads.

`decode_upload()` now recognizes standalone Gradient explicitly, validates
palette bounds and rejects nonzero trailing bytes. Other standalone types stay
raw until confirmed; Combination keeps its separate two-track decoder.
[Capture, all stages and byte differences](private/diy-gradient-20261102-decoded.json).
Raw capture: `captures/h60b0-20261102-190508.bin` (under H60B0/private).
No commands sent; no precise visual timing or direction mapping measured.


### Complete Simple DIY mode selection — 2026-11-02 19:08:49

Ten complete uploads,680 bytes. All outer sums and30 inner XORs valid;
no discarded bytes. Owner changed only the selected effect. Speed100 and
red/green carry through. All ten activate existing DIY tag9.

| App name | Effect ID | Firmware name | Submode | Palette layout |
|---|---|---|---|---|
| Gradient | 01 | gradual | 00 | One palette |
| Breathe | 02 | breath | 00 | One palette |
| Twinkle | 03 | flash | 00 | One palette |
| Rainbow | 04 | rainbow | 00 | One palette |
| Graffiti | 05 | colorwall | 00 | One palette |
| Flow | 06 | flow | 00 | One palette |
| Alternate | 07 | alternate | 00 | One palette |
| Gleam | 08 | twilight | 00 | Two palettes |
| Cover | 09 | spread | 01 | One palette |
| Colorful | 0A | colorful | 00 | One palette |

All share `58 TYPE SUBMODE SPEED ...`. Nine use COUNT + RGB entries.
Gleam/type08 uses COUNT1 + RGB1 entries + COUNT2 + RGB2 entries:
first palette `[010101]`, second `[FF0000,00FF00]`. Parser0100D4F4
normalizes010101 to black through0100C9A4 before rendering. Keep the
original bytes for re-encoding. A later controlled capture confirms palette1
is the background and palette2 contains the effect colors. Cover/type09 automatically selects submode01; all others
use00 in this capture. This is app-selected, not a manually changed setting.
The Simple decoder now covers types01..0A, with explicit two-palette handling
for08 and strict length/padding checks. Advanced DIY (firmware Combination, type0D) remains separate.
[Full capture, names and decoded fields](private/diy-simple-modes-20261102-decoded.json).
Raw capture: `captures/h60b0-20261102-190849.bin` (under H60B0/private).
All app-exposed Simple mode names are mapped. This does not establish every
submode option or timing formula. No live commands sent during analysis.


### Gleam background confirmed — 2026-11-02 19:12:05

Owner identifies the app's two-track editor as **Advanced DIY**, not Combination
DIY. Combination/type0D is the internal firmware name.

One complete68-byte upload; outer checksum and three inner XORs valid. Compared
with Gleam in the Simple mode cycle, only logical bytes5..7 change:
`01 01 01` -> `FF 00 00`. Thus palette1 is the background (one color observed),
palette2 remains effect colors red/green. Submode00, speed100, counts, padding
and activation tag9 all remain unchanged. The app's red-line/no-color choice
uses010101, normalized to000000 by firmware0100C9A4. It is not a red color.
[Capture and exact differences](private/diy-gleam-background-20261102-decoded.json).
No physical command sent; additional background palette entries remain untested.


### Advanced DIY projector effect speed — 2026-11-02 19:14:18

Two complete uploads,136 bytes. Both outer sums and six inner XORs valid; no
unparsed bytes. Existing type0D Combination decoder correctly parses both.
App label is Advanced DIY. Ordered track layout:
`58 0D TYPE1 LENGTH1 BODY1 TYPE2 LENGTH2 BODY2 ZERO_PADDING`.
Ordinary BODY is SUBMODE SPEED COUNT RGB..., plus MOTOR_DIRECTION MOTOR_SPEED
at the end of projector BODY1. LENGTH counts body bytes only.

| Track | Effect | Submode | Effect speed, before -> after | Palette | Motor direction raw | Motor speed |
|---|---|---|---|---|---|---|
| Projector | Gradient /01 | 00 | 51 ->100 | FF0000,0000FF | 01 unchanged | 50 unchanged |
| RGBIC ring | Breathe /02 | 00 | 50 ->50 | 00FF00,FFFFFF | Not present | Not present |

Only logical byte5 changes,33 ->64 hex (51 ->100 decimal). This confirms
projector effect speed is independent of motor speed. Motor direction is logical
byte13 and motor speed byte14 in this specific palette/layout; compute offsets
from palette size rather than hardcoding them. Physical CW/CCW meaning remains
unverified. Both uploads activate unchanged DIY tag9. Six trailing zero bytes.
[Full captures and decoded tracks](private/diy-advanced-projector-speed-20261102-decoded.json).
Raw capture: `captures/h60b0-20261102-191418.bin` (under H60B0/private).
No device commands sent. Next useful controlled edits: motor speed alone, then
motor direction alone, to establish the app values without repeating effect tests.


### Advanced DIY motor speed/direction — 2026-11-02 19:16:14

Four complete uploads,272 bytes; all four outer sums and12 inner XORs valid.
Owner selected minimum speed, maximum speed, Counterclockwise, then Reverse.
Default direction was Clockwise. Existing two-track decoder handles all stages.

| App operation | Motor speed byte | Direction byte |
|---|---|---|
| Minimum, Clockwise | 0 | 01 |
| Maximum, Clockwise | 100 | 01 |
| Counterclockwise | 100 | 02 |
| Reverse / back and forth | 100 | 03 |

Speed edit changes only logical byte14; direction edits change only byte13.
These offsets apply to this two-color projector track; derive them from palette
count for other recipes. Both effect speeds (100 projector /50 ring), all colors,
submodes and activation tag9 remain unchanged. App motor slider endpoints are
0..100; do not infer minimum is1 from the effect-speed slider (which was1..100).
Direction labels are established by the owner’s app operations. This capture
alone does not establish physical axis orientation or reversal interval.
[All stages and exact differences](private/diy-advanced-motor-20261102-decoded.json).
Raw capture: `captures/h60b0-20261102-191614.bin` (under H60B0/private).
No commands sent during analysis; physical behavior at speed0 not measured.


### Advanced DIY effect lists and None — 2026-11-02 19:18:53 /19:20:28

Projector: six complete uploads,408 bytes. Ring: eleven uploads,748 bytes.
All17 outer sums and51 inner XORs valid; no discarded bytes. Names follow
owner order. Existing ordinary track parser handles both lists; decoder now
also parses two-palette Gleam inside Advanced tracks and validates empty None
bodies, exact track sizes and trailing zero padding.

| App effect | Projector ID | Ring ID |
|---|---|---|
| Gradient | 01 | 01 |
| Breathe | 02 | 02 |
| Rainbow | 04 | 04 |
| Twinkle | 0B | 03 |
| Jumping | 0C | Not offered |
| Graffiti | Not offered | 05 |
| Flow | Not offered | 06 |
| Alternate | Not offered | 07 |
| Gleam | Not offered | 08 |
| Cover | Not offered | 09 |
| Colorful | Not offered | 0A |
| None | 00, length00 | 00, length00 |

**Twinkle differs by track**: projector0B is firmware blink; ring03 is flash.
Do not share a single label-to-ID map between the two tracks. Ring has the
same effect IDs/layout as Simple DIY. Cover defaults to submode01, others00.
Gleam ring body contains background palette010101 and effect palettegreen/white.

When projector is None, its record is exactly `00 00`: no motor fields are
sent. This proves omission, not whether the renderer stops or retains the motor.
When ring is None, its record is likewise `00 00`. Owner confirms the app
requires at least one section enabled; projector was restored to Gradient before
the ring capture, so both-disabled behavior is not tested.

[Projector captures](private/diy-advanced-projector-effects-20261102-decoded.json),
[ring captures](private/diy-advanced-ring-effects-20261102-decoded.json).
Raw captures retained under `H60B0/private/captures` with original names.
No live commands sent during analysis. Physical behavior with a disabled
projector/motor remains unmeasured.


## Current readback tables and implementation corrections (2026-11-03)

This section supersedes any older capture-era interpretation above. Every offset
in a nested data table starts **after** the two command bytes (for exampleAA42).

| Outer report | Payload fields / handling |
|---|---|
|C0|Exactly60 bytes; firmware ASCII[28..35], hardware ASCII[36..59]; remaining identity fields in the identity section above|
|C1[0]|13-byte base header; remaining bytes must be whole20-byte blocks with valid XOR|
|C1[1]|Report flag, no invented automation|
|C1[2]|Global power|
|C1[3]|Global brightness0..100|
|C1[4..5]|Generic pact fields; component doesn't expose them as controls|
|C1[6]|Generic header field, no independent component meaning assigned|
|C1[7]|Native base mode, **not H6057's byte6 mode layout**|
|C1[8..10]|Projector RGB in traced generic status|
|C1[11..12]|BE16 Kelvin in traced generic status|
|C1[13..]|Nested20-byte report blocks|
|C2|One-byte global brightness report|
|63|Concatenated20-byte nested blocks; validatedAAblocks update state|
|C6|Clock synchronization requested; component marks local time pending|
|CA|Keepalive; not treated as complete status|

| Nested report / data offsets | Meaning |
|---|---|
|AA01[0]|Global power 0/1|
|AA04[0]|Global brightness0..100|
|AA42[0]bit80|Overall on|
|AA42[0]bit 40|Projector enabled|
|AA42[0]bit 20|Ring enabled|
|AA42[0]bit 10|Downlight enabled|
|AA42[0]bits0..3|Unmapped/reserved|
|AA42[1..2]|Projector Kelvin BE16|
|AA42[3]|Motor speed0..100|
|AA42[4..5]|Downlight Kelvin BE16|
|AA42[6]|Downlight brightness|
|AA42[7..16]|Remaining padded data; no additional component meaning assigned|
|AAA5[0]|Page1..3|
|AAA5[1..16]|Up to4 entries brightness,R,G,B; slot=(page−1)×4+entry|
|AA41[0..1]|Setting selector02 plus power-on behavior index0..2|
|AA05[0]|Mode tag:04scene,0ADIY,13music,2Cmanual|
|AA05[1..2]|Native recipeIDLE16 for scenes/DIY; musicID+sensitivity for music|
|Other nested bytes|Retain format-specific mapping above; do not imply every animation frame is reported|

Slots0..7 are the8 ring segments,slot8projector. Effective child light state is
**global power AND section enabled**, with segment brightness where appropriate.
Enabling an individual child from global-off disables other sections before
turning global power on; master on restores the remembered combination.
Master light uses3301power/3304brightness without leaving the active recipe.
Direction stays in recipe actions, not Manual motor controls.

Current component:[decoder and controller](/Volumes/config/esphome/Components/govee/h60b0_uplighter/components/govee_h60b0/govee_h60b0.cpp),
[protocol helpers](/Volumes/config/esphome/Components/govee/h60b0_uplighter/components/govee_h60b0/protocol.h),
[140 protocol fixtures](/Volumes/config/esphome/Components/govee/h60b0_uplighter/tests/protocol-fixtures.txt).
Queue24 frames/8192 bytes, minimum50 ms TX spacing; valid C1 freshness30 s by default.
Recipe fragments and activation queued together. Status changes from an external
recipe invalidate retained partial-edit state; same-ID external edits cannot
reliably be detected. DreamView and Freqchip flashing are not implemented.

## FR8018HD download UART

Source: official FR801xH SDK downloader, statically extracted/disassembled.
https://github.com/qdfreqchip/FR801xH-SDK/blob/master/tools/FR8010H_Download_Tool.exe
EXE SHA256: 84539d5ef0cd62377b4c03bd84ccedf1558580dcef9c50f5a80df937fd9cdda8
Vendor executable/code was NOT executed. Python 2.7 bytecode was disassembled
using xdis; extracted uart/app listings retained here for verification.

FR8018HD has 8 Mbit / 1 MiB flash per Freqchip datasheet V1.2:
https://taoic.oss-cn-hangzhou.aliyuncs.com/10914/product/szshxw_1699407123000.pdf
Older vendor GUI's export loop stops at 512 KiB; reader uses this part's 1 MiB.

The controller header emits 'freqchip' at power-on. Adapter TX must reach controller
RX; adapter RX receives controller TX; common GND. Lamp powered normally.
Keep adapter VCC disconnected when normal supply is used.
The FR8018HD handshake uses exactly eight bytes, `FR801HOK`.
Reply immediately to each 'freqchip' banner; byte-by-byte detection succeeded
on this lamp after a chunk-buffered probe failed. Do not assume timing is the
only possible cause of a missing response on other hardware.

Verified live: handshake returns b'ok'; storage query identifies flash;
read-enable followed by flash read returns structured firmware header data.
Direct read before enabling was not acknowledged.

Protocol: header struct.pack('<BIH', opcode, flash_offset, length).
Storage request: 00 00 00 00 00 00 00. ACK opcode 01 followed by storage data.
Vendor storage reader consumes 4 bytes after ACK, first byte 01 means flash.
Read-enable: 06 00 00 00 00 05 00 + ASCII 'MAGIC'. ACK 07 + 6 bytes.
Flash read: opcode 08, raw flash offset, length <=256.
Read reply: opcode09 + exact echoed address/length (6 bytes) + data.
No wire checksum in these read packets: reader compares two reads per chunk.

The vendor export path uses read-enable then ordinary reads; no flash program,
erase, or protection-setting command is part of that path. Our reader likewise
sends only handshake, storage query, read-enable, and read requests.
Official initial connection additionally writes byte03 to register0x50000004;
we omitted it and flash reads work. Purpose of that register write unverified.
The helper has NO erase, program, execute, baud-change, or MMIO-write operation.
