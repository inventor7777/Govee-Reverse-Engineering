# Govee H60B0 — Uplighter Floor Lamp

ESPHome replaces firmware on the 4 MiB RTL8720CM Wi-Fi module. The retained
1 MiB FR8018HD controller handles lighting, motor, audio effects, buttons and BLE.
The Realtek flash identifies as Zbit ZB25VQ32-family SPI NOR (JEDEC `5E 40 16`).

The component exposes a master light, projector, downlight, eight RGB ring
segments, motor speed, music, scene and DIY actions, timers and wake/sleep
controls. The master restores remembered sections. Turning on a child from
global off selects only that child. DreamView, controller OTA and saved panel
presets are outside the component's scope.

## Backup and installation

Use **115200 baud**. The Wi-Fi target is `generic-rtl8720cm-4mb-1712k`.
The private Wi-Fi tools are `private/backup_flash.py` and
`private/flash_esphome.py`. The Wi-Fi installation and both full flash backups
are recorded under `private/`. Older artifacts may use the name H6080.

The [FR8018HD tool notes](freqchip/README.txt) cover read-only controller backup
and offline fixtures. On the Realtek board the pad marked `UART 0 TXD` is PA13,
the Wi-Fi module's **receive** pin on the controller link.

- [Component configuration](/Volumes/config/esphome/Components/govee/h60b0_uplighter/README.md)
- [UART reference](UART.md)
