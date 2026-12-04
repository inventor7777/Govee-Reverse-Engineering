# H6057 UART reference

Updated 2026-11-03 from retained stock traces, labeled captures and current
component source. Byte offsets are **zero-based within the payload**, excluding
frame headers/checksum. Command/data bytes are hexadecimal; lengths, ranges and
ordinary numbers are decimal. `BE16/BE32` and `LE16/LE32` specify byte order.
`W` = Wi-Fi/ESPHome MCU; `M` = appliance/sensor controller.

**Evidence:** **I** = implemented/decoded by current source; **T** = traced in
stock code; **L** = confirmed by a labeled live capture/test; **U** = registered
but meaning or product behavior unverified. I/T does not imply a physical test.
Unknown/reserved fields are retained rather than assigned invented semantics.

## Scope and transport

Egg, stock Wi-Fi2.06.02 OTA inspected; installed stock boot capture was2.00.20.
These are Wi-Fi versions, distinct from controllerFW1.00.22/HW3.03.01.
No ESPHome component or full replacement controller implementation exists.

PA14 TX / PA13 RX, **115200 8N1**. Both directions:
`55 01 LEN_LE32 CMD PAYLOAD SUM8`; total N+8; checksum sums preceding bytes.
Stock parser caps payload1024 bytes. Multi-record cloud passthrough path sends
at most 50 records of at most20 bytes. Do not copy purifier/heater55 12/55 10 framing.

## Every currently mapped outer command

| Command | Direction / payload | Meaning | Evidence |
|---|---|---|---|
|41|Separate stock bridge path|Matter/data forwarding, not a general light command|T; detailed payload U|
|81|W→M,identity request|Startup identity, C0response|T; exact request payload not independently captured|
|82|W→M,empty|Full-status request ->C1|T|
|83|W→M,opaque records≤20 bytes each|Passthrough for app/controller-specific operations|T; inner Egg commands U|
|86|W→M,one byte|Power value forwarded unchanged|T; no live command test|
|87|W→M,one byte|Global brightness value forwarded unchanged|T; range not product-tested|
|88|W→M,5 bytes|R,G,B,temperature-high,temperature-low|T; Kelvin range/mode semantics not verified|
|AC|W→M,one byte|Network status wrapper|T; icon values not independently tested on Egg|
|C0|M→W|Controller identity; seen in boot log|T/L; identity field offsets not fully mapped here|
|C1|M→W|Generic light state +opaque additional records|T; fields below|

## C1 status: every mapped header field

| Payload offset | Meaning | Encoding / limit |
|---|---|---|
|0|Header length/start of passthrough|Controls boundary of remaining records|
|1|Report flag|Exact value policy not traced|
|2|Power|Generic bridge field|
|3|Brightness|Generic bridge field|
|4..5|Pact type|BE16|
|6|Mode|No Egg-specific mode names assigned|
|7|Unmapped|Do not copy H60B0 base-mode semantics|
|8|Red|Byte|
|9|Green|Byte|
|10|Blue|Byte|
|11..12|Color temperature|BE16; range/physical meaning unverified|
|header-length onward|Opaque passthrough records|Egg-specific effects/audio/schedule formats untraced|

## Trace locations and remaining work

UART init9B029100; sender9B0239E8; parser9B022ECC; C1parser9B02303C.
Wrappers:power9B023E88,brightness9B023ECC,color9B023F0C,status9B023F98,
network9B023FB8,passthrough9B024058. Cloud dispatch9B01F5C8..9B01F6B8.

[Original detailed trace](private/history/protocol-notes.txt),
[command disassembly](private/uart-command-trace.txt),
[hash-pinned inspector](inspect_firmware.py).

Only this mapped subset is claimed. Audio, scenes, schedules, saved modes and
peripheral firmware were not reversed; user deferred this device. Similar outer
framing to H5106/H60B0 doesn't establish compatible inner commands.
