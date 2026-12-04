"""Offline H60B0 scene editor; emits UART bytes but never sends them."""
import argparse
import base64
from copy import deepcopy
from functools import reduce
import json
from operator import xor
from pathlib import Path
import struct

from analyze_controller import ROOT, SCRIPT_ROOT, decode_scene


def octets(values):
    if any(type(v) is not int or not 0 <= v <= 255 for v in values):
        raise ValueError("Expected integer bytes in 0..255")
    return bytes(values)


def palette_bytes(palette, maximum):
    if not 1 <= len(palette) <= maximum:
        raise ValueError(f"Palette requires 1..{maximum} RGB entries")
    entries = [bytes.fromhex(c) for c in palette]
    if any(len(c) != 3 for c in entries):
        raise ValueError("Each RGB entry must contain exactly three bytes")
    return b"".join(entries)


def encode_scene(scene):
    """Rebuild wire fields, preserving unknown bytes and ignoring derived metadata."""
    if scene.get("family") != "mixed_scene":
        raise ValueError("Expected a decoded mixed_scene")
    primary = bytearray(octets([len(scene["layers"])]))
    for layer in scene["layers"]:
        spatial = bytes.fromhex(layer["spatial_raw"])
        motion = bytes.fromhex(layer["motion_raw"])
        shift = bytes.fromhex(layer["shift_raw"])
        if len(spatial) != 2 or len(motion) != 3 or len(shift) != 3:
            raise ValueError("Invalid spatial/motion/shift field width")
        body = bytearray(octets([layer["geometry_raw"], layer["render_mode"]]))
        body += spatial + octets([layer["brightness_options_raw"], len(layer["brightness"])])
        for keyframe in layer["brightness"]:
            body += octets([keyframe[k] for k in
                            ("high", "low", "shape", "speed_raw", "high_hold_ticks", "low_hold_ticks")])
        palette = layer["colors"]
        body += octets([layer["color_options_raw"], layer["color_transition_speed_raw"],
                        layer["color_hold_ticks"], len(palette)])
        body += palette_bytes(palette, 10) if palette else b""
        body += motion + shift
        body += octets([layer["auxiliary_raw"], layer["target_mode_raw"], len(layer["target_selectors"])]
                       + layer["target_selectors"] + [layer["sync_group_raw"]])
        primary += octets([len(body)]) + body
    secondary = bytearray(octets([len(scene["secondary"])]))
    for record in scene["secondary"]:
        body = bytearray(octets([record[k] for k in
                                ("mode_raw", "ignored_raw", "options_raw", "speed_raw",
                                 "brightness_percent", "color_effect_raw", "color_effect_speed")]))
        duration = record["duration_units_100ms"]
        if type(duration) is not int or not 0 <= duration <= 65535:
            raise ValueError("Duration requires integer 100 ms units in 0..65535")
        body += duration.to_bytes(2, "big")
        palette = record["colors"]
        if palette or record["body_size"] != 9:
            body += octets([len(palette)]) + (palette_bytes(palette, 8) if palette else b"")
        secondary += octets([len(body)]) + body
    padding = scene.get("padding_length", 0)
    if type(padding) is not int or not 0 <= padding <= 16:
        raise ValueError("Invalid A3 padding length")
    payload = (b"\x5a" + len(primary).to_bytes(2, "big") + primary +
               len(secondary).to_bytes(2, "big") + secondary + bytes(padding))
    decode_scene(payload)
    return bytes(payload)


def edit_scene(scene, *, layer=0, palette=None, brightness_scale=None, motion_speed=None,
               secondary=0, motor_speed=None, secondary_palette=None):
    """Edit one explicit layer/secondary record, then refresh all derived fields."""
    result = deepcopy(scene)
    if type(layer) is not int or not 0 <= layer < len(result["layers"]):
        raise ValueError("Layer index outside scene")
    if type(secondary) is not int or not 0 <= secondary < len(result["secondary"]):
        raise ValueError("Secondary record index outside scene")
    target = result["layers"][layer]
    if palette is not None:
        palette_bytes(palette, 10)
        target["colors"] = palette
    if brightness_scale is not None:
        if type(brightness_scale) is not int or not 0 <= brightness_scale <= 100:
            raise ValueError("Brightness scale requires 0..100 percent")
        for keyframe in target["brightness"]:
            for field in ("high", "low"):
                keyframe[field] = (keyframe[field] * brightness_scale + 50) // 100
    if motion_speed is not None:
        octets([motion_speed])
        motion = bytearray.fromhex(target["motion_raw"])
        motion[2] = motion_speed
        target["motion_raw"] = motion.hex(" ")
    record = result["secondary"][secondary]
    if motor_speed is not None:
        if type(motor_speed) is not int or not 0 <= motor_speed <= 100:
            raise ValueError("Motor speed requires 0..100 percent")
        record["speed_raw"] = motor_speed
    if secondary_palette is not None:
        palette_bytes(secondary_palette, 8)
        record["colors"] = secondary_palette
    # Fragment padding changes when a palette grows or shrinks.
    result["padding_length"] = 0
    return decode_scene(encode_scene(result))


def inner_block(data):
    if len(data) > 19:
        raise ValueError("Inner command exceeds 19 data bytes")
    data = data.ljust(19, b"\0")
    return data + bytes([reduce(xor, data)])


def scene_frame(payload, scene_id):
    """Build captured A3 subtype 01 + activation inside an outer 83 frame."""
    scene = decode_scene(payload)
    if type(scene_id) is not int or not 0 <= scene_id <= 65535:
        raise ValueError("Scene ID requires 0..65535")
    if scene["padding_length"]:
        payload = payload[:-scene["padding_length"]]
    count = max(2, 1 + (max(0, len(payload) - 15) + 16) // 17)
    if count > 255:
        raise ValueError("Scene exceeds A3 fragment count limit")
    blocks = [inner_block(bytes([0xA3, 0, 1, count]) + payload[:15])]
    for index in range(1, count):
        start = 15 + (index - 1) * 17
        sequence = 255 if index == count - 1 else index
        blocks.append(inner_block(bytes([0xA3, sequence]) + payload[start:start + 17]))
    blocks.append(inner_block(b"\x33\x05\x04" + scene_id.to_bytes(2, "little")))
    body = b"".join(blocks)
    frame = b"\x55\x01" + struct.pack("<I", len(body)) + b"\x83" + body
    return frame + bytes([sum(frame) & 255])


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("scene", help="Captured Universe scene name, e.g. Earth")
    parser.add_argument("output", type=Path, help="New JSON file (never overwritten)")
    parser.add_argument("--layer", type=int, default=0)
    parser.add_argument("--palette", nargs="+", help="Primary RGB hex entries")
    parser.add_argument("--brightness-scale", type=int, help="Scale selected layer's endpoints, 0..100%%")
    parser.add_argument("--motion-speed-code", type=int, help="Raw speed 0..255; does not enable disabled motion")
    parser.add_argument("--secondary", type=int, default=0)
    parser.add_argument("--motor-speed", type=int, help="Motor speed percent for selected secondary record")
    parser.add_argument("--secondary-palette", nargs="+")
    args = parser.parse_args()
    catalogue = json.loads((ROOT.parent / "universe-scenes-20261102-decoded.json").read_text())
    captured = next((s for s in catalogue["scenes"] if s["name"].casefold() == args.scene.casefold()), None)
    if captured is None:
        parser.error("Unknown scene; use a name from the Universe catalogue")
    try:
        source = bytes.fromhex(captured["logical_payload_including_padding"])
        scene = edit_scene(decode_scene(source), layer=args.layer, palette=args.palette,
                           brightness_scale=args.brightness_scale, motion_speed=args.motion_speed_code,
                           secondary=args.secondary, motor_speed=args.motor_speed,
                           secondary_palette=args.secondary_palette)
        payload = encode_scene(scene)
        frame = scene_frame(payload, captured["scene_id"])
        report = {"base_scene": captured["name"], "scene_id": captured["scene_id"],
                  "source": "universe-scenes-20261102-decoded.json", "decoded": scene,
                  "logical_payload": payload.hex(" "), "uart_frame": frame.hex(" "),
                  "lan_message": {"msg": {"cmd": "ptReal", "data": {"command": [
                      base64.b64encode(frame[i:i + 20]).decode("ascii")
                      for i in range(7, len(frame) - 1, 20)]}}},
                  "activation_id_reused": True}
        with args.output.open("x") as out:
            json.dump(report, out, indent=2)
            out.write("\n")
    except (ValueError, KeyError, TypeError, OSError) as error:
        parser.error(str(error))
    print(f"Saved {args.output}; {len(frame)} UART bytes. Nothing transmitted.")


if __name__ == "__main__":
    main()
