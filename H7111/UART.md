# H7111 UART reference

Evidence checked 2026-11-12 against stock SW 1.00.31 and owner serial captures.
Offsets below are zero-based payload offsets. Early captures precede an apparent
stock update; see [README.md](README.md). The replacement component is implemented, MCP-compiled and serial-flashed as BLB Fan.
Auto is implemented as a YAML output callback: idle (`0`), speed (`1`–`8`),
or hold (`-1`). The driver sends controlled mode `05` plus speed and separate
power commands; no temperature or threshold is sent to the peripheral MCU.

## Transport

Stock appliance UART is 9600 8N1, PA14 TX / PA13 RX, traced at `9b031af0`.
Console/log UART is separate and was captured at 115200.

```text
Wi-Fi → MCU: 55 13 CMD LEN_H LEN_L PAYLOAD... SUM8
MCU → Wi-Fi: AA 13 CMD LEN_H LEN_L PAYLOAD... SUM8
```

SUM8 is the sum of all preceding bytes modulo 256. Length is big-endian;
frame size is payload length + 6. Command registry at `9b80d2f6`, six bytes per
entry; transmit builder `9b025164`, dispatcher `9b025234`. Heartbeat is scheduled
every 1000 ms (`9b025c58`). F1 can request a status/config exchange in either
direction; never answer with invented all-zero configuration.

## Complete registry and handler coverage

Lengths are the stock registry's outgoing/expected incoming sizes, not a promise
that every generic entry is implemented. Only dispatch-backed commands are
candidate features. Factory operations were not sent in this investigation.

| Command | TX / RX payload bytes | Mapped meaning / evidence |
|---|---:|---|
| 01 | 1 / 1 | Power: 00 off, 01 on; captured and acknowledged |
| 02 | 2 / 2 | Mode, speed; table below; captured and acknowledged |
| 03 | 1 / 1 | Oscillation field; bit 0x40 confirmed; preserve other bits until mapped |
| 04 | 2 / 2 | Shutdown timer in big-endian minutes; dispatcher accepts 0–1440; 0 cancels |
| 05 | 0 / 0 | Generic registry entry; no dispatcher handler found |
| 06 | 1 / 1 | Generic registry entry; no dispatcher handler found |
| 07 | 1 / 1 | Display flags; bit 0x02 is Display Sleep; reply can add 0x80 |
| 08 | 1 / 1 | Generic registry entry; no dispatcher handler found |
| 09 | 1 / 1 | Generic registry entry; no dispatcher handler found; not a verified speed control |
| 10 | 0 / 1 | Generic registry entry; no dispatcher handler found |
| F0 | 1 / 1 | Incrementing heartbeat; payload 00 treated as first heartbeat |
| F1 | 0 / 13 | Status/config request; registry RX size is metadata, not an observed 13-byte F1 body |
| F2 | 8 / 1 | Eight-byte full status received in captures; registry RX size does not describe that actual report |
| F3 | 1 / 0 | Wi-Fi indicator values 0–2 accepted by Wi-Fi dispatcher; off 00 and solid 02 captured |
| F4 | 1 / 0 | Binding sequence, values 0–1 validated; incoming event updates pairing state; physical effects untested |
| F5 | 1 / 0 | Factory test; incoming 01/02 enter/advance vendor test paths; exact panel semantics untested |
| F6 | 0 / 0 | Factory reset notification handler clears several Wi-Fi configurations and reboots; destructive, untested |
| F7 | 1 / 4 | Version selector 01 firmware / 02 hardware; reply selector + major/minor/patch |

Registry request/reply sizes are inconsistent with actual unsolicited status;
validate framing and command-specific observed length rather than blindly using
that table for every received packet.

## Modes and speeds

Command 02 payload is `[mode, speed]`. Dispatcher validates Normal speed 1–8,
with separate handling for special modes. The Wi-Fi app uses different mode IDs:
Normal 1, Custom 2, Auto 3, Sleep 5, Nature 6, Turbo 7. These are not wire IDs.

| Mode | MCU wire mode | Captured setting / reply |
|---|---:|---|
| Normal | 01 | `[01,01]` through `[01,08]`, same reply |
| Nature | 02 | `[02,00]` → `[02,05]` |
| Sleep | 03 | `[03,00]` → `[03,05]` |
| Turbo | 04 | `[04,00]` → `[04,08]` |
| Wi-Fi-controlled Custom/Auto output | 05 | Custom `[05,08]` and `[05,05]` captured; Auto output helper uses same mode |

Mode names for Nature/Sleep/Turbo follow the owner's stated capture order.
Their returned speed values are snapshots, not proof of fixed physical output.
Mode 05 alone does not run a Custom sequence or thermostat inside the MCU.

Examples, including checksum:

```text
Power on:       55 13 01 00 01 01 6B
Power off:      55 13 01 00 01 00 6A
Normal speed 8: 55 13 02 00 02 01 08 75
Oscillate on:   55 13 03 00 01 40 AC
Oscillate off:  55 13 03 00 01 00 6C
Display on:     55 13 07 00 01 00 70
Display sleep:  55 13 07 00 01 02 72
Timer 300 min:  55 13 04 00 02 01 2C 9B
Cancel timer:   55 13 04 00 02 00 00 6E
Wi-Fi solid:   55 13 F3 00 01 02 5E
Wi-Fi off:     55 13 F3 00 01 00 5C
```

## F2 full status

| Offset | Meaning | Qualification |
|---:|---|---|
| 0 | Power 00/01 | Captured and parsed by stock |
| 1 | MCU mode 01–05 | Captured; stock maps to separate Wi-Fi policy mode |
| 2 | Current speed | Captured 1–8; 0 has special Wi-Fi-control handling |
| 3–4 | Remaining shutdown timer, BE16 minutes | Captured 300→299; 0 cancellation acknowledged |
| 5 | Oscillation/control flags | Bit 0x40 on/off captured; stock preserves the complete byte |
| 6 | Display flags | Bit 0x02 desired sleep; bit 0x80 set means display off (owner-confirmed 2026-11-13) |
| 7 | Unmapped/reserved | Captured 00; not interpreted as a fault by inspected dispatcher |

The change detector compares all eight bytes but dispatches fields 0–6.
Display-only changes are removed from its general cloud-status change mask.
For display bit 0x80 set, stock requests icon off; when clear it recomputes the
network icon. The owner confirmed on 2026-11-13 that the inverse of this bit
reports actual Display state; it is not a temporary-wake flag.

## Wi-Fi-side Custom program

Relevant functions: app mode router `9b027014`, Custom parse/store `9b022bd6`,
task handler `9b0271dc`, stage output `9b027180`, policy output helper `9b0250ac`.

The 20-byte app packet uses `33 05 02 ...`; this is not an appliance UART frame.
After those three bytes:

| Field | Description |
|---|---|
| 1 metadata byte | High nibble current stage index 0–2; low nibble additional saved metadata, not fully interpreted |
| Three five-byte stage records | Packed output byte, BE16 configured minutes, BE16 reported remaining minutes |
| Packed output low nibble | Speed; captured 8 and 5 |
| Packed output bit 0x10 | Oscillation enabled; confirmed by generated 03 command |

The setter uses configured durations and computes seconds locally; remaining
duration is regenerated for app readback (rounded up to minutes). It does not
send the complete recipe to the MCU. First two stages count down once per second.
At zero the active stage advances; stage 2 is clamped as the final stage and has
no countdown in that handler. `FFFF` is preserved as an indefinite-duration marker
in app readback. Active-stage edits can reset/reapply a stage; inactive-stage edits
need not emit any UART immediately. Terminal output and transition behavior have
not been physically observed.

Captured recipe changes: first stage 60→360 minutes, speed 8→5, oscillation
off→on; second stage 60→70 minutes. Logs confirm seconds 3599→3598 and
21599→21598. The final inactive-stage edit correctly produced no immediate new
output in the capture.

## Linked thermometer Auto

Auto is Wi-Fi-side policy, not an autonomous MCU thermostat. BLE binding and
advertisement decoding are separate from the appliance UART. Several Govee
thermometer product IDs are supported, including H5106. The fan's reused
`HumiService` names do not mean that its speed policy uses humidity.

`9b022e18` parses six Auto parameter bytes:

```text
start_speed, lower_temperature_BE16, upper_speed, upper_temperature_BE16
```

Temperatures arrive as hundredths of Celsius (range check 1000–4000) and are
stored as tenths. Speed bounds are 1–8. Invalid settings revert to existing
configuration. The Auto loop `9b026c0c` runs from the one-second service thread
and evaluates every fifth call when a valid thermometer reading is available.
It starts with the configured lower speed, selects stepped speeds between the
two temperature boundaries, and uses the upper speed at/above the upper boundary.
Below the lower boundary it debounces several evaluations before requesting off;
an off-state flag participates in restart handling. Temperature calibration is
included. Exact threshold equality, quantization, stale-reading behavior and
restart timing need further verification before cloning the policy.

Capture `h7111-20261112-174720.bin` confirms binding, Auto activation and parameters:
start speed 5, lower 26.10°C, upper speed 8, upper 29.40°C; received temperature
21.5°C, calibration 0. All observed evaluations were below the lower boundary.
The reboot had cleared raw UART logging, so this capture confirms decoded control
logs/BLE input, not the exact emitted Auto frame bytes.

Follow-up `h7111-20261112-175435.bin`, with raw logging restored, confirms:

- Auto initially sends `[05,05]` through command 02, acknowledged unchanged.
- Settings progress from speeds 5/8 and 26.10/29.40°C, to 3/8 and
  23.80/29.40°C, then 3/7 and 23.80/30.50°C.
- Owner's F→C→F unit change resends Auto parameters as 24.00/31.00°C,
  then 23.80/30.50°C; no distinct unit-setting UART command appears.
  The app appears to round/reconvert the displayed thresholds and resend them;
  the wire remains Celsius. Do not infer an MCU Fahrenheit/Celsius selector.
- With measured temperature 21.1°C below all lower thresholds, Wi-Fi sends
  normal power-off command `55 13 01 00 01 00 6A`, acknowledged by the MCU.
  Thus the below-threshold stop is now captured, not just a static inference.
  Intermediate ramp, restart and sensor-loss behavior remain untested.

`h7111-20261112-175549.bin` then lowers the lower threshold to 18.30°C,
with upper 30.50°C, speeds 3/7 and measured temperature 21.1°C. Wi-Fi sends
Power On (01/01), then mode/speed `[05,03]`. The first mode reply still reports
`[05,05]`; a subsequent identical request is followed by `[05,03]`. Keep this
transient mismatch as evidence: an initial command reply need not immediately
equal the requested speed. The policy log reports temperature-per-speed step
3.05°C and current temperature-above-lower 2.80°C, consistent with retaining
speed 3 below the first increment boundary. Restart and base speed are therefore
captured; intermediate/upper speeds and thermometer-loss behavior remain open.
The same capture includes display-sleep traffic; it does not independently
establish whether that was a panel timeout, restoration or another cause.

`h7111-20261112-182307.bin` sweeps the lower threshold from 19.4°C to
10.0°C (67°F to 50°F, one Fahrenheit degree per edit). All 18 settings packets
retain upper threshold 30.5°C and speed bounds 3/7; their app XOR checksums
verify. Measured temperature stays approximately 19.8–19.9°C. Auto restarts
with speed 3, then requests speed 4 at lower threshold 15.5°C: the logged
step is 3.75°C and temperature above lower is 4.40°C. MCU acknowledges
`55 13 02 00 02 05 04 75` with `AA 13 02 00 02 05 04 CA`.
No higher speed request appears. At the final settings the step is 5.125°C
and temperature above lower is 9.8°C, still within speed 4's interval.
Thus one intermediate ramp transition is confirmed; lowering only the lower
threshold also widens the ramp, so it does not exercise the full speed range.
To test the upper output, lower the upper threshold below the measured
temperature while retaining a lower threshold below that upper threshold.

`h7111-20261112-182548.bin` confirms that upper-output case: lower 10.0°C,
upper 18.3°C, speeds 3/7, measured 19.7°C. The settings packet passes its
XOR checksum. Wi-Fi requests `[05,07]` using
`55 13 02 00 02 05 07 78`; MCU acknowledges
`AA 13 02 00 02 05 07 CD`. Both UART additive checksums verify.
Thus base output, an intermediate increment, upper output, below-threshold
power-off and restart have all been captured. Exact boundary equality and
thermometer-loss behavior remain unverified; bench power does not verify
physical motor speed.

`h7111-20261112-182710.bin` changes Auto bounds first from 3/7 to 1/7,
then to 1/8, retaining thresholds 10.0/18.3°C. Both app settings packets
pass XOR checksums. A policy evaluation logs the intermediate 1/7 settings
with measured 19.7°C; the final 1/8 settings are parsed, but this short capture
contains no corresponding speed-8 UART request/reply or subsequent evaluation.
This confirms configuration of the full 1–8 range, not Auto output 8 feedback.

### Thermometer loss (static trace, SW 1.00.31)

Successful advertisement decoding at `9b026544` resets the age counter at
RAM `10007e9e`, rearms the 5000-ms timer (`9b026234`) and sets the valid flag
at counter-base +7. Decode failures do not refresh that counter. The timer
callback `9b0266b0` increments the counter; at 60 callbacks it clears the
valid flag and requests a BLE scan restart. This is a nominal five-minute
stale timeout after the last successfully decoded reading, not an immediate
reaction to losing a radio connection. Earlier scan recovery at counts 3/6
is conditional on a separate scan/address-state flag, not temperature validity.

Auto `9b026c0c` checks that same valid flag every fifth policy tick and returns
immediately when it is zero (`9b026c3e–9b026c44`). The timeout callback does not
send fan power/speed commands. Consequently, once an already-running Auto
session loses valid readings, it retains its last commanded output, including
Off if it had already stopped; it does not select a fallback speed or force
shutdown. During the stale interval it can continue evaluating the cached
temperature. A newly decoded reading sets validity again and permits subsequent
Auto evaluations to resume. Auto's initial lower-speed request precedes its
validity check, so entering Auto without a valid reading is a separate startup
case rather than proof of a loss-time fallback.

Cross-checked against Thumb instructions and shared RAM addresses, rather than
relying only on decompiler variable names. Exact elapsed time, scanner recovery
and physical output on loss/reappearance have not been tested on hardware.

## Local schedules and persistence

App schedule command `33 13 ...` reaches Wi-Fi configuration, not an MCU schedule
command. The Wi-Fi service thread compares local hour/minute and weekday flags,
iterates ten stored schedule slots, and invokes ordinary fan controls on trigger
(`9b02216c` and `9b026f66`). Hence execution is local once configured and clocked;
power-loss clock recovery and internet-disconnected execution have not been tested.

User configuration is stored at flash 0x1F7000. New firmware saves 240 bytes;
earlier captures show 232 bytes. The normal save request `9b022bb4` rearms a
2000-ms timer, whose callback `9b0227ec` writes the block. No ESPHome behavior
should assume the old/new private config layouts are interchangeable.

## Evidence index and next checks

Original captures are preserved byte-for-byte in `private/captures/`:

| Capture suffix | Owner operation |
|---|---|
| 172202 | Power on/off |
| 172311 | Normal, speeds 1–8 |
| 172405 | Oscillation on/off |
| 172505 | Sleep → Nature → Turbo |
| 172656 | Display on/off |
| 172845 | Set 5-hour shutdown timer |
| 172927 | Timer decrements to 299, cancel |
| 173058 | Scheduled-action settings |
| 173250 | Custom activation and stage edits |
| 174720 | Thermometer binding and Auto activation |
| 175435 | Auto threshold/speed edits, F→C→F, below-threshold power-off |
| 175549 | Lower threshold 18.3°C, Auto restart and eventual speed 3 feedback |
| 182307 | Lower threshold swept 67→50°F; Auto speed 3→4, upper threshold unchanged |
| 182548 | Upper threshold lowered to 65°F; Auto speed 7 requested and acknowledged |
| 182710 | Auto speed bounds changed to 1–8; capture ends before speed-8 feedback |

All filenames have prefix `h7111-20261112-` and suffix `.bin`. Additional captures
without an owner operation label remain preserved without assigning semantics.
Interleaved console output can split hex dumps; do not call truncated text a bad
wire checksum. Verified complete frames have valid additive checksums.

Before further command captures after reboot, GoveeShell: `log print 4`, then
`log enable mcu`. Runtime debug masks do not persist reliably.

Remaining optional captures: display sleeping/woken, short Custom transitions/
final behavior, and panel-originated changes. The Auto base/intermediate/upper
output and stop/restart are already captured; loss behavior is statically traced. No mains-powered test is required merely to capture
the Wi-Fi-generated protocol. Physical behavior remains separate evidence.

## Replacement implementation coverage

- 01/02/03: native fan power/eight speeds/presets/oscillation, bounded retry for
  the captured stale speed acknowledgment; panel reports do not echo commands.
- 04: native shutdown timer number, minutes, including cancellation/countdown.
- 07: Display Sleep switch with native restore modes; bit 0x80 is inverted
  for the enabled-by-default Display binary sensor (`mdi:monitor`). YAML indicator
  policy follows Display directly, independently of fan power.
- F0/F1/F2/F7: heartbeat/status exchange and version query/readback. A received
  F1 is answered only with a recent real eight-byte status, never guessed zeros.
- F3/F4: write-only Wi-Fi/binding action; incoming F4 notification can emit an
  event. No automatic pairing policy is hidden in the driver.
- F5: explicit raw test-mode action and incoming test notifications; never called
  automatically, no test commands sent during implementation.
- F6: incoming event only. Stock's destructive Wi-Fi reset routine is not copied
  into ESPHome; no evidence establishes a safe outgoing F6 reset command.
- Generic 05/06/08/09/10 slots without dispatch handlers are not fake controls.
- Custom stage sequencing and Auto temperature policy are YAML callbacks. Local
  schedules are omitted; native time `on_time` automations can provide scheduling.
  Direct thermometer BLE binding is not implemented.

All implementation source and reusable contract documentation live at
`/Volumes/config/esphome/Components/govee/h7111_fan/`. The model YAML reference
and firmware evidence remain in this workbench.
