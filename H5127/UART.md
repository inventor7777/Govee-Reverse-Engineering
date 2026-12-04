# H5127 UART reference

Updated 2026-11-03 from retained stock traces, labeled captures and current
component source. Byte offsets are **zero-based within the payload**, excluding
frame headers/checksum. Command/data bytes are hexadecimal; lengths, ranges and
ordinary numbers are decimal. `BE16/BE32` and `LE16/LE32` specify byte order.
`W` = Wi-Fi/ESPHome MCU; `M` = appliance/sensor controller.

**Evidence:** **I** = implemented/decoded by current source; **T** = traced in
stock code; **L** = confirmed by a labeled live capture/test; **U** = registered
but meaning or product behavior unverified. I/T does not imply a physical test.
Unknown/reserved fields are retained rather than assigned invented semantics.

## Radar UART; PIR is a different interface

PA14 TX / PA13 RX, **115200 8N1**, ASCII commands/replies ending CRLF (`0D 0A`).
No binary Govee header, checksum or product command byte. Case-sensitive strings.
One outbound command per line;100 ms component spacing,16 queued lines. Parser
bounds lines255 bytes and retains partial lines10 s for delayed Realtek reception.

PIR uses **PA2 Serial_In and PA3 Direct_Link GPIO clocking**, not UART. It writes
25configuration bits and reads15measurement/status+25configuration bits.
Its assumed NiCera NP624M-F identity is not determined by this UART protocol.
LED PA4 and button PA18 likewise use native GPIO/PWM, not radar commands.

## Complete mapped radar command families

`n` is decimal numeric text; `i` is1,2or3. Commands with generic support aren't
necessarily implemented by the particular H5127 radar firmware.

| ASCII W→radar line | Payload / meaning | Reply / support | Evidence |
|---|---|---|---|
|`get_all`|Query operational settings|Multiple`NAME is VALUE`lines|I/T/L|
|`sgr_get_all`|Extended settings query|Firmware-dependent extra fields|T; not automatic component query|
|`VER`|Version query|Version text|I/T/L|
|`rmax=n`|Maximum detection range, meters|`rmax is n`|I/T/Lreadback; captured 8.00|
|`mth1=n`|Legacy near/shared threshold|`mth1 is n`|I/T/Lreadback;100|
|`mth2=n`|Legacy middle/shared threshold|`mth2 is n`|I/T/Lreadback;60|
|`mth3=n`|Legacy far/shared threshold|`mth3 is n`|I/T/Lreadback;50|
|`mth1_mov=n`, `mth2_mov=n`, `mth3_mov=n`|Separate movement thresholds|Matching name/value if supported|I/T; absent from capturedget_all|
|`mth1_occ=n`, `mth2_occ=n`, `mth3_occ=n`|Separate stationary thresholds|Matching name/value if supported|I/T; absent from capturedget_all|
|`mth1_movs=n`, `mth2_movs=n`, `mth3_movs=n`|Small-movement thresholds|Firmware-dependent|I/T; absent from capturedget_all|
|`tons=n`|Firmware timing parameter|`tons is n`, captured 10|T/Lreadback; exact unit/policy not established|
|`utons=n`|Firmware timing parameter|`utons is n`, captured 10|T/Lreadback; exact unit/policy not established|
|`ts_off=n`|Firmware timing/off parameter|`_off is ...`stock matcher|T; range/unit not established|
|`test_mode=0/1`|Diagnostic/test output off/on|`test_mode is 0/1`, captured 0|I/T/Lreadback; may include strength|
|`output_mode=n`|Output mode|`output_mode is n`, captured 1|T/Lreadback; complete value meanings unverified|
|`save`|Persist settings|Firmware-dependent response|I/T; explicit flash persistence, no boot write|
|`initial`|Factory/default initialization|Firmware-dependent response|I/Tfamily reference; not sent automatically|

Native number ranges are representational UI bounds, not validated sensor range:
component defaults 0..60m for rmax and0..65535thresholds; H5127 configuration
should narrow range to8m as appropriate. Higher threshold means less sensitive
in the referenced Hi-Link protocol; thresholds' physical units aren't invented.
Band definitions in family documentation:near<2.8m,middle2.8..8m,far>8m;
actual firmware/installation may constrain usable bands.

## Every mapped report/status form

| Radar→W ASCII | Interpretation / handling |
|---|---|
|`mov, dis=n`|Movement distance meters; presence+movement pulses|
|`occ, dis=n`|Stationary/occupancy distance meters; presence+stationary pulses|
|`mov, dis=n, str=s`|Movement with optional nonnegative strength; strength unit unverified|
|`occ, dis=n, str=s`|Stationary with optional strength|
|`null`|Stock parser recognizes token; current driver doesn't create a clear/timeout from it|
|`NAME is VALUE`|Numeric setting readback; only matching configured entity is updated|
|`test_mode is 0/1`|Test-mode switch readback|
|Version prefix`BW200M`, `RKB1125`, `LD1125H`|Driver accepts complete version line|
|`received message: COMMAND`|Command echo observed, not setting confirmation|

Captured exact version:**RKB1125FS2 BW800M V1.0.0 20250421**. Captured get_all:
rmax8.00,mth1=100,mth2=60,mth3=50,tons10,utons10,test_mode0,output_mode 1.
This unit did **not** report separate mov/occ/movs thresholds. Unanswered optional
entities remain Unknown; do not manufacture values from legacy thresholds.
Stock response matchers include dis=,mth1/2/3,rmax,BW200M V,_off,utons,tons,
output_mode and three each ofth1/2/3_mov,th1/2/3_movs,th1/2/3_occ.

## Reporting policy versus protocol

No target reports can mean empty room; it isn't proof of a disconnected radar.
Component emits detection pulses; YAML delayed_off determines held presence.
Distance retains the latest observation. Optional missing strength doesn't flood
NaN; a valid-to-missing transition clears once. YAML throttles numerical
publication; parsing continues at hardware rate. Boot queries get_all and VER
when configured at 1 s and again10 s, without rewriting calibration/saving settings.

## Evidence

[Driver](/Volumes/config/esphome/Components/hi_link_ld1125h/components/hi_link_ld1125h/hi_link_ld1125h.cpp),
[parameter names/schema](/Volumes/config/esphome/Components/hi_link_ld1125h/components/hi_link_ld1125h/number.py),
[19 stock response matchers](private/radar-response-table.json),
[stock interface trace](private/history/protocol-notes.txt),
[independent PIR driver](/Volumes/config/esphome/Components/nicera_np624m/README.md).

The H5127 radar is identified by compatible protocol/banner, not solely the
SGR1101A RF chip marking. Exact module variant remains a qualified identification.
