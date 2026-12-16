# H6022 controller registries

Reproduced from the SHA-verified dump by `analyze_controller.py`.
These are firmware names and IDs; app labels and physical output are unverified.
Current tracing targets secondary image1.00.14 at `01000000` (raw offset69000).
The Realtek cache identifies it as the last observed controller version.
Every registered entry has a behavior classification in [UART.md](../UART.md);
partially named fields remain explicitly identified there. Exporting a function
is not evidence that all its internal enums or optical behavior are understood.

## Main dispatch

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

## Legacy/native scene entries

Names below are active-image registry labels. Registry presence does not prove
that every ID is selected by the same wire command; see [UART.md](../UART.md).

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

## DIY engines

Names below are active-image registry labels. Registry presence does not prove
that every ID is selected by the same wire command; see [UART.md](../UART.md).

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

## Music engines

Names below are active-image registry labels. Registry presence does not prove
that every ID is selected by the same wire command; see [UART.md](../UART.md).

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

## Music operations tables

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
