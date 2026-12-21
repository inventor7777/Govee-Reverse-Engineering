# Govee H7162 — Diffuser

The Realtek runs the 25-pixel GRB light directly. The separate controller
handles mist and appliance inputs. The ESPHome configuration exposes an
addressable light, Off/Low/High mist, Power, Indicator Sleep and Uncover to Stop,
plus lid and water warnings. The mode button cycles native light effects.
There is no shutdown timer entity. Audio controls are optional.

- [Component configuration](/Volumes/config/esphome/Components/govee/h7162_diffuser/README.md)
- [Addressable LED driver](/Volumes/config/esphome/Components/realtek_spi_led_strip/README.md)
- [Diffuser configuration](/Volumes/config/esphome/govee-h7162.yaml)
- [UART reference](UART.md)

## Bench wiring

| Board label | Connection |
|---|---|
| RST | PA0 download-mode strap |
| IO2 | Adapter RXD |
| IO15 | Adapter TXD |
| RXD | PA13 controller-link input |
| GND / 3V3 | Ground / 3.3 V |

The pad labeled RST is the download strap. IO2 and IO15 are the working console
pair. Use the board labels when connecting.

## Backup and installation

Use the [RTL8720CF tool guide](../tools/rtl8720cf/README.md) for Wi-Fi flash
backup and serial installation at **115200 baud**. The stock Wi-Fi OTA 1.00.06 is
`private/h7162-sw1.00.06-ota.bin`. The full 2 MiB backup is in
`private/backup-sessions/20261115T032208Z-4wem3wgo/`. The ESPHome install
report and boot capture are in `private/flash-sessions/20261117T000614Z-fujljxlf/`.
