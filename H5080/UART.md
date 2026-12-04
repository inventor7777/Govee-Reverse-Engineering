# H5080 UART reference

Updated 2026-11-03 from retained stock traces, labeled captures and current
component source. Byte offsets are **zero-based within the payload**, excluding
frame headers/checksum. Command/data bytes are hexadecimal; lengths, ranges and
ordinary numbers are decimal. `BE16/BE32` and `LE16/LE32` specify byte order.
`W` = Wi-Fi/ESPHome MCU; `M` = appliance/sensor controller.

**Evidence:** **I** = implemented/decoded by current source; **T** = traced in
stock code; **L** = confirmed by a labeled live capture/test; **U** = registered
but meaning or product behavior unverified. I/T does not imply a physical test.
Unknown/reserved fields are retained rather than assigned invented semantics.

## What uses UART on this model

This plug's relay/button/LEDs are driven directly by the Wi-Fi MCU GPIOs.
There is **no mapped inter-board appliance UART protocol** and no 20-command
purifier/heater status block. Do not send those device frames to the console.

| Interface / mapped operation | Pins / format | Status / evidence |
|---|---|---|
|Realtek logger / GoveeShell|UART2 PA16TX/PA15RX;115200 8N1 in these sessions|Text console, vendor shell; availability varies by boot mode|
|ROM download link|Same adapter TX/RX path when strapped into download|Binary/text Realtek ROM tool protocol, confirmed by chip identity and flash reads|
|Download enable|PA0 strap; some boards also require PA13high|Board-specific labels/pads; not a universal UART command|
|Chip identity read|ROM register400001F0|RTL8720CF-family value40000533 observed in these sessions|
|Flash-interface read|ROM register40000038, bits 6..5|Interface1 observed for SPI flash|
|Read / hash / write|ltchiptool AmbZ2 ROM operations|Not runtime plug commands; keep full backups and per-unit sectors|
|WDTRST|ROM tool command used by some bench flashers|Reset/read-cache behavior differed; not a GoveeShell download guarantee|

### Runtime state

There are no mapped UART relay/LED/status payloads to tabulate. Native GPIO
mappings and polarity are in [README.md](README.md) and [README.md](README.md).
GoveeShell console commands were not captured exhaustively, so no complete shell
command dictionary is claimed. Vendor password/access notes remain private.

ROM upload protocol details are provided by ltchiptool rather than a new Govee
control implementation; full ROM opcode coverage is outside this runtime map.
Individual serial observations, hashes and firmware images stay under private/.
