# H60B0 Freqchip bench tools

Use the shared FR8018HD reader in ../../tools/fr8018hd/README.md for new
backups. See ../UART.md for the bootloader protocol and controller analysis.

## Historical reader and tests

Run the Python setup in tools/rtl8720cf/README.md, then run these commands from
the workbench root.

Usage (power-cycle while listening):
tools/rtl8720cf/.venv/bin/python H60B0/freqchip/probe_bootloader.py --port /dev/cu.YOUR_ADAPTER --dump H60B0/private/freqchip/NEW-backup.bin
If bootloader already acknowledged and remains running, add --connected.
Reads every 256-byte chunk twice. Any mismatch/timeout leaves .bin.partial;
only successful completion produces .bin. Existing files are not overwritten.
Do not power-cycle during the read. No reset/disconnect command sent afterward.

Tests:
tools/rtl8720cf/.venv/bin/python -m unittest discover -s H60B0/freqchip -p 'test_probe_bootloader.py'

## Offline controller tools

Rebuild offline capture inventory:
tools/rtl8720cf/.venv/bin/python H60B0/freqchip/analyze_controller.py
Run all local helper tests:
tools/rtl8720cf/.venv/bin/python -m unittest discover -s H60B0/freqchip -p 'test_*.py'

Reproduce initial Ghidra import (substitute absolute paths):
JAVA_HOME=/opt/homebrew/opt/openjdk@21/libexec/openjdk.jdk/Contents/Home \
 /opt/homebrew/Cellar/ghidra/12.1.3/libexec/support/analyzeHeadless \
 /private/tmp/h60b0-ghidra-project H60B0-controller \
 -import DUMP.bin -loader BinaryLoader -processor ARM:LE:32:Cortex \
 -cspec default -scriptPath SCRIPTS_DIRECTORY \
 -preScript H60B0Setup.java ABSOLUTE_DUMP_PATH ABSOLUTE_ENTRY_SEEDS_PATH
Use a fresh project or the archived project, rather than overwriting analysis.
H60B0Targets.java postscript accepts OUTPUT_C_PATH then hex function addresses.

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
