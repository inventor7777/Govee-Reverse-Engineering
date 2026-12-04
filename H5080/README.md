# Govee H5080 — Single Smart Plug

Current findings, 2026-11-03.

Note: refer to the H5082 images. This and the H5082 are basically identical other than the extra outlet. The flash procedure and Wi-Fi boards are identical

## Support and current behavior

Single smart plug; native ESPHome YAML, no custom appliance UART component.
Hardware/govee-h5080.yaml wraps the common govee-plug.yaml behavior.
GPIOs: relay PA18 active-high, button PA11 active-low, red PA2/blue PA3 active-low.

Blue indicates outlet on; dim red standby; bright blinking red locked-button
feedback. Includes button lock, auto-off, restore behavior and lifetime counters.
No power metrics. See the [server hardware package](/Volumes/config/esphome/ESPHomePackages/Hardware/govee-h5080.yaml).

Full stock 2 MiB backup and vendor OTA 1.00.28 are retained in private/.

## Hardware

| Function | SoC pin | Active level |
|---|---|---|
| Relay | PA18 | High |
| Button | PA11 | Low |
| Red LED | PA2 | Low |
| Blue LED | PA3 | Low |

The hardware wrapper selects pins; the common per-outlet package owns behavior.
No separate appliance UART controller is needed.

The shared `Hardware/govee-plug.yaml` defaults to two indicators. For hardware
with one active-low PWM indicator, pass `govee_plug_single_led: true`, supply its
pin as `govee_plug_red_pin`, and omit `govee_plug_blue_pin`. The single indicator
is full brightness with the outlet on, dimmed with standby enabled, and otherwise
off; locked-button feedback still flashes at full brightness. Existing dual-LED
wrappers need no changes. This option was validated and compiled through ESPHome
MCP for both layouts on 2026-11-10; it has not been uploaded or physically tested.

## Bench backup and serial flashing

Use the [RTL8720CF tool guide](../tools/rtl8720cf/README.md) to probe and back up
the 2 MiB Wi-Fi chip, and to install a complete ESPHome serial UF2 if the
tool accepts its layout. Check the [board-specific download wiring](UART.md#what-uses-uart-on-this-model)
before connecting. Use an image built for this model's outlet and LED mapping.

## Evidence and working rules

[UART.md](UART.md) is the detailed mapped wire reference, including unknowns and
evidence qualifications. Raw captures, firmware, flash records and superseded
notes remain under `private/`; they are intentionally gitignored. Historical
notes are evidence, not a statement of current deployment.

Read the root [AGENTS.md](../AGENTS.md) before device work and
[test notes](../README.md#tests) for host checks. Live YAML and installed components
are under `/Volumes/config/esphome/`; local examples are reference snapshots.
Resolve current device identity through ESPHome MCP before OTA or other network
writes. For serial installations, probe the connected chip and inspect the UF2.
