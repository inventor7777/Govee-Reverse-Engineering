# H5106 UART reference

Updated 2026-11-03 from retained stock traces, labeled captures and current
component source. Byte offsets are **zero-based within the payload**, excluding
frame headers/checksum. Command/data bytes are hexadecimal; lengths, ranges and
ordinary numbers are decimal. `BE16/BE32` and `LE16/LE32` specify byte order.
`W` = Wi-Fi/ESPHome MCU; `M` = appliance/sensor controller.

**Evidence:** **I** = implemented/decoded by current source; **T** = traced in
stock code; **L** = confirmed by a labeled live capture/test; **U** = registered
but meaning or product behavior unverified. I/T does not imply a physical test.
Unknown/reserved fields are retained rather than assigned invented semantics.

## Electrical interface and frame

PA14 TX / PA13 RX, **115200 8N1**, separate from log/download serial.
Both directions use `55 01 LEN_LE32 CMD PAYLOAD SUM8`. The second byte is
pack-info1, not a direction marker. Total=N+8; sum of all preceding bytes modulo 256.
Component TX max 20 payload bytes, queue 10, spacing 150 ms. RX max 3072 payload bytes;
LibreTiny ring4096. Inbound history can be much larger than a status packet.

## Outer command and report inventory

| Command | Direction / size | Mapped meaning | Evidence / support |
|---|---|---|---|
|13|M→W, not characterized|Stock notification branch|T branch seen, U product semantics; not implemented|
|23|W→M,6 bytes|UTCepochLE32 + signed timezone hours/minutes|I/T/L, fields below|
|63|M→W,20-byte records|Passthrough replies; includes sensor and setting ACK records|I/T/L; classify before decoding|
|64|M→W,variable|Alternate passthrough/report handler in stock|T/U; not decoded by ESPHome|
|81|W→M,empty|Identity query ->C0|I/T/L|
|82|W→M,empty|Full-status query ->C1|I/T/L|
|83|W→M,20 bytes per PT record|Passthrough setting command; XOR-protected inner record|I/T/L|
|86|Stock W→M|Generic power wrapper paired with status bookkeeping|T generic bridge; no monitor power entity|
|87|Stock W→M|Generic brightness wrapper, ACK bookkeeping fromC2|T generic bridge; not day/night brightness|
|88|Stock W→M|Generic color wrapper, ACK bookkeeping fromC3|T generic bridge; not exposed|
|A4|Stock W→M|Acknowledgement of configuration/provisioning pathC4|T/U; not implemented|
|A6|Stock W→M,empty in traced branch|Response toC6 link/reset-related branch|T/U; not emulated|
|A8|Stock W→M,36 bytes|Wi-Fi module metadata response toC8|T; not a sensor report or normal component request|
|AA|W→M,8 bytes|Local calendar time, including full year and weekday|I/T/L|
|AB|Stock W→M|Ack/error inCB configuration path|T/U; not implemented|
|AC|W→M,1 byte|Network icon state0 off/1 connecting/2 connected; stockCC query uses this response|I/T/L|
|AE|Stock W→M,`01`|Ack ofCE|T; detailed service meaning U|
|AF|W→M,`01`|Ack of valid companionBLE configurationCF|I/T/L|
|C0|M→W,at least44 bytes accepted|Identity/config report, completes81request|I/T/L; not a measurement|
|C1|M→W,header+20-byte records|Full status, measurements and profile settings|I/T/L; layouts below|
|C2|Stock M→W, 2 bytes|Generic report flag[0], brightness[1]|T; stock bookkeeping87, no monitor-specific decode|
|C3|Stock M→W, 6 bytes|Report flag[0], R/G/B[1..3], BE16 color temperature[4..5]|T; stock bookkeeping88, no monitor-specific decode|
|C4|Stock M→W,variable|Provisioning/configuration path|T/U; not implemented|
|C5|Stock M→W|Link/config-state branch|T/U; not implemented|
|C6|Stock M→W|Link/reset-related branch, causes stockA6response|T/U; **not assumed clock query like H60B0**|
|C7|Stock M→W,at least2 bytes|Timezone-related update, signed hours/minutes path|T; not implemented independently|
|C8|Stock M→W|Request Wi-Fi metadata ->A8|T|
|CA|Stock M→W|Request local calendar ->AA when time valid|T; component sync is time-source driven|
|CB|Stock M→W,variable|Configuration/payload forwarding branch|T/U; not implemented|
|CC|Stock M→W|Network-state query ->AC|T; no cached icon-state response in the component|
|CE|Stock M→W|Ack path ->AE01|T/U; not a measurement|
|CF|M→W,variant-dependent|CompanionBLE configuration; accepted variants below|I/T/L|
|F1|M→W,variable/bulk|History/cloud payload transport|T/L; ignored as readings, no history upload in ESPHome|

The generic SDK has lighting/provisioning paths that do not prove this monitor
has RGB/power features. This inventory records mapped branches without turning
all of them into controls. Stock request acknowledgements often just clear
Wi-Fi queue bookkeeping; do not send another81/82 as an invented ACK.

## Passthrough settings (outer83;20-byte record)

Bytes0..1=`33 SUBCOMMAND`, parameters follow, zero-fill through18,
byte 19=XOR(bytes 0..18). This inner XOR is separate from outerSUM8.

| PT command | Record bytes | Meaning | Feedback |
|---|---|---|---|
|33 02|[2]=0/1|Celsius/Fahrenheit screen units|63 ACK does not echo value; write-only action|
|33 12|[2]=0/1|PM2.5/Time screen|63 ACK does not echo value; write-only action|
|33 17|[2]=0/1|12 Hour/24 Hour|63 ACK does not echo value; write-only action|
|33 19|[2..13]=12-byte profile|Both Day and Night schedules together|C1 readback confirms complete profile|

### PT3319 profile fields

| Record offset | Meaning | Encoding |
|---|---|---|
|2|Day start hour|0..23|
|3|Day start minute|0..59|
|4|Day end hour|0..23|
|5|Day end minute|0..59|
|6|Day brightness|1..7; **0 is not the off level**|
|7|Day enabled|0/1|
|8|Night start hour|0..23|
|9|Night start minute|0..59|
|10|Night end hour|0..23|
|11|Night end minute|0..59|
|12|Night brightness|1..7|
|13|Night enabled|0/1|
|14..18|Padding|Zero in mapped command|
|19|XOR|First19 bytes|

MCU stores/applies schedules; no hidden ESPHome schedule. Read a fresh complete
profile before changing any field, preserve the others, then request 82 and
confirm C1. Writes use 5 s confirmation timeout; status/profile freshness 30 s.
Overlapping/gapped intervals and exact boundary priority are not fully traced.
Both-enables-on/off was physically tested to turn screen on/off immediately,
then restore originals. No independent temporary-awake/Display-state bit mapped.

## C1 full status and sensor record

| Payload area | Meaning / validation |
|---|---|
|C1[0]|Header length / first PT record offset; normally 13|
|C1[1..12]|Generic bridge header; no monitor sensor meaning assigned by current decoder|
|C1[header_length..]|Concatenated20-byte records; size must be a multiple of20|
|First record[0..1]|Temperature signed BE16/100°C; FFFF unavailable|
|First record[2..8]|Other sensor/config bytes not assigned public semantics|
|First record[9..10]|Humidity BE16/100%; above 10000 unavailable|
|First record[11..17]|Unmapped/reserved bytes|
|First record[18..19]|PM2.5 BE16 µg/m³; above 1000 unavailable|
|Concatenated records[29..40]|Same12 bytes as PT3319[2..13], crossing record boundary|
|Other record bytes|Unmapped configuration; not additional measurement samples|

Temperature outside−30..80°C rejects the record; negative encoding is signed16
but negative physical readings were not tested. Zero°C in the known C1 slot is
valid. For raw 63, tags0000,0003,0100..0103 or prefix33 are excluded from sensor
decoding because known config records collide with those prefixes. That is an
explicit ambiguity, not evidence of extra sensors.

A syntactically valid C1 refreshes MCU Connected; sensor values can still be
unavailable.63/history/ACK traffic alone doesn't refresh the 30sfull-status timer.

## Clock payloads

| Command / byte | Meaning |
|---|---|
|AA[0..4]|second,minute,hour,day-of-month,month|
|AA[5..6]|Full yearLE16|
|AA[7]|Weekday Monday1..Sunday7|
|23[0..3]|UTC epoch secondsLE32|
|23[4]|Signed timezone whole hours, two's-complement byte|
|23[5]|Signed remaining timezone minutes, two's-complement byte|

The write-only `govee_h5106.set_time` action reads a native time source
(`time_id: sntp_time`) or accepts a `time` lambda returning ESPTime, and sends
both clock frames atomically into the queue. The supplied date determines the
timezone offset, including DST. Native ESPTime validity requires 2019 onward,
within the unsigned 32-bit epoch range. Invalid dates or missing/stale MCU status
send nothing. Main YAML owns SNTP-sync/hourly triggers, hardware YAML owns the
MCU-connect/recovery trigger; no scheduling or pending retry remains in C++.
The native API `set_custom_time` wrapper validates local year/month/day/hour/
minute/second, then calculates epoch, weekday and day-of-year before calling
the lambda form. The hub no longer accepts time_id.

## Companion and history payloads

| Report | Structure / handling |
|---|---|
|CF variant1|First byte 01; at least4 payload bytes; unknown setting field semantics|
|CF variant2|First byte 02; at least6 bytes|
|CF variant3|First byte 03; at least7 bytes|
|AF reply|Single01 after a recognized complete CF; no sensor-state refresh|
|F1 bulk|Stock path:kind,path-length,path bytes,body-lengthLE16,body; forwards Base64/cloud payload rather than deriving current measurements|

Observed history payload974 bytes exposed RX overflow/truncation. Extended RX
ring and checksum-valid gap resynchronization preserve delayed tails and recover
from abandoned partials. Merely seeing a new header isn't enough to discard an
old frame. This is transport recovery, not an assumed Govee data-field format.

## Evidence

[Current controller](/Volumes/config/esphome/Components/govee/h5106_monitor/components/govee_h5106/govee_h5106.cpp),
[measurement/frame decoder](/Volumes/config/esphome/Components/govee/h5106_monitor/components/govee_h5106/protocol.h),
[display captures](private/captures/display-controls-notes.txt),
[stock dispatcher](private/ghidra/uart-decompiled.c),
[history trace](private/ghidra/history-reply.c),
[component contract](/Volumes/config/esphome/Components/govee/h5106_monitor/README.md).

Calibration commands and additional monitor-specific screen controls remain
unmapped. Unknown control details aren't filled in from another Govee model.

### ESPHome Wi-Fi icon action

`govee_h5106.wifi_icon` sends AC/00 (`off`), AC/01 (`connecting`) or AC/02
(`connected`). It has no entity, remembered state or physical icon feedback.
Binding modes are unsupported. YAML owns policy; the shared indicator package
refreshes its desired mode every second. Quote `mode: "off"` in YAML.

### ESPHome scalar screen actions

The former optimistic selects are removed:

```yaml
on_...:
  - govee_h5106.set_temperature_unit:
      unit: fahrenheit
  - govee_h5106.set_time_format:
      format: "24h"
  - govee_h5106.set_screen_mode:
      mode: pm25
```

Options are celsius/fahrenheit, 12h/24h and pm25/time respectively. Each accepts
an optional hub id and templatable value (uint8_t0/1 in the listed order).
No state is cached, restored or published. MCU profile settings still use their
existing readback-backed entities. These commands do not change sensor units.

The hardware package wraps these in native API actions of the same names for
Home Assistant, accepting lowercase strings in unit/format/mode respectively.
Invalid strings are rejected without UART transmission. No wire format changes.
