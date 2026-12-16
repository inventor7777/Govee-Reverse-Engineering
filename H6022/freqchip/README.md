# H6022 FR8018HD analysis

Start with [the protocol specification](../UART.md) and
[extracted command/effect registries](COMMANDS.md).

`codec.py` generates basic control frames and parses status entirely offline.
`extended.py` adds A3 fragmentation/reassembly, the cylinder index transform,
night settings, threshold calculation and outer4A activation decoding.
`scenes.py` decodes A302 area records, brightness envelopes, palettes, motion
descriptors, compositing priority and joint/scheduling fields. It checks record
boundaries and preserves unknown bits; it does not simulate the optical output.
It opens no serial ports and sends no device commands. All generated controls
are static-analysis candidates until their application UART behavior is tested.

From the Govee repository root:

```sh
tools/rtl8720cf/.venv/bin/python -m unittest discover -s H6022/freqchip -p 'test_*.py'

tools/rtl8720cf/.venv/bin/python H6022/freqchip/analyze_controller.py \
  H6022/private/freqchip/h6022-fr8018hd-full-backup-20261215-retry2.bin \
  H6022/private/freqchip/new-controller-inventory.json --image secondary
```

The inventory validates the exact 1 MiB backup hash, extracts selected applications,
main dispatch tables, board records, startup copies and effect registries.
Output uses exclusive creation and will not overwrite an existing report.
Omit `--image` for historical two-image comparison; current research uses only
secondary 1.00.14. Music entries expose `ops_table` plus three `operations`
(init/check/render), correcting the old misleading direct-callback field.

## Private analysis artifacts

`../private/freqchip/ghidra/` contains Ghidra12.1.3 setup/export scripts, seed and
target lists, logs, per-function decompilation and primary/secondary exports.
`H6022Setup.java` verifies the input SHA256, maps a selected slot at01000000,
reconstructs four RAM copy regions and sets Thumb mode before analysis.
Raw controller strings and `controller-inventory.json` are one level above.

Current active-only evidence is indexed by `active-trace-manifest.json` and
`active-controller-inventory.json`. `ghidra/secondary/complete/` contains the48
command roots, music operations, recovered indirect callbacks, assembly,
annotated literal values and1850 exported functions. The export count includes
SDK/ROM veneers and is not a claim of complete semantic reconstruction.
`active-field-audit.json` records the follow-up field consumers and unresolved
boundaries; the authoritative wire layouts remain in the protocol specification.
`H6022-active-trace-project-20261215.zip` preserves the updated Ghidra project;
its ZIP CRC was checked. Older exports remain private for provenance.

The primary text mapping ends at3CF94, secondary at3E6C0; each slot maps69000
bytes. These conservative text mappings include some constant tables; not every
inferred function is reliable. Dispatch entries, instruction decoding and called
setters/getters were used together for the protocol map. Decompiler prototypes
for ROM veneers are often incomplete: assembly/SDK headers are needed to resolve
arguments that the decompiler drops.

Headless import recipe (substitute absolute paths):

```sh
JAVA_TOOL_OPTIONS=-Duser.home=/private/tmp/h6022-ghidra-home \
JAVA_HOME=/opt/homebrew/opt/openjdk@21/libexec/openjdk.jdk/Contents/Home \
/opt/homebrew/Cellar/ghidra/12.1.3/libexec/support/analyzeHeadless \
  PROJECT_DIRECTORY PROJECT_NAME -import DUMP.bin \
  -loader BinaryLoader -processor ARM:LE:32:Cortex -cspec default \
  -scriptPath SCRIPTS_DIRECTORY \
  -preScript H6022Setup.java DUMP.bin SEEDS.txt SLOT_OFFSET TEXT_END \
  -postScript H60B0Export.java OUTPUT_DIRECTORY
```

Create the temporary user-home and project directories first. Slot offset is0
or0x69000. Use the matching primary/secondary seed list. The exporter retains its
historical class name but operates on the currently loaded H6022 program.
`H6022Audit.java OUTPUT.c TARGETS.txt` exports selected commands plus immediate
callees and callers, using a saved project with `-process ... -noanalysis`.

The subsequent [ESPHome component](/Volumes/config/esphome/Components/govee/h6022_table_lamp/README.md)
uses this protocol research. It was serial-installed on 2026-12-15, with
controller communication and firmware/hardware feedback verified. The stock
Freqchip firmware was not changed. See the [model README](../README.md) for
installation evidence and the protocol specification for remaining field limits.
