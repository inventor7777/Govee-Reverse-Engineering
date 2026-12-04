# H7162 UART reference

Static trace of stock Wi-Fi 1.00.06 OTA on 2026-11-14, plus three owner-provided
9600-baud frames from running 1.00.05. `W` = Wi-Fi MCU; `M` = peripheral MCU.
Offsets below are file offsets in `private/h7162-sw1.00.06-ota.bin`, not flash
addresses. Static decoding is distinguished from physical confirmation.

## Electrical interface and framing

Stock initialization at `0x42C74` sets **PA14 TX / PA13 RX, 9600 8N1**.
The separate console/download UART is 115200; board-pad wiring is in README.

| Direction | Frame |
|---|---|
| W → M | `55 11 CMD LEN_H LEN_L PAYLOAD SUM8` |
| M → W | `AA 11 CMD LEN_H LEN_L PAYLOAD SUM8` |

Length is BE16. SUM8 is the additive sum of all preceding bytes modulo 256,
not XOR. The receiver accepts at most 20 payload bytes (`0x2E498`); frames are
N+6 bytes. The outgoing builder at `0x2CD24` sets length high byte to zero.
The sender waits 90 ms after each queued packet (`0x2E6D4`).

## Complete command registry and traced handlers

Table at `0xB6DA6`: 14 six-byte entries, command/padding/TX-length/reply-metadata.
These sizes are stock metadata, **not reliable requirements for actual replies**.
In particular, F2 metadata says nine bytes, but the handler consumes five and the
owner captured five. A future driver must validate actual command payloads.

| Command | TX / reply metadata bytes | Traced behavior |
|---|---|---|
| `F0` | 1 / 1 | Rolling heartbeat. Incoming zero is logged as first heartbeat; nonzero as next. |
| `F1` | 0 / 9 | Status request. Received request has a generic nine-byte status-send path; this does not prove the sidecar sends nine. |
| `F2` | 9 / 0 | Actual five-byte status consumed from M; see fields below. |
| `F3` | 1 / 0 | Wi-Fi icon/network-state command; W validates values 0–2. Physical patterns untested on H7162. |
| `F4` | 1 / 0 | Binding notification; W validates 0–1. Physical effects untested. |
| `F5` | 1 / 0 | Factory-test notification; W accepts 0–4 and 0x10–0x13. Incoming 1/2 enter vendor test routines. Not tested. |
| `F6` | 0 / 0 | Incoming factory-reset notification invokes lighting/reset/cleanup routines. Not tested; do not treat as a harmless query. |
| `F7` | 1 / 4 | Version query: selector 1 firmware, 2 hardware. Reply `[selector,major,minor,patch]`. |
| `F8` | 1 / 1 | PCBA test: W accepts 0–4; incoming 1/2 invoke test routines. Not tested. |
| `01` | 1 / 1 | Appliance power, 0/1; feedback updates cached power. |
| `02` | 4 / 4 | `[mode, mist_level, music_id, volume]`; see below. |
| `03` | 2 / 2 | Generic shutdown delay BE16; Wi-Fi validates 0–1440. Receive handler updates Wi-Fi countdown bookkeeping. No concrete application sender found; tested write received no reply. See trace below. |
| `05` | 1 / 1 | Indicator/display setting: 0 off, 1 on; matching one-byte MCU replies captured. Exact sleep/wake policy and status-bit linkage remain unverified. |
| `06` | 1 / 1 | Uncover to Stop: 0 disabled, 1 enabled, verified app toggle and matching replies; reply updates status bit 5. Not the lid-open warning itself. |

F7 owner captures decode as firmware **1.00.08** and hardware **1.00.01**:
`AA 11 F7 00 04 01 01 00 08 C0` and
`AA 11 F7 00 04 02 01 00 01 BA`.
These numeric sidecar versions are separate from the build identifier
`2021.12.27.DR` and Wi-Fi version 1.00.05.

### Mode / mist / audio (`02`)

Handler `0x2D9AE`; outgoing validation/cache helper `0x2CBBC`.

| Byte | Meaning | Stock validation |
|---|---|---|
| 0 | Mode/context tag | `F1` manual/DIY bank, `F2` scene-preview bank, `FF` independent output update; see trace below |
| 1 | Mist level (`shift` in stock logs) | 0–2 |
| 2 | Music track ID | 1–22 |
| 3 | Volume | 0–100 |

Invalid level/track/volume retain the previous cached field before transmission.
Incoming four-byte replies are logged as mode/shift/music/volume. These ranges
are proven software acceptance, not proof every music ID produces sound.

Scene-selection capture `private/captures/h7162-20261116-171058.bin`
(2026-11-16; scene names not supplied) sends these `02` payloads in order:
`F2 02 0A 64`, `F2 00 0C 64`, `F2 00 01 50`, `F2 00 0E 64`,
`F2 00 01 50`. Matching four-byte replies are present for each; transmitted
frame checksums verify. These fit the traced mist/track/volume fields
(levels 2/0, tracks 10/12/1/14/1, volumes 100/100/80/100/80).
The mode byte `F2` selects the scene-preview context, not an individual scene ID.
This payload byte must not be confused with the outer full-status command F2.

No LED pixel stream or per-scene lighting recipe appears on sidecar UART in
this capture. Lighting is rendered locally on Realtek; scenes can still apply
mist/audio settings to the peripheral through command 02. The console also
logs `get_all_area_work_time: Invalid argument, lum_effect_param = ->00000000`
once; this alone does not prove a scene failed visually.

Mist-control capture `private/captures/h7162-20261116-171453.bin`
(2026-11-16) begins with the owner changing Low → High, then further changes
whose UI sequence was not retained. Command 02 payloads are, in order:
`FF 02 01 50`, `FF 01 01 50`, `FF 00 01 50`, then `FF 01 01 50`
three times. Each has matching feedback; all parsed TX/RX checksums verify.
Thus the mist field sequence is `2 → 1 → 0 → 1 → 1 → 1`.
The first operation establishes High=2; Low=1 and Off=0 fit the other values
and the two-level/off control, but their individual UI operations were not
separately labeled. Mode `FF` remains constant during these direct mist edits;
it is the independent-output update tag traced below. Track=1, volume=80 stay
unchanged throughout.

The owner added a **mist-specific timer at the end**. No command 03 or duration
appears on sidecar UART: only command 02 and heartbeats occur. This is consistent
with the statically traced Wi-Fi-side fog countdown, not evidence of an MCU
mist-timer command. The configured duration and eventual expiry are not captured.

### Mode/context byte trace (1.00.06, 2026-11-16)

The leading byte is not a mist speed or the LED effect ID. The Realtek owns
the mode selection and lighting recipe separately. Command 02 carries a
mode/context tag alongside explicit mist, track and volume values.

| Value/path | Meaning and evidence |
|---|---|
| `F1` | Manual/DIY configuration bank. `Govee_DevService_DeviceMode_Set` logs `GOVEE_DEV_MODE_DIY2` at `0x39354`, sets the main cached mode to F1 (`0x3935A` → `0x3834C`), and changes per-function settings through `Govee_DevService_DiyParam_Set` (`0x383A8`). Full DIY startup at `0x37B34` explicitly constructs `[F1, mist, track, volume]`. |
| `F2` | Current scene/preview configuration bank. The scene application path `0x39200` sets the main mode and active-scene context to F2 (`0x39252`–`0x39274`). `0x391B4` constructs `[F2, enabled_mist_or_0, track, enabled_volume_or_0]`. Scene lighting is configured locally through the renderer after this write. `0x393AC` logs `GOVEE_DEV_MODE_SCENE be instand preview`; it restores a selected saved recipe or this F2 preview bank. |
| `FF` | Independent/partial output update tag used while keeping the Wi-Fi-side configuration context. Manual per-function changes call `0x37970`, which builds `[FF, enabled_mist_or_0, track, enabled_volume_or_0]`. Mist/audio timer expiry at `0x37840` also starts with FF and disables only the expired output in the tuple. This is not a user-selectable physical mode. |
| Saved recipe | `0x37F08` / `0x38938` use a selected 65-byte recipe record. Its first byte (`record+0x58`) is forwarded as the tuple's context tag; separate record fields specify mist/audio and local LED effects. Slot index and transmitted tag must not be assumed identical. Exact named recipe enumeration is unnecessary for independent mist/light controls. |

The distinction between cached mode and wire tag is deliberate: the main mode
setter at `0x3834C` writes `device+5`, while outgoing `uart_data_check`
(`0x2CC04`) copies the tuple tag into a separate scratch/cache at `10000699`.
It passes the tag through unchanged and validates only the remaining three
fields. The five-byte F2 handler separately preserves `device+5` when copying
peripheral status (`0x2D278`–`0x2D288`), so a zero wire mode in an F2 report must
not override the Wi-Fi-owned configuration mode.

Manual mist control can therefore follow stock's proven path: send command 02
with `FF` and level 0/1/2, preserving the desired audio fields. The capture has
matching replies for all three levels. Do not claim that the peripheral ignores
FF or that it never affects internal behavior: its own firmware has not been
dumped. What is established is that stock uses FF for direct settings and timer
shutdown, with no lighting recipe encoded in this UART tuple.

Private repeatable disassembly: `private/analysis/mode-byte-trace.txt`,
`mode-manual-settings.txt`, `mode-scene-and-dispatch.txt` and
`mode-app-dispatch.txt`. Seven key instructions were checked against the OTA
image with Capstone. No live command or device change was needed for this trace.

### Five-byte full status (`F2`)

Handler `0x2D1E0` compares five bytes, copies four plus one warning byte into
its device cache, and processes changes. All offsets are zero-based payload.

| Field | Interpretation | Evidence / limit |
|---|---|---|
| byte 0 | Appliance power | Cached as `power`; 01 command validates 0/1 |
| byte 1 | Mode field | Cached as `mode`, **but F2 handler restores its previous value after copying**; don't assume this is authoritative mode feedback |
| byte 2 | Function / mode-button request | Value 1 invokes Wi-Fi mode-switch handling, then cached value is cleared to 0 |
| byte 3 bit 7 | `display on` | Sleep setting: set when indicator disabled, clear when enabled; owner command-05/status capture 2026-11-16 |
| byte 3 bit 6 | `display state` | Named separately by stock; owner observes temporary-wake behavior, as on H7123 |
| byte 3 bit 5 | Uncover-operation setting | 06 feedback explicitly sets/clears this bit |
| byte 3 bits 0–4 | Unmapped | Preserve; do not borrow other models' definitions |
| byte 4 bit 1 | Need Water | Explicit stock warning extraction at `0x2C710` |
| byte 4 bit 0 | Uncover / lid removed | Explicit stock extraction at `0x2C710`; magnet removal/replacement capture confirms set/clear |
| byte 4 bit 7 | Internal event classification | Used at `0x2C628` to select an internal event classification; physical meaning unverified |
| byte 4 bits 2–6 | Unmapped | Not established as faults |

Owner capture: `AA 11 F2 00 05 00 00 00 20 01 D3`.
It reports power 0, function 0, uncover-operation enabled and uncover warning.
It does **not** establish a display-on state: 0x20 is bit 5, not bit 6/7.
No filter, air-quality, humidity or temperature measurement is present in these
five bytes. No timer remaining field has been established.

### Indicator-light app capture (2026-11-16)

Owner-labeled capture `private/captures/h7162-20261116-170733.bin` contains
the indicator setting switched off, then on. The console explicitly logs
`Now App Send DisPlay Off` before the first command.

| Operation | W → M | M → W |
|---|---|---|
| Off | `55 11 05 00 01 00 6C` | `AA 11 05 00 01 00 C1` |
| On | `55 11 05 00 01 01 6D` | `AA 11 05 00 01 01 C2` |

All checksums verify. Each exchange is followed by Wi-Fi state
`55 11 F3 00 01 02 5C`. There is no F2 report in this capture, so it does not
resolve whether byte 3 bits 6/7 describe desired state or temporary waking.
The command concerns the panel indicator setting, separate from the Realtek's
25-pixel RGBIC output. A flash write to `0x1F8000` of 1232 bytes follows; this
does not by itself establish which setting fields were persisted.

### Lid-magnet capture (2026-11-16)

In `private/captures/h7162-20261116-172204.bin`, the owner moves the lid magnet
away from the PCB, then returns it. The peripheral emits:

| Operation | F2 payload | SUM8 | Stock interpretation |
|---|---|---|---|
| Magnet removed | `01 00 00 20 05` | `D8` | Uncover=1, Need Water=0 |
| Magnet returned | `01 00 00 20 04` | `D7` | Uncover=0, Need Water=0 |

Both checksums verify. Only warning bit 0 changes; bit 2 remains set in both
states and is **not established as a fault**. Power stays on, function stays
zero, and both display bits stay zero. Stock logs `PUSH_DEVICE_SEPARATION` on
removal. Its cached mode is 241 despite wire mode zero, consistent with the
F2 handler preserving Wi-Fi-side mode.

The owner observes an indicator switching between white and red during this
test. There is no outbound UART command in the capture. The traced warning
handler (`0x2D4D6`) updates warning/cloud/BLE state; `0x37428` requests a cloud
push for water/lid warnings. No indicator-color command was found on that path.
This supports peripheral-local indicator behavior, but direct hardware ownership
is still unproven: lack of UART TX alone cannot exclude a Realtek GPIO output.
No water-state experiment was performed; its bit remains statically mapped only.

### Uncover to Stop setting (2026-11-16)

Owner capture `private/captures/h7162-20261116-172651.bin` switches the app's
**Uncover to Stop** from enabled → disabled → enabled. The two transmitted
commands and matching replies are:

| Setting | W → M | M → W |
|---|---|---|
| Disabled | `55 11 06 00 01 00 6D` | `AA 11 06 00 01 00 C2` |
| Enabled | `55 11 06 00 01 01 6E` | `AA 11 06 00 01 01 C3` |

All checksums verify. This establishes the setting's polarity and feedback,
not the actual stopping behavior on a disassembled unit. There is no full-status
packet in this capture; linkage to byte 3 bit 5 comes from the static handler.

Wi-Fi indicator control uses the same management-command family as the other
Govee appliances: F3 accepts 0–2, F4 binding accepts 0–1. Connected state
`F3 02` was captured after both indicator-light changes. Blink/off/binding
patterns and their interaction with this model's display setting are not yet
physically confirmed; do not assume another model's sleep policy applies.

## Heartbeat and startup

Timer descriptor at RAM `100006A0` (image `0x440`) has a 1000 ms repeating
heartbeat callback (`0x2DF14`). After synchronization, its counter sends F0
approximately every fifteenth callback. This differs from heaters that transmit
F0 each second. Startup sends version selectors 1/2 and a status request, and
uses F5 00/04 based on the factory-state predicate. These startup factory bytes
must not be assumed harmless from another model's test behavior.

## What lives on which processor

- Peripheral UART carries power, mist/audio output, display/uncover options,
  status, warnings and version/test traffic.
- Realtek contains a local RGBIC renderer. `0x2FF3C` allocates per-pixel RGB
  buffers; initialized configuration at RAM `10000780` (`0x520`) sets 25 pixels.
  `0x2FC48` initializes SPI with a requested 6 MHz clock; `0x300F4` expands color bytes to encoded
  bits and sends the SPI buffer. This is an addressable-LED-style output path,
  **not an RGB color command in the sidecar UART registry**. The traced output
  is PA4 / SPI0 MOSI; PA20 MISO, PA3 clock and PA2 select are initialized too.
  `spi_format(..., 7, 0, 0)` selects seven-bit master mode 0. Zero/one symbols
  C0/F8 become low-seven-bit 40/78 (`1000000` / `1111000`). At a nominal 6 MHz,
  bit cells are 1.167 us, with zero high 0.167 us and one high 0.667 us.
  These are calculated timings; actual divider rounding and inter-frame timing
  remain unmeasured. Branch `0x2FC8C` emits GRB and scales green to 60%.
  The LED chipset is unidentified. The experimental `realtek_spi_led_strip`
  driver uses these settings with an explicit 300 us reset interval, which is
  a driver choice rather than a traced stock constant.
- The Wi-Fi application separately maintains fog/music/RGBIC countdowns.
  `0x376E4` loads three configured minute values, multiplies each by 60, and
  treats 0xFFFF as unlimited. A generic UART shutdown command also exists;
  its interaction with these application timers is not yet proven.
- Function-change reports can ask the Wi-Fi application to switch modes.
  Replacing Wi-Fi firmware may therefore need explicit panel-event handling,
  rather than only forwarding commands.

## Comparison with other models

Same outer style as H7111/heaters/purifiers: 55 outbound, AA inbound, BE length,
SUM8, PA14/PA13 at 9600, F0–F8 management family. Device byte is **11**, versus
12 on purifiers, 10 on heaters and 13 on H7111. The command meanings/status
layout differ: 02 is a four-field mist/audio tuple, 03 is a two-byte delay,
and 05 is display rather than purifier child lock. Do not reuse another driver
by changing only its device byte.

## Evidence and next captures

Private disassembly and repeatable Capstone helper are under `private/analysis/`.
Code XIP address = file offset + `0x9AFFC000`; string pointers resolve with
`0x9B758000`; initialized RAM at image `0x220` maps to `0x10000480`.

Useful labeled captures: each mist level; each named mode; music selection and
volume; display setting then panel wake/sleep; a short shutdown timer and cancel;
lid lift/replace. Capture RGB color/effect changes on the console too, but expect
those to remain local to Realtek rather than appear as sidecar UART commands.
No live commands, flash changes or factory tests were performed for this trace.

## ESPHome implementation coverage (2026-11-16)

Authoritative hub/platform driver:
`/Volumes/config/esphome/Components/govee/h7162_diffuser/`.

| Wire feature | ESPHome interface / behavior |
|---|---|
| F0 | Startup counter 0, then rolling heartbeat every 15 seconds |
| F1/F2 | Native bounded polling; actual five-byte full status; 30-second full-status timeout |
| F3/F4 | Write-only `govee_h7162.wifi_icon` action; no icon-state cache |
| F5/F8 | Explicit `test_mode` / `pcba_test` actions; never automatically initialized |
| F6 | Incoming `controller_event` factory_reset notification only; no invented outgoing reset |
| F7 | Firmware/hardware text sensors; query missing versions at polling |
| 01 | Power switch, native restore support, feedback-only publication |
| 02 | Off/Low/High mist select; complete `set_output` action; optional track/volume numbers with audio:true |
| 03 | Not exposed; unsupported Shutdown Delay number removed after static trace and unanswered live write |
| 05 | Indicator Sleep switch: On writes 00, Off writes 01; command-05 feedback and F2 byte3 bit7 supply state |
| 06 | Uncover to Stop switch, native restore support; full-status bit5 / command feedback |
| F2 byte2 | Mode Button press event; YAML chooses its effect/mist policy |
| F2 byte3 bit6 | Indicator Temporarily Awake binary sensor, following the owner’s observed temporary-wake behavior |
| F2 warning bits0/1 | Lid / Water Low binary sensors; unknown bits not labeled faults |

Lighting uses `realtek_spi_led_strip` independently. Named recipes, local
mist/music/light timer policy and scene context belong in YAML, not this protocol
driver. Unknown output settings stay unknown until command-02 feedback; no
speculative zero-length output query or synthetic F2 status is sent. An incoming
F1 requests a fresh peripheral status rather than fabricating its untraced
nine-byte Wi-Fi response. Source, validation and host tests do not replace the
pending reassembled-device test. No flash/OTA performed for this implementation.

### Stock Wi-Fi indicator policy (1.00.06 trace, 2026-11-16)

`Govee_NetDisplay_DisplayCurrentNetwork` at `0x24540` selects F3 state 2
when its MQTT-connected helper (`0x23E3C`) or Wi-Fi-connected helper (`0x3FC48`)
is nonzero. Without connectivity it selects connecting state 1 in its connection
attempt path, or off state 0 otherwise. `Govee_NetDisplay_WifiStatus_Handle`
(`0x24380`) arbitrates low/medium/high priority requests; provisioning can
supersede ordinary network-state updates. Final output reaches the UART
WiFiLED helper at `0x2C878`, which queues F3.

Refresh wrapper `0x24620` is called when appliance power changes to on
(`0x2D346`), a display-status change meets the bit-6 wake condition (`0x2D490`),
and Indicator command 05 is switched on (`0x2DB94`). A periodic network callback
at `0x247C0` also handles connectivity transitions and reconnect timeout.
The normal connected-state path does not gate F3 02 on the full-status display
bits. Captures already establish F3 02 after both Indicator off and on.
Thus the Wi-Fi chip communicates network state even while the panel is configured
off; peripheral-local suppression of physical icon visibility is strongly
suggested, not proven by this Wi-Fi image alone. Do not infer that every F3 02
makes the icon visibly illuminated, or that display bit6 has been physically
identified from this static trace. Repeatable disassembly is retained in
`private/analysis/network-indicator-policy.txt`.

### Stock short-press mode policy (1.00.06, 2026-11-16)

The F2 function-byte handler (`0x2D3CC`–`0x2D40E`) recognizes value 1,
queues mode-task operation 2 via `0x37D58`, then clears its local function cache.
The task table at `0x381F8` maps operation 2 to `0x38214`, which calls
`0x380B4`. This increments the active saved-recipe index (`100052C2`), wraps at
configured recipe count minus one (`device+0x0B`), selects that context through
`0x3834C`, updates device+9, and applies its recipe through `0x37F08`.
That recipe carries explicit mist/audio settings and separate local LED fields.
It is not a universal mist-on/off toggle. The ESPHome configuration currently
maps the exposed request to native `light.effect.next` only; it supplies no mist
cycle or Off step. The peripheral's own first-press/power behavior needs a labeled
live capture before being asserted as a complete short-/long-press specification.

The periodic five-byte F2 packet still has no verified current mist-level field.
Its byte1 is a context/mode field deliberately preserved from the Wi-Fi cache in
stock. Command02 reports the output tuple, but no read-only output query is proven.
Stock can track its own recipe/manual commands and saved desired settings; the
ESPHome mist select remains unknown until actual command02 feedback arrives.

### Shutdown-delay live test (2026-11-16)

Owner sent `55 11 03 00 02 00 3C A7` (raw value 60). Framing, BE16
encoding and additive checksum match the stock Wi-Fi command definition. No
command-03 reply followed, although F0/F2 continued normally. The exposed number
therefore remains unconfirmed on this peripheral firmware; this capture does not
prove that a timer started or establish units. App per-output timers are Wi-Fi
software timers and are separate from this generic command. Do not publish the
requested value as confirmed feedback.

### Generic shutdown command versus application countdown (2026-11-16 trace)

The registry alone does not prove that this sidecar implements a writable timer.
The complete application path found in Wi-Fi 1.00.06 is:

| Path | Evidence |
|---|---|
| App countdown input | `_ble_msg_device_count_down` calls `Govee_DevCommon_CountDown_Handle(2, 1, minutes)` at `0x2561C`; zero/disable uses the same common handler. |
| Deadline creation | `0x39514` stores minutes and `current_time + minutes * 60` in Realtek RAM `100052F8`; it does not transmit UART. |
| UART report input | `0x2DAF6` handles command 03. It decodes BE16 and rejects values above 1440. Origin 3 (incoming UART) enters the common countdown handler with source 3. Other origins can use the generic packet builder, registry index 11. |
| Apparent receive bug | At `0x2DB28` R2 receives the high byte. R3 receives the combined value for the range check. R2 remains the high byte at the call `0x2DB44`; when high byte is nonzero, the branch at `0x2DB3E` skips the call entirely. Thus accepted incoming values below 256 appear to pass zero to countdown handling. This is static evidence, not a physical test. |
| Common source handling | `0x39548` source 1/4 updates the local deadline under a mutex; source 3 has special clock/calibration bookkeeping, including `0x3978C`. |
| Countdown reporting | App query paths call `0x39884` (deadline) and `0x39890` (configured minutes). These read Realtek RAM; no sidecar query is involved. |
| Outgoing command usage | Direct branch/call references to the sender `0x2C82C`, its wrapper `0x2C844`, and packet builder `0x2CD24` were checked. No concrete app caller selecting registry index 11 to start command 03 was found; generic dispatch support remains. |

The separate per-output fog/music/RGBIC timers also run on Realtek, as described
above. The experimental number and its encoding/feedback code have been removed from
the component and device YAML.
Neither starting nor cancelling a sidecar timer has been confirmed; do not
present zero as a proven cancellation command. No new UART test was sent during
this trace: the owner’s correctly framed value-60 test already received no reply,
and static analysis supplied no supported alternative write payload.

Evidence: `private/analysis/shutdown-paths.txt`, `shutdown-xrefs.txt`,
`shutdown-countdown.txt`, `uart-handlers.txt`; source image SHA256 is recorded in the model README.

### Stock settings persistence and replay (1.00.06, 2026-11-16 trace)

`Govee_UserConfig_NeedSave` (`0x29030`) rearms the save timer through
`0x29010`: stop/reset, then start with `0x7D0` = 2000 ms. The callback
`_user_config_save` (`0x28D4C`) hashes the 0x4D0-byte configuration and skips
unchanged data. Changed data increments a generation counter and writes one
copy, alternating flash 0x1F7000 / 0x1F8000. This is delayed saving after changes,
not a write per UART heartbeat or an unconditional two-second write loop.

`Govee_UserConfig_Init` loads the redundant records at startup and selects by
generation/validity. It explicitly clears configuration byte 8 (peripheral power
in the device substructure). Cached mist/audio/recipe settings remain available.
When peripheral power becomes on, the UART status handler calls `0x2CAE8`, which
rebuilds the command-02 tuple from cached manual settings (or the recipe path for
other contexts). Thus values survive startup, but restoring settings does not
mean automatically powering on or blindly replaying volume while the MCU is off.
Physical startup timing was not tested during this static trace. Evidence:
`private/analysis/persistence.txt`.

### Mist acknowledgement versus Power On (owner test, 2026-11-16)

At 20:10:27 the peripheral acknowledged `02 FF 02 01 00` while F2 power remained
zero. At 20:11:20 it acknowledged `02 FF 01 01 00` (Low), then acknowledged
`01 01` at 20:11:21. The owner observed that Low did not take effect after power
on; Mist Off followed by Power On instead ran High. These ACKs prove receipt of
the tuple, not retention across an appliance-power transition or physical output.
A fixed High fallback versus a remembered non-Off level remains unresolved.

The component now reapplies the configured tuple after an observed Power On, as
stock does, without repeating on every status. The Mist Level select supports
`restore_value` and `initial_option`, using native ESPHome preferences for the
last acknowledged current selection. YAML enables restore with initial `"Off"`
and sets Power to `RESTORE_DEFAULT_OFF`. State still publishes from MCU replies;
settings do not implicitly power on the appliance. Optional track and volume
number entities support `restore_value` (default false) and `initial_value`
(default track 1 / volume 0). Defining mist, track and volume supplies a complete
restored/default tuple at boot; otherwise audio edits wait for a known tuple.
All three settings persist only current acknowledgements and replay together.
Host regression checks cover boot, three-field restoration, invalid stored
values, rapid audio edits, late acknowledgements and queue pressure; physical replay
behavior remains to be checked after installation.
