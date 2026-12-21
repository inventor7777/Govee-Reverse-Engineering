# Govee H5127 — Presence Sensor

ESPHome runs on the RTL8720CF and uses separate Hi-Link radar and NiCera PIR
drivers. The radar is in the LD1125H family and reports firmware
`RKB1125FS2 BW800M V1.0.0 20250421`. The PIR can is marked
`350 / NiCERA / 46BF`. The driver uses the NP624M-F interface, and the exact
part number is still unknown.

| Function | SoC pins |
|---|---|
| Radar | PA14 TX / PA13 RX |
| PIR | PA2 Serial_In / PA3 Direct_Link |
| Button | PA18, active low |
| Status LED | PA4, active low |

YAML throttles distance and strength updates. Realtek PWM can leave the status
LED faintly lit.

## Backup and installation

Use the [RTL8720CF tool guide](../tools/rtl8720cf/README.md) for Wi-Fi flash
backup and serial installation at **115200 baud**. The stock backup is in `private/`. Successful installation
and resume logs are under `private/flash-sessions/` in
`20261114T023502Z-gxfzvpi6/` and `20261114T024904Z-8xt4ecxo/`.

- [Radar driver](/Volumes/config/esphome/Components/hi_link_ld1125h/README.md)
- [PIR driver](/Volumes/config/esphome/Components/nicera_np624m/README.md)
- [UART reference](UART.md)
