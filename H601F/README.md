# Govee H601F Recessed Downlight 2

## Hardware

- ESP32-C3-family controller with 4 MiB flash; ESPHome board target
  `esp32-c3-devkitm-1`, using ESP-IDF.
- Two Sunmoon SM18635E five-channel drivers for the RGB and tunable-white main light.
- A separate 42-pixel addressable GRB ring.
- A shared, active-high LED power enable.

## ESPHome configuration

[govee-h601f.yaml](govee-h601f.yaml) contains the board, driver, calibration,
power supply, and two independent lights: RGB/CCT main light and RGB ring.
Both lights restore their previous state, defaulting to off before a state has
been saved. Add network and service configuration in your own device YAML.

## GPIO assignments

| GPIO | Function |
|---|---|
| GPIO1 | SM18635E data |
| GPIO5 | Shared LED power enable, active high |
| GPIO10 | Addressable ring data |
| GPIO20 / GPIO21 | UART RX / TX |

## Backup and installation

Use **115200 baud** over the RX/TX pads. The published H601F conversion holds
pad A0 low at startup to enter the serial bootloader. Save a full 4 MiB backup
from the unit before installing ESPHome. Later updates can use native ESPHome
OTA if it is included in the installed firmware.

See the [H601F conversion](https://github.com/mathewspete/wled-h601f-sm18635e)
for the board procedure and the [lighting trace](docs/DEVELOPMENT.md#lighting-trace)
for the stock output implementation.

## Main-light channels

| Light output | SM18635E channels |
|---|---|
| Red | `[0, 5]` |
| Green | `[1, 6]` |
| Blue | `[2, 7]` |
| Warm white | `[3, 4]` |
| Cold white | `[8, 9]` |

Channels follow chip order and R/G/B/W/Y port order. The white outputs use paired
W/Y ports on each chip. Current gains are 21/21/21/32/32 for R/G/B/W/Y.
