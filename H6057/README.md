# Govee H6057 — Egg

The Egg runs stock firmware. An RTL8720CF handles Wi-Fi and a separate
controller handles lighting, audio and saved effects. There is no replacement
ESPHome component for this model in the workbench.

The stock log records Wi-Fi hardware 1.02.00 / firmware 2.00.20 and controller
hardware 3.03.01 / firmware 1.00.22. Wi-Fi OTA 2.06.02 is under `private/`
and contains the application only.

Use the [RTL8720CF tool guide](../tools/rtl8720cf/README.md) for Wi-Fi flash
backup and serial installation at **115200 baud**. Confirm the chip revision and flash size before
using it on this board. See the [UART reference](UART.md) for the bridge and
the partially mapped lighting/audio commands.
