H60B0 main/Bluetooth controller: Freqchip FR8018HD
2026-11-02

Shared reader: ../../tools/fr8018hd/fr8018hd.py (see its README.md).
Use that reader for new sessions; it adds longer receive timeouts and bounded
read retries. The probe_bootloader.py here is retained as the original tested
H60B0 workflow and research reference.

Source: official FR801xH SDK downloader, statically extracted/disassembled.
https://github.com/qdfreqchip/FR801xH-SDK/blob/master/tools/FR8010H_Download_Tool.exe
EXE SHA256: 84539d5ef0cd62377b4c03bd84ccedf1558580dcef9c50f5a80df937fd9cdda8
Vendor executable/code was NOT executed. Python 2.7 bytecode was disassembled
using xdis; extracted uart/app listings retained here for verification.

FR8018HD has 8 Mbit / 1 MiB flash per Freqchip datasheet V1.2:
https://taoic.oss-cn-hangzhou.aliyuncs.com/10914/product/szshxw_1699407123000.pdf
Older vendor GUI's export loop stops at 512 KiB; reader uses this part's 1 MiB.

Connection: CP2102, /dev/cu.usbserial-0001, 115200 8N1. User's accessible
controller header emits 'freqchip' at power-on. Adapter TX must reach controller
RX; adapter RX receives controller TX; common GND. Lamp powered normally.
Keep adapter VCC disconnected when normal supply is used.
Earlier 'FR801XOK' + seven zeros came from older FR8016 research and is WRONG
for this official tool. Correct handshake is exactly b'FR801HOK' (8 bytes).
Reply immediately to each 'freqchip' banner; byte-by-byte detection succeeded
on this lamp after a chunk-buffered probe failed. Do not assume timing is the
only possible cause of a missing response on other hardware.

Verified live: handshake returns b'ok'; storage query identifies flash;
read-enable followed by flash read returns structured firmware header data.
Direct read before enabling was not acknowledged.

Protocol: header struct.pack('<BIH', opcode, flash_offset, length).
Storage request: 00 00 00 00 00 00 00. ACK opcode 01 followed by storage data.
Vendor storage reader consumes 4 bytes after ACK, first byte 01 means flash.
Read-enable: 06 00 00 00 00 05 00 + ASCII 'MAGIC'. ACK 07 + 6 bytes.
Flash read: opcode 08, raw flash offset, length <=256.
Read reply: opcode09 + exact echoed address/length (6 bytes) + data.
No wire checksum in these read packets: reader compares two reads per chunk.

The vendor export path uses read-enable then ordinary reads; no flash program,
erase, or protection-setting command is part of that path. Our reader likewise
sends only handshake, storage query, read-enable, and read requests.
Official initial connection additionally writes byte03 to register0x50000004;
we omitted it and flash reads work. Purpose of that register write unverified.
The helper has NO erase, program, execute, baud-change, or MMIO-write operation.

Run the Python setup in tools/rtl8720cf/README.md, then run these commands from
the workbench root.

Usage (power-cycle while listening):
tools/rtl8720cf/.venv/bin/python H60B0/freqchip/probe_bootloader.py --dump H60B0/private/freqchip/NEW-backup.bin
If bootloader already acknowledged and remains running, add --connected.
Reads every 256-byte chunk twice. Any mismatch/timeout leaves .bin.partial;
only successful completion produces .bin. Existing files are not overwritten.
Do not power-cycle during the read. No reset/disconnect command sent afterward.

Tests:
tools/rtl8720cf/.venv/bin/python -m unittest discover -s H60B0/freqchip -p 'test_probe_bootloader.py'

No restoration/flashing has been tested; a dump alone does not prove restore.

Completed backup: h60b0-fr8018hd-full-backup-20261102.bin, 1048576 bytes.
SHA256: 403d3613344f38d9f83c49063a222593e4328804df1e5984b6d8efc005c40cdf
All chunks matched their second read; saved-file hash checked independently.
Upper half differs at its start, ruling out simple 512 KiB wrap there.
No writes/erases performed. Power-cycle lamp to leave the bootloader.

Controller analysis: CONTROLLER-ANALYSIS.txt; inventory:controller-inventory.json.
Ghidra scripts,exports and archived project are under ghidra/. Extract project
into a path without an ampersand. Main setup uses BinaryLoader, processor
ARM:LE:32:Cortex, cspec default and postscript H60B0Setup.java; setup script
arguments specify its seeds file. Refer to analysis.log for exact tool output.
Rebuild offline capture inventory:
tools/rtl8720cf/.venv/bin/python H60B0/freqchip/analyze_controller.py
Run all local helper tests:
tools/rtl8720cf/.venv/bin/python -m unittest discover -s H60B0/freqchip -p 'test_*.py'
No component or new device firmware was installed during this analysis.

Reproduce initial Ghidra import (substitute absolute paths):
JAVA_HOME=/opt/homebrew/opt/openjdk@21/libexec/openjdk.jdk/Contents/Home \
 /opt/homebrew/Cellar/ghidra/12.1.3/libexec/support/analyzeHeadless \
 /private/tmp/h60b0-ghidra-project H60B0-controller \
 -import DUMP.bin -loader BinaryLoader -processor ARM:LE:32:Cortex \
 -cspec default -scriptPath SCRIPTS_DIRECTORY \
 -preScript H60B0Setup.java ABSOLUTE_DUMP_PATH ABSOLUTE_ENTRY_SEEDS_PATH
Use a fresh project or the archived project, rather than overwriting analysis.
H60B0Targets.java postscript accepts OUTPUT_C_PATH then hex function addresses.

Consolidated command tables: COMMANDS.md — all48 main-registry entries,
including unknowns, plus discovered external handlers, manual subcommands,
transport framing, status fields and every extracted effect registry ID.
Evidence labels distinguish stock captures, static tracing and incomplete work.

2026-11-02 UART direction check:
Capture h60b0-20261102-164318.bin, owner described as "next UART", is
controller -> Wi-Fi: all1076 bytes decode cleanly as fourC1 status and four63
query-reply frames. Power transitions01->00, AA42 B0->30. Exact silkscreen pad
identity not supplied. For scene/DIY uploads sniff the opposite line for83 frames.
Previous capture163020 on owner's "Wi-Fi-side TXD" was garbled;
no55 01 headers. Do not assume its baud or pin function from the label alone.

2026-11-02 Scene encoder/editor:
scene_codec.py reconstructs decoded family5A programs and emits UART83 frames
or a LAN ptReal message. It performs no I/O to the lamp. All17 Universe uploads
and four Earth speed uploads round-trip byte-for-byte, including their inner
XORs, fragment counts/order, activation commands and outer additive checksums.

Examples (run from workbench root; output files must not already exist):
tools/rtl8720cf/.venv/bin/python H60B0/freqchip/scene_codec.py Earth /tmp/earth.json
tools/rtl8720cf/.venv/bin/python H60B0/freqchip/scene_codec.py Earth /tmp/earth-red.json --layer 0 --palette FF0000
tools/rtl8720cf/.venv/bin/python H60B0/freqchip/scene_codec.py Earth /tmp/earth-dim.json --layer 0 --brightness-scale 50
tools/rtl8720cf/.venv/bin/python H60B0/freqchip/scene_codec.py Earth /tmp/earth-motion.json --layer 1 --motion-speed-code 209
tools/rtl8720cf/.venv/bin/python H60B0/freqchip/scene_codec.py Earth /tmp/earth-motor.json --secondary 0 --motor-speed 20

Layer/secondary indexes are zero-based. Brightness scale multiplies the selected
layer's high/low endpoints relative to the captured recipe;50 halves them. It is
not the lamp's global brightness control. Motion uses the traced raw code, not
an app Normal/Fast/Slow preset, and does not enable motion on a disabled layer.
--secondary-palette changes its RGB entries but does not enable an effect that
was disabled. FFFFFF and FFFFFE select the secondary renderer's white channels.

Editing with Python:decode_scene -> edit_scene -> encode_scene -> scene_frame.
encode_scene uses the original wire fields (_raw values, RGB lists, brightness
keyframes, duration_units_100ms) and ignores derived labels/offsets/lengths.
In particular, speed_raw is the secondary motor field; motor_speed_percent is
its derived driver-clamped value. motion_raw is authoritative, not the derived
motion_speed_raw. Use edit_scene to change these without contradictory metadata.
Palette edits recalculate nested lengths and fragment padding. Unknown fields
and the ignored secondary byte are retained. No attempt to normalize them.

JSON output includes decoded fields, logical_payload, uart_frame and lan_message.
lan_message carries base64 INNER20-byte blocks, not the UART envelope. LAN
forwarding is not verified merely by generating this message; capture UART and
check the controller ACK/status. No sender is bundled with the offline editor.
The activation reuses the base scene's ID and replaces its active recipe. It
must not be mistaken for adding/removing the panel's saved preset list. Flash
persistence of recipe replacement has not been verified.

Live-test candidates:../earth-baseline.json and ../earth-red-test.json.
Only layer0's RGB changes (005FFF->FF0000), preserving motor/timing/other layers.
Before testing, record power/current mode and prepare a restoration command.
Do not infer visual success from packet validation alone. LAN forwarding is verified at192.168.50.224:five native read-only queries in
one ptReal message appeared byte-for-byte in one UART83 frame. Current RX tap
sees Wi-Fi->controller only; it cannot establish controller ACK or visual output.
Live Earth test PASS:the owner selected Earth;we sent the red version for8
seconds,then restored captured original Earth. Both full UART83 frames were
captured byte-for-byte. Owner confirmed red->blue worked flawlessly. Controller
ACK was not captured; visible rendering and restoration were confirmed instead.
Evidence:../scene-editor-earth-red-live.json and its referenced UART capture.
28 helper tests pass, including full-frame round trips, palette resizing, motor/
brightness/movement edits, invalid edits, LAN packaging and no-overwrite behavior.


Workspace layout updated 2026-11-03: source/scripts stay here; dumps, vendor
tool binaries/extractions, generated disassembly/Ghidra output and inventories
are under ../private/freqchip/. Captures/decoded reports are under ../private/.
Original historical document is retained in private/original-files/ at the
workspace root. Use README.md in the model directory for status.
