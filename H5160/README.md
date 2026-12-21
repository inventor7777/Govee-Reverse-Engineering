# Govee H5160 — Three-Outlet Smart Plug

The RTL8720CF revision 3 drives three relays, three channel indicators and two
status LEDs. The [ESPHome hardware package](/Volumes/config/esphome/ESPHomePackages/Hardware/govee-h5160.yaml)
uses the shared relay and single-indicator packages for each outlet. Each outlet has its own
button lock, auto-off, restore policy, standby brightness and lifetime counters.
The two status LEDs are independent monochromatic lights.

## GPIO assignments

Channel numbering follows the stock firmware. Match the channels to the sockets
on your unit before labeling them.

| Channel | Relay, active high | Channel LED, active low | Button, active low |
|---|---|---|---|
| 1 | PA2 | PA11 | PA9 |
| 2 | PA10 | PA17 | PA19 |
| 3 | PA18 | PA3 | PA7 |

Status LEDs A and B are active low on PA12 and PA4 respectively. The stock
firmware releases JTAG before using PA2–PA4. The pin map comes from stock slot 1
(1.02.00). [Firmware inspection](inspect_firmware.py) and the
[Ghidra setup](ghidra/H5160Setup.java) reproduce the trace.

## Backup and installation

Use the [RTL8720CF tool guide](../tools/rtl8720cf/README.md) for Wi-Fi flash
backup and serial installation at **115200 baud**. The console/download connection is PA16 TX and PA15 RX.
The `$8710c>` prompt is the ROM console. The documented unit needed a separate
handoff into download mode. The working private script is
`private/enter_rom_downloader_v2.py`. Require a valid ping and chip identity
after the downloader banner. The handoff log is in
`private/serial-sessions/20261202T183549Z-single-connection/`.

The original unit's 2 MiB dump is `private/h5160-full-backup-20261103-160136.bin`.
Use a same-unit backup for restoration. On a second unit, the serial install
passed readback, but the ROM reset hit a flash initialization error. The boot
log and write plan are in `private/serial-sessions/20261202T185231Z-s45p7yj_/`.
The next diagnostic for that unit is a cold boot.

- [UART reference](UART.md)
