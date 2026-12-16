# H6022 Realtek firmware analysis

Offline analysis of the verified 4 MiB stock backup, dated 2026-12-15.
No lamp commands, firmware writes or network requests were used for this pass.
The raw backup, extracted strings, Ghidra projects and generated decompilation
remain under `../private/realtek/`.

## Images and versions

The partition table contains these three records. The remainder of flash also
contains persistent records; absence from this table does not mean unused space.

| Partition | Flash offset | Capacity |
|---|---|---|
| Bootloader | `004000` | `008000` |
| FW1 | `00C000` | `1D0000` |
| FW2 | `1DC000` | `1D0000` |

Each application contains SRAM initialization and separate code/constant XIP
images. Both application slots are readable without decrypting their sections.

| Slot | Software version | SRAM source / length | Code source / length | Constants source / length |
|---|---|---|---|---|
| FW1 | **1.06.24** | `00C220 / 005040` | `014140 / 126810` | `13C140 / 048D80` |
| FW2 | **1.03.08** | `1DC220 / 0043CC` | `1E4140 / 1047B8` | `2EC140 / 041CD8` |

The respective virtual bases are `10000480`, `9B000140`, and `9B800140`.
Header serials 10624 and 10308 decode using the stock `HAL_Ota_GetSWVersion`
formatter at FW1 `9B0322F0`, rather than guessing from date strings. The running
slot comes from bootloader-provided RAM state (`9B0DCE5E`); it was not captured
in this flash-only analysis. FW1 is newer, but that alone does not prove it ran.

### Comparison with stock CF devices

Offline section-level comparison on 2026-12-15 excludes bootloaders, image
headers, partition slack, persistent configuration and the duplicate OTA slot.
Values below sum initialized SRAM plus XIP code/constants for one application.
They do not include runtime heap or uninitialized RAM.

| Device / chip | Compared version | Application payload bytes |
|---|---|---:|
| H5082 / CF | 1.00.28 | 779840 |
| H7111 / CF | 1.00.31 | 799800 |
| H7162 / CF | 1.00.05 | 879688 |
| H6022 / CM | 1.03.08 | 1353820 |
| H6022 / CM | 1.06.24 | 1525200 |

The newer CM image is 1.73–1.96 times these CF examples. The CF images already
contain FreeRTOS, Wi-Fi, MQTT and mbedTLS references. The CM additionally has
Connected Home over IP/Matter source references for commissioning, operational
credentials, access control, CASE/PASE secure sessions, attribute reporting,
mDNS discovery and Matter OTA. Task labels include `matter_task_thread`, BLE
Matter adapter tasks and a Matter OTA abort task, alongside MQTT/Wi-Fi tasks.
These are static linkage/label observations, not proof that every task runs.

The H60B0 uplighter backup contains the same versions in opposite OTA slots.
For each matching version, **all three application section payloads are
byte-identical between H60B0 and H6022**. This establishes a shared Wi-Fi
application build across these two models, without implying their complete
flash dumps, model configuration or sidecar firmware are interchangeable.
The comparison does not establish which stock slot last ran or identify a
specific reconnect/API defect. Source hashes, section hashes and marker counts
are saved in `Govee/private/cf-cm-firmware-comparison-20261215.json` (workbench-root
relative; private evidence).

### Matter factory identity versus shared application

Public DER certificates in the H60B0 and H6022 backups distinguish their
factory identity despite identical application payloads. Both have a
model-matching `Qianyan Matter DAC` at flash offset `3F8138`: vendor ID1387hex,
product ID60B0hex for the uplighter and6022hex for the table lamp. Their
certificate serial numbers and public keys differ. Both DAC signatures verify
against the byte-identical `Qianyan Matter PAI 02` certificate at `3F8744`.
These factory records lie outside both application slots.

This is public-certificate inspection, not private-key extraction. Runtime
selection of these DACs has not been independently queried from the stock
lamps. Pairing passcodes/verifiers and fabric operational credentials were not
compared. Common application images also contain other certificate fixtures;
their presence alone does not identify which certificate a running device uses.
The private evidence record is
`Govee/private/matter-public-certificate-comparison-20261215.json`, relative to
the IoT workbench root.

### Last observed Freqchip image

The stock device-config structure is loaded from `3B2000` into `100203FA`
(`9B038FAC`). Getters and the cloud version-report builder establish these fields:

| Flash offset | Field | Saved value |
|---|---|---|
| `3B202A` | SKU | H6022 |
| `3B2036` | BLE hardware version | 3.05.01 |
| `3B2042` | BLE software version | **1.00.14** |

This identifies the **secondary Freqchip image as the last observed version**.
Its C0 info handler `0100AC3C` copies the string at `01041AB6`, `1.00.14`.
The primary C0 handler `0100A6AC` copies `01040176`, `1.00.10`. This is stronger
evidence than comparing slot headers, but the saved cache is not a fresh reply
from the controller. Keep secondary-only features gated until live confirmation.

### The two changed bytes: saved clock time

`3AC000` holds a 92-byte (`5C`) Govee user-config record, loaded into RAM at
`1001D264` by `Govee_UserConfig_Init` (`9B02665C`). Its first word is the
validation marker `11031920`. The next word, at **`3AC004–3AC007`, is a saved
32-bit little-endian Unix timestamp**. Only its low two bytes differed between
the interrupted dump and the rechecked prefix:

| Snapshot | Four bytes | Unix seconds | 2026-12-15, America/Chicago (CST) |
|---|---|---|---|
| Original partial | `45 7F 21 6B` | 1797357381 | 11:56:21 AM |
| After intervening stock boot | `1B 93 21 6B` | 1797362459 | 1:20:59 PM |

The difference is 5078 seconds (1 hour, 24 minutes, 38 seconds). This is a clock
cache, not a 16-bit counter, light color, or firmware checksum:

- `9B026738` reads config offset `+4`; `9B026744` writes it under a mutex.
- At startup, `9B026210` restores a nonzero saved value into the software RTC
  (`9B01E3AC`). The RTC read/write routines were also checked against the local
  Realtek SDK's `rtc_api.c` implementation.
- The HTTP response parser `9B039A24` passes its JSON `timeStamp` field to the
  setter when the clock is not yet valid.
- The MQTT service `9B023298`, after a successful connection/subscription path,
  reads the RTC (`9B01E320`), calls the setter, and saves user config through
  `9B0265D0`. That writer persists the full 92-byte record at `3AC000`.

The incidental normal boot therefore explains a legitimate saved-clock update.
Both original and refreshed records remain preserved privately. Evidence is in
`private/realtek/analysis/slot1/user-config.c` and `timestamp.c` (paths relative
to H6022); no new device reads or writes were needed to identify the field.

## Division of work

The Realtek includes Govee cloud/MQTT, LAN UDP, Matter and Matter BLE commissioning
code, plus a UART interface to the stock lighting controller. Presence of a
generic service does not establish every feature is enabled on this unit.

The lighting pass-through is useful for replacement firmware: cloud command
arrays are base64-decoded into controller bytes and forwarded over UART. The
traced path does not translate H6022 segment numbers into physical LED positions
or reproduce the Freqchip's effect engines. Geometry still needs to be established
from the controller renderer and physical orientation; it cannot be recovered
from a supposed Realtek segment-conversion table in this path.

## Application UART

Both builds initialize **PA14 TX / PA13 RX, 115200 baud, 8N1**:

- FW1 `9B028B84` initializes the UART service and calls `9B03162C`.
- FW2 `9B03CB28` calls the equivalent `9B044B14`.
- Both pass TX selector `0E`, RX selector `0D`, baud `1C200`, and format `8,0,1`.
- FW1 `9B01E414` leads into the SDK serial initializer; its argument order was
  checked against the locally installed Realtek `serial_api.c`.

Expected connection, based on both firmwares: Realtek PA14 TX to Freqchip PA4 RX,
and Freqchip PA5 TX to Realtek PA13 RX. Board continuity is still unmeasured.
These are separate from the owner's successful Freqchip PA2/PA3 download pads.

FW1 frame builder `9B02AABC` and parser `9B029C30` independently confirm:

```text
55 01 PAYLOAD_LENGTH_LE32 COMMAND PAYLOAD ADDITIVE_CHECKSUM8
```

The Realtek parser caps a payload at 1024 bytes. This is a parser limit, not a
safe transmit size for the controller. Use the controller's known commands and
bounded payloads; an inner command is 20 bytes.

### Basic command and reply handling

| Request to controller | Payload | Reply consumed by Realtek |
|---|---|---|
| `81` | None | `C0`, controller identity/versions |
| `82` | None | `C1`, full state |
| `86` | One power byte | `C1`, also clears the `82` wait flag |
| `87` | One brightness byte | `C2`, report flag then brightness |
| `88` | RGB, BE16 Kelvin | `C3`, report flag, RGB, BE16 Kelvin |
| `83` | Complete 20-byte inner commands | `63` / `64` pass-through reply paths |
| `A8` | Wi-Fi identity/version block | Controller stores the leading 22 bytes |

The stock A8 builder `9B028DD8` sends a 36-byte zero-padded structure: 8 bytes
hardware-version string, 8 bytes software-version string, then 6 MAC bytes.
The Freqchip handler copies only 22 bytes. The stock main loop `9B026210` sends
Wi-Fi version information and requests controller identity. This is a useful
reference for initialization, not proof every field is required for basic light
control. Production replacement firmware should report its own identity.

The C1 consumer `9B029A18` confirms the controller's 13-byte base header:
byte 0 is the offset to appended inner records; byte 1 is named `report_flag`;
bytes 2/3 are power/brightness; bytes 4/5 form BE16 `pactType`; byte 6 is
`pactCode`; byte 7 is mode; bytes 8–10 are RGB; bytes 11/12 are BE16 Kelvin.
The names `pactType` and `pactCode` do not establish a physical LED geometry.
Appended records are preserved as 20-byte pass-through records, supporting the
previously decoded AA status pages.

### Queues and acknowledgement limits

`9B02AD94` / `9B02A900` implement wait flags, rather than a transaction-ID-based
request/reply scheme. `82` and `86` share one flag. `C1` clears that shared flag;
`C2` clears brightness; `C3` clears color; `63`/`64` clear pass-through waiting.
Serialize requests, especially power and status requests. A cleared wait flag
does not prove every enclosed inner command succeeded or LEDs visibly changed.

`9B02B3AC` decodes cloud command arrays to bytes and queues outer83; `9B02B60C`
has an immediate-send variant. Neither adds a lamp-specific segment transform.
Use individual controller ACKs and state pages when implementing retained state.

There is also a generic 400-byte multipart outer99 uploader (`9B02B724`), but
**99 is absent from both traced H6022 controller outer registries**. Likewise,
the generic Wi-Fi time/other service paths are not proof this controller accepts
every shared-framework command. Do not import these into a driver without
matching receiver evidence. A H60B0-style CA keepalive remains unsupported by
the H6022 registry; the Realtek's received CA branch is a time-request path,
which is a different direction and purpose.

## OTA and the observed frozen effects

`9B027924` processes Wi-Fi firmware downloads, checks the result and updates a
local image signature. Its OTA context obtains the alternate local firmware
address through `HAL_Ota_GetUpdateAddr` (`9B0323A8`); this establishes a Realtek
self-update path. The UART service also registers an OTA-result callback
(`9B028914`) that handles failure state.

This pass has **not established a Realtek-to-Freqchip firmware transfer** or an
independent UART freeze command. The earlier Freqchip OTA event handling remains
evidence of the controller's own update lifecycle. A lighting freeze during an
app update does not distinguish BLE controller update, Wi-Fi self-update, or
application coordination. Direct BLE updating remains plausible, not proven by
this flash analysis.

### Matter OTA verification audit

A read-only static audit of the shared CM application1.06.24 and original stock
bootloader traced Matter image-header parsing, BDX completion, finalization,
activation and post-reboot version confirmation. It found no vendor public-key
firmware-signature verification in that application path. The helper called
"update signature" writes saved image-header data; its name does not denote
asymmetric verification.

The bootloader adds real cryptographic protection: its load path supports
SHA/HMAC validation and rejects hash mismatches. Both saved application
partition records select keyed hashes, and image hash checking is enabled.
Independent offline HMAC-SHA256 comparisons matched all six image tags across
both saved slots; corresponding unkeyed SHA256 checks did not match. This
corrects a checksum-only interpretation of the update/boot chain.

A subsequent equality-only comparison found the same application HMAC key in
both CM backups (H60B0 and H6022) and three CF backups (H5082, H7111 and H7162),
in both application slots of every sample. All30 stored image tags verified
with that shared key. This establishes reuse across these five sampled models;
it does not establish the key used by every Govee product. This is the Realtek
application-image authentication key, separate from individual Matter device
credentials. The nonsecret comparison is saved in
`Govee/private/boot-hmac-key-reuse-comparison-20261215.json`, relative to the IoT
workbench root; key bytes and fingerprints are omitted.

The inspected path therefore shows symmetric HMAC authentication rather than
the vendor private-key/public-key image-signature verification described in
[Matter1.2 section11.19.4.2](https://device.report/m/2fe3e5621bee5d0840c1ce6205a2ec2ecc53ca4a8161feba2346a458069553ae).
That is evidence of a gap against that requirement, not a formal certification
finding. The older application's Matter path was not independently audited;
the bootloader hash comparison covers its stored images as well.

Limits: decompilation has indirect calls and imperfect type recovery; chip ROM
and live eFuse security configuration were not independently audited. No claim
is made that secure boot is disabled or that arbitrary/custom OTA images are
accepted. No OTA was attempted and no private key values are included here.
Private call graphs, decompilation and the nonsecret summary are under
`private/realtek/analysis/`, including `matter-verification-summary.json`.

## Reproduction and evidence

`analyze_firmware.py BACKUP OUTPUT.json` checks the exact backup SHA256 and
extracts both image layouts, encoded Wi-Fi versions and only the nonsecret
cached controller identity fields above. Output must stay under `private/`.
The Ghidra scripts contain original analysis tooling, not vendor decompilation:

1. Import the backup as `ARM:LE:32:Cortex`, default compiler, using
   `H6022RealtekSetup.java BACKUP SLOT` as a pre-analysis script (`SLOT` is 1 or 2).
2. Run `H6022RealtekExport.java PRIVATE_OUTPUT_DIRECTORY` after analysis.
3. For selected functions, use `H6022RealtekTargets.java PRIVATE_OUTPUT.c ADDRESS…`
   with `-process` and `-noanalysis` against the saved project.

Ghidra 12.1.3 / Java 21 analysis completed for both slots; initial exports contain
246 and 224 related functions. Additional targeted exports cover UART setup,
version/cache handling, queues and OTA. Some ROM calls remain unresolved and
automatic function boundaries are imperfect; high-level names alone were not
treated as proof of runtime behavior. The layout and cached-version checks passed,
and the extractor rejected an altered backup. Live control and geometric order
remain untested.
