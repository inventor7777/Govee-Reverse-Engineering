# Stock LAN API and controller pass-through

The model-specific `UART.md` files can help implement richer local control while
keeping Govee's stock Wi-Fi firmware. They describe controller commands; this
document explains the additional LAN transport layer. Start with the model's
UART reference for command meanings, parameter ranges and firmware differences.

**All three LAN-capable models in the inspected firmware collection support
the `ptReal` controller-command wrapper: H6022, H60B0 and H6057.** Their UART
references supply the command meanings; the shared envelope below supplies
the LAN transport. No replacement Wi-Fi firmware is required to use this path.

## Model compatibility

The audit covered both application slots in the retained full backups and the
additional retained vendor OTA images. The table lists the newest normal build
checked for each model. Coverage refers to these firmware versions.

| Model | Wi-Fi build | Stock UDP LAN API | `ptReal` over LAN |
|---|---|---|---|
| [H5080](H5080/UART.md) | 1.00.28 | No | No |
| H5081 | No firmware retained; photos only | Not assessed | Not assessed |
| [H5082](H5082/UART.md) | 1.00.28 | No | No |
| [H5083](H5083/UART.md) | 1.00.21 | No | No |
| [H5106](H5106/UART.md) | 2.00.22 | No | No |
| [H5127](H5127/UART.md) | 1.00.10 | No | No |
| [H5160](H5160/UART.md) | 1.00.06 | No | No |
| [H6022](H6022/UART.md) | 1.06.24 | Yes | Yes: base64 inner records → outer UART `83` |
| [H6057](H6057/UART.md) | 2.06.02 | Yes | Yes: base64 inner records → outer UART `83` |
| H6072 | No firmware retained; photos only | Not assessed | Not assessed |
| [H60B0](H60B0/UART.md) | 1.06.24 | Yes | Yes: base64 inner records → outer UART `83` |
| [H7111](H7111/UART.md) | 1.00.31 | No | No |
| [H7122](H7122/UART.md) | 1.00.36 | No | No |
| [H7123](H7123/UART.md) | 1.00.27 | No | No |
| [H7126](H7126/UART.md) | 1.00.12 | No | No |
| [H7131](H7131/UART.md) | 1.00.29 | No | No |
| [H7134](H7134/UART.md) | 1.00.25 | No | No |
| [H7162](H7162/UART.md) | 1.00.06 | No | No |

The non-LAN builds still contain cloud-side `ptReal` handling. That string alone
does not indicate a local endpoint: these builds lack the LAN discovery/control
service, its JSON parser and its multicast/unicast listener implementation.
Their published UART commands remain useful for replacement firmware, but this
LAN envelope cannot make their stock firmware accept local commands.

H6022 and H60B0 also contain build 1.03.08, which has the same LAN command-array
path. Matching-version application sections are byte-identical between these
two models. H6057 uses a separate implementation of the same envelope.

## Standard LAN transport

Govee's [official LAN API guide](https://app-h5.govee.com/user-manual/wlan-guide)
describes enabling LAN Control in the app and the standard UDP transport:

| Purpose | Destination |
|---|---|
| Discovery | Multicast `239.255.255.250:4001` |
| Commands | Device IP, UDP port `4003` |
| Replies | Client listener on UDP port `4002` |

Messages are JSON with a `msg` object containing `cmd` and `data`. Standard
commands include discovery (`scan`), status (`devStatus`), power (`turn`),
brightness and color (`colorwc`). Establish ordinary discovery and status
communication before adding controller-specific commands. A UART baud rate has
no role in the LAN client.

## Extended lighting commands

The three supported models additionally recognize **`ptReal`**, an extension
beyond the standard LAN commands. Its `data.command` is an array of base64
strings. Each string carries one inner controller record, up to **20 bytes**.
For the H6022/H60B0 commands documented here, construct a complete 20-byte
record including its inner checksum:

```json
{
  "msg": {
    "cmd": "ptReal",
    "data": {
      "command": ["BASE64_OF_COMPLETE_INNER_COMMAND"]
    }
  }
}
```

The placeholder above must be replaced with encoded command bytes. For H6022
and H60B0, use the inner command format described in their
[H6022](H6022/UART.md#inner-commands-and-acknowledgements) and
[H60B0](H60B0/UART.md) UART references:

1. Construct the documented inner prefix and parameters.
2. Pad with zeroes through byte 18, making 19 bytes.
3. Append the XOR of those 19 bytes as byte 19, making 20 bytes total.
4. Base64-encode those 20 bytes and place the string in `data.command`.

H6057 has the same LAN envelope and outer UART `83` sender. Its
[controller reference](H6057/UART.md) currently maps the outer bridge; an
Egg-specific inner effects/audio command catalog is still needed. The wrapper
is implemented, but another lamp's scene IDs and command meanings do not supply
that missing catalog.

**Do not include the outer UART frame** (`55 01`, length, outer command `83`,
or additive checksum). The stock Wi-Fi firmware constructs that layer itself.

For example, this builds a message for global brightness 50%, using the
`33 04 PERCENT` inner command documented for these two lamps. It only constructs
JSON; it does not contact a device:

```python
import base64
import json
from functools import reduce
from operator import xor

prefix = bytes.fromhex("33 04 32")  # 0x32 = decimal 50
body = prefix.ljust(19, b"\x00")
inner = body + bytes([reduce(xor, body, 0)])
message = {
    "msg": {
        "cmd": "ptReal",
        "data": {"command": [base64.b64encode(inner).decode("ascii")]},
    }
}
print(json.dumps(message))
```

Send the resulting UTF-8 JSON as one UDP datagram to the lamp's IP on port
`4003`. Keep a client listener on port `4002` for ordinary discovery/status
responses; `ptReal` itself does not return a direct LAN acknowledgement.

Use the standard brightness command for ordinary brightness control. This
example illustrates how the same envelope can carry model-specific inner
commands for scenes, music settings or schedules.

## Translating a UART reference

| What a UART table describes | Relationship to this LAN extension |
|---|---|
| H6022/H60B0 inner command, such as `33 …` or `AA …` | Payload after padding, XOR and base64 encoding |
| Lamp outer command, such as `82`, `86`, `87` or `88` | Not directly accepted as a `ptReal` payload; use the appropriate standard LAN operation or a documented inner equivalent |
| Controller-to-Wi-Fi response or event | Describes incoming UART behavior; does not establish a LAN notification format |
| A non-LAN appliance's complete UART frame | No stock LAN endpoint in the checked builds; this envelope does not apply |

The pass-through preserves controller bytes; it does not translate scene IDs,
segment numbers, parameter units or geometry between models. Follow the exact
model and firmware reference. Multipart operations also retain their documented
ordering and controller-specific sequencing requirements.

## State, responses and integration limits

Use one command per message for ordinary settings. The H6022/H60B0 parser and
sender allow up to 200 entries; H6057 allows 50. Those are record-count limits,
not UDP message-size limits. For example, H6057's LAN receiver allocates a
256-byte input buffer, so the JSON envelope can reach the receiver's size limit
well before 50 records. Larger controller operations need deliberate batching
and the sequencing specified in the model reference.

A successfully sent UDP datagram is not an execution acknowledgement. The LAN
`ptReal` dispatcher queues the UART operation without sending a direct LAN
acknowledgement. Use `devStatus` for the standard state fields it reports;
represent additional settings as optimistic unless the integration also obtains
their actual readback. An inner UART query and its UART response format do not
by themselves define a LAN response format.

These references cover additional controls. Button/slap event delivery and a
general raw-UART reply stream require separate receive-side integration work.
A LAN client also retains the stock Wi-Fi firmware's availability and behavior.

## Firmware trace reference

In the H6022 Realtek 1.06.24 virtual address map:

| Function | Finding |
|---|---|
| `9B02D024` | LAN JSON parser; recognizes `ptReal` and its command array |
| `9B02C988` | LAN dispatcher; routes the parsed command array to the controller sender |
| `9B02B60C` | Base64-decodes records and queues outer UART command `83` |

In H6057 Wi-Fi build 2.06.02:

| Function | Finding |
|---|---|
| `9B025394` | Starts the LAN multicast and unicast workers |
| `9B025468` | Parses `ptReal` and `data.command`; maximum 50 records |
| `9B024E4C` | Dispatches LAN command arrays to the controller sender |
| `9B024164` | Base64-decodes records and sends outer UART command `83` |

The H6022/H60B0 1.03.08 LAN parser is `9B0408E0`. Its command-array branch
also accepts 200 records. These addresses are virtual addresses within each
build, not interchangeable flash offsets.

See the [Realtek analysis](H6022/realtek/README.md) for image versions and the
[H6022 UART reference](H6022/UART.md) for the receiving controller protocol.
The public references contain the protocol findings; original firmware and
generated decompilation are kept outside the public repository.

The compatibility and transport findings above come from firmware inspection
dated 2026-12-15. No device settings were changed for this audit.
