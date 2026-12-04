# H5160 UART reference

Updated 2026-11-03 from this unit's ROM console/download captures and offline
stock application trace. Pin names refer to the SoC, not PCB header labels.

The mapped relays, LEDs and buttons use native GPIOs; see the
[pin map and code evidence](README.md#stock-peripheral-mapping). There is no
mapped inter-board appliance UART protocol, relay command frame, or peripheral
status payload. Other Govee models' UART commands do not apply to this console.

| Interface / operation | Pins / format | Evidence / limits |
|---|---|---|
| ROM debug console | UART2 PA16 TX / PA15 RX, 115200 baud | `$8710c>` prompt captured on this RTL8720CF revision-3 unit |
| ROM downloader | Same UART2 pins and baud | Banner explicitly reports `tx=16,rx=15`; paced `ping`, chip identity, full flash read and ROM hashes succeeded |
| Console-to-downloader entry | Captured ROM routine `0x11C2D` | Entered through a verified-empty RAM command slot; unit/revision-specific guarded script remains private |
| Flash read / hash / write | Realtek ROM downloader operations via ltchiptool | Bench tooling only; preserve complete backup and unit-specific sectors |

The debug prompt and true downloader are different modes. A reset-vector jump
and a tested SDK helper did not establish the downloader in these sessions.
No accessible download strap/pad has been physically identified on this board.

A revised direct-ROM handoff was verified on 2026-12-02 using one serial
connection throughout, the complete banner followed by a one-second settling
interval, and plain `ping\n` commands. The first ping received no reply; the
second returned `ping`, followed by a successful ltchiptool ping and chip-ID
read. The banner occurs before UART and shell initialization finish, so it is
not sufficient proof of a working downloader. This successful attempt does not
isolate why earlier handoffs stalled. The guarded script and session evidence
are linked from the [serial-access notes](README.md#serial-access-and-preservation).
The general serial workflow and preserved evidence are in
[README.md](README.md#serial-access-and-preservation).

The stock runtime console command set has not been exhaustively traced.
Firmware strings and SDK UART routines alone do not establish another connected
peripheral. Dumps, transition scripts, credentials and raw serial logs stay in
`private/`.
