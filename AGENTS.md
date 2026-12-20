# Govee agent guide

## Purpose and reading order

This firmware reverse-engineering workbench supports ESPHome
components maintained on the configuration server. Preserve stock peripheral controllers where possible and replace
the cloud-facing Wi-Fi firmware. Keep proven behavior, inference and unresolved
questions distinct; the same Realtek chip does not imply the same protocol.

The public checkout contains protocol and hardware reference material. The
mounted ESPHome source, personal device records, and raw evidence are available
only in the local workbench. Follow the standalone tool guidance in the README
when working from the public checkout.

1. Read [README.md](README.md) for the model/source map.
2. Read `H<model>/README.md` for support, hardware and open questions.
3. Read its `UART.md` for mapped commands, direction, payloads and status fields.
4. Check actual component source under `/Volumes/config/esphome/Components/`
   and its host tests before changing behavior.
5. Consult model `private/` evidence only when needed. Older notes can be superseded.

Model README files own current summaries; UART references own wire details;
component documentation owns reusable configuration/API contracts. Update the
relevant document when behavior or a mapping changes rather than adding a new
chronological summary file. Historical capture detail in UART references is
useful evidence: preserve it unless it is duplicated or demonstrably obsolete.

## Source and behavior boundaries

- Avoid repetitive verification disclaimers. State behavior confirmed by firmware
  traces directly; do not append "not verified on real hardware" to every finding.
  Use the owner's reports and ordinary context: testing on/off through ESPHome
  implies it was installed. Flag only specific uncertainties that materially
  affect a conclusion or implementation, and do not repeat established caveats.
- `/Volumes/config/esphome/Components/` is the only editable component source.
  Read the root README source map and mounted component documentation. Do not
  recreate workbench source copies or symlinks; mount the share before driver
  work. Component suites and their fixtures live with the components. Model
  notes, UART tables, standalone tool tests, and examples remain here.
  Purifiers intentionally have separate drivers; do not consolidate them solely
  because frames look similar.
- C++ owns framing, checksums, real controller commands/feedback, bounded queues
  and necessary synchronization. YAML owns policy, derived display state,
  indicator automations, filters, effects and optional recovery. Heater and H7123 Auto policies live in YAML callbacks; components retain
  protocol output validation and ownership synchronization.
- Keep model capabilities explicit and reject unsupported options at validation.
  Do not infer a fault, measurement, timer countdown or physical LED state from
  an unrelated model, an ACK or an unverified SDK table entry.

## Local configuration and device work

- `/Volumes/config/esphome/` is authoritative for live YAML and component source.
  Component configuration contracts live in their mounted external-component
  roots. Repository configuration files are reference snapshots, not guaranteed
  current. Documentation links to mounted code require the share to be mounted.
- Use ESPHome MCP for production validation, compile and authorized OTA; do not
  use a local ESPHome compiler. Follow both compile and upload jobs and verify
  MCU feedback; a successful build is not a deployment.
- Use the parent IoT workspace's `CONTACT.txt` for the access workflow and local
  `private/CONTACT.txt` / `private/device-inventory.json` for connection details.
  Resolve current identity through MCP before OTA or other network writes.
- Do not OTA MB Purifier without explicit authorization. Documentation work does
  not authorize appliance changes. Keep hardware experiments within the user’s
  authorized scope and distinguish bench tests from live appliance changes.

## Bench serial work

- `/dev/cu.usbserial-31430` is an ESP32 adapter.
- Use **115200 baud** for device inspection, firmware dumps and flashing unless
  the user specifies otherwise. Model UART docs may list a different baud rate
  for the appliance controller bus.
- For RTL8720CF revision 3, start with the model README for wiring and the
  [RTL8720CF tool guide](tools/rtl8720cf/README.md) for the current commands.
  Prefer `tools/rtl8720cf/rtl8720cf.py` for new sessions. Historical model scripts
  often pin old images or hashes and are retained as evidence and for model-specific workflows.
- A connected bench device needs no MCP identity lookup for serial work. Probe
  the chip locally, inspect the exact serial-install UF2 before flashing, and
  use the model's `private/` directory for artifacts. Keep any verified
  full-flash backup from the same unit and preserve unit-specific sectors,
  configuration and calibration. Vendor OTA downloads are application images.
- For MAC-only requests, use `tools/rtl8720cf/rtl8720cf.py probe --port PORT
  --efuse-mac` at 115200 baud. If eFuse is unprogrammed, it automatically reads
  only the 4 KiB configuration sector at `0x1F2000` and validates the 17-byte
  ASCII Wi-Fi MAC at `0x1F2018`. Do not dump the whole flash to obtain a MAC.
  This offset is confirmed in saved stock dumps for H5080, H5082, H5083,
  H5127, H5160, H7111, H7122, H7123, H7126, H7131, H7134 and H7162;
  it is not guaranteed for every model. The identifier at `0x1F2000` is not
  the Wi-Fi MAC. Report a missing/invalid field instead of guessing.
- If flashing is interrupted after a plan is saved, keep the session directory
  and resume with the same unit and UF2. Restart an interrupted standalone
  backup from the beginning. Use the guide for verification and recovery details.

## Tests, evidence and privacy

- Run relevant host checks from the parent IoT workspace's `TESTING.txt`.
  The mounted `Components/govee/tests/run.sh` runs the component suites.
  This workbench's `tests/run.sh` runs local YAML checks.
- For documentation-only edits, check links, source consistency and preservation;
  no firmware rebuild or OTA is needed. Host tests cannot verify physical behavior.
- Keep dumps, captures, UF2s, app backups, generated analysis and credentials in
  model `private/` directories or `private/`. Never print or commit live keys.
  `.gitignore` does not protect material already tracked by Git.
- Preserve useful evidence. Before replacing historical documentation, archive it
  privately and repair references. `private/relocation-map.json` records the first
  cleanup. `private/documentation-before-consolidation-20261103/` retains the
  documents consolidated into model READMEs.
- H60B0 was previously named H6080; old artifact filenames can retain that spelling.
  Never operate on an ancestor Git repository.
- Prefer draft GitHub PRs unless the user requests otherwise.
