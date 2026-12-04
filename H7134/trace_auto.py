"""Offline stock Auto trace; uses inspect_firmware's verified image and Capstone."""
import inspect_firmware as fw

# The output routine passes table index 17: command 09, one payload byte.
assert fw.read(0x9B80B408 + 17 * 6, 3) == bytes([0x09, 0, 1])
# Decode TBB data as data rather than accepting misleading disassembly of it.
base = 0x9B0276E6
branches = [base + offset * 2 for offset in fw.read(base, 5)]
assert branches == [0x9B0276EC, 0x9B0276F2, 0x9B027718, 0x9B02771C, 0x9B0276EC]
print('Auto decision ID -> output mapper branch:')
for decision, target in enumerate(branches, 1):
    print(f'  {decision}: {target:#x}')
print('Outputs: 1->4, 2->0, 3->2, 4->adaptive byte at 0x100007FB, 5->4')
print('These decision IDs are NOT the panel mode IDs.')

for address, size, label in [
    (0x9B024C34, 0x48, 'Mode change enables/disables Wi-Fi Auto flag'),
    (0x9B022C90, 0x30, 'Auto flag setter'),
    (0x9B022E0C, 0x1C, 'Auto flag AND appliance power gate'),
    (0x9B024E68, 0x50, 'Panel setpoint -> Wi-Fi Auto settings'),
    (0x9B025442, 0x0A, 'Changed F2 target -> panel setpoint handler'),
    (0x9B02548C, 0x2E, 'Changed F2 onboard temperature -> Wi-Fi input'),
    (0x9B025706, 0x56, 'Temperature reply -> same onboard input'),
    (0x9B027358, 0x18, 'External sensor selection with onboard fallback'),
    (0x9B0273E0, 0x88, 'Target minus temperature: external AND onboard branches'),
    (0x9B027498, 0xB8, 'Onboard temperature reply -> delta queue'),
    (0x9B0275A4, 0x130, 'Wi-Fi hysteresis/adaptive-output decision'),
    (0x9B0276D4, 0x68, 'Decision -> command 09 output request'),
    (0x9B02788C, 0x60, 'Auto service: queue, gate, delayed output write'),
    (0x9B022220, 0x0E, 'Main Wi-Fi task invokes Auto service'),
    (0x9B0278EC, 0x24, 'Wi-Fi target -> command 15'),
]:
    print('\n###', label)
    fw.dis(address, size)
