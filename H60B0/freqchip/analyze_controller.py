"""Offline inventory and capture decoding, based on the FR8018HD Ghidra traces."""
import hashlib
import json
from pathlib import Path
import struct
from functools import reduce
from operator import xor

SCRIPT_ROOT = Path(__file__).parent
ROOT = SCRIPT_ROOT.parent / "private" / "freqchip"
EXPECTED_SHA256 = "403d3613344f38d9f83c49063a222593e4328804df1e5984b6d8efc005c40cdf"


def capture_blocks(frame):
    if "blocks" in frame:
        return [bytes.fromhex(x) for x in frame["blocks"]]
    data = bytes.fromhex(frame["payload"])
    if len(data) % 20:
        raise ValueError("Capture does not contain complete nested blocks")
    return [data[i:i + 20] for i in range(0, len(data), 20)]


def reassemble_a3(blocks):
    if len(blocks) < 2:
        raise ValueError("Expected first and final A3 fragments")
    for block in blocks:
        if len(block) != 20 or block[0] != 0xA3 or reduce(xor, block) != 0:
            raise ValueError("Invalid A3 block/checksum")
    if blocks[0][1] != 0 or blocks[0][3] != len(blocks):
        raise ValueError("Invalid first fragment/count")
    if blocks[-1][1] != 0xFF:
        raise ValueError("Missing final fragment")
    for index, block in enumerate(blocks[1:-1], 1):
        if block[1] != index:
            raise ValueError("Missing or reordered fragment")
    return blocks[0][4:19] + b"".join(block[2:19] for block in blocks[1:])


def colors(data, count):
    if count > 10 or len(data) < count * 3:
        raise ValueError("Invalid palette length")
    return [data[i:i + 3].hex().upper() for i in range(0, count * 3, 3)]


def decode_scene(payload):
    """Decode mixed-scene records traced in FR8018HD 0101BF3E/01015174."""
    if len(payload) < 3 or payload[0] != 0x5A:
        raise ValueError("Expected mixed scene family 5A")
    primary_end = 3 + int.from_bytes(payload[1:3], "big")
    if primary_end >= len(payload) or primary_end < 4:
        raise ValueError("Invalid primary scene length")
    primary = payload[3:primary_end]
    if not 1 <= primary[0] <= 10:
        raise ValueError("Invalid primary layer count")
    layers = []
    pos = 1
    for _ in range(primary[0]):
        if pos >= len(primary):
            raise ValueError("Missing primary record")
        size = primary[pos]
        body_offset = 3 + pos + 1
        body = primary[pos + 1:pos + 1 + size]
        if len(body) != size or size < 10 or body[1] > 3:
            raise ValueError("Invalid primary record")
        count = body[5]
        color_pos = 6 + count * 6
        if color_pos + 4 > len(body):
            raise ValueError("Truncated brightness records")
        palette_count = body[color_pos + 3]
        tail_pos = color_pos + 4 + palette_count * 3
        if tail_pos + 10 > len(body):
            raise ValueError("Truncated palette or layer controls")
        tail = body[tail_pos:]
        target_count = tail[8]
        # shortcut: firmware copies at most two selectors; reject other counts until their layout is traced.
        if target_count > 2 or len(tail) != 10 + target_count:
            raise ValueError("Unsupported target selector layout")
        brightness = []
        for index in range(count):
            at = 6 + index * 6
            high, low, shape, speed, high_hold, low_hold = body[at:at + 6]
            if shape > 3:
                raise ValueError("Unsupported brightness shape")
            brightness.append({
                "logical_offset": body_offset + at,
                "high": high, "low": low, "shape": shape,
                "speed_raw": speed,
                "step": None if speed == 255 else max(1, speed - 199),
                "update_ticks": 1 if speed > 200 else 201 - speed,
                "instant": speed == 255,
                "high_hold_ticks": high_hold, "low_hold_ticks": low_hold,
            })
        # 0101BEA8 maps the coarse movement codes to the renderer's counter threshold.
        motion_codes = (255, 252, 249, 247, 244, 242, 239, 237, 234, 232, 229,
                        226, 224, 221, 219, 216, 214, 211, 209, 206, 204)
        motion_speed = tail[2]
        mapped_speed = (motion_speed + 15 if motion_speed < 204 else
                        dict(zip(motion_codes, range(255, 234, -1))).get(motion_speed, motion_speed))
        layers.append({
            "logical_offset": body_offset, "body_size": size,
            "geometry_raw": body[0], "render_mode": body[1],
            "spatial_raw": body[2:4].hex(" "), "brightness_options_raw": body[4],
            "brightness": brightness,
            "color_options_raw": body[color_pos],
            "color_mode": body[color_pos] & 15,
            "color_reverse": bool(body[color_pos] >> 6),
            "color_transition_speed_raw": body[color_pos + 1],
            "color_hold_ticks": body[color_pos + 2],
            "colors": colors(body[color_pos + 4:tail_pos], palette_count),
            "motion_raw": tail[:3].hex(" "),
            "motion_enabled": bool(tail[0] >> 4), "motion_mode": tail[0] & 15,
            "motion_step": tail[1] + 1, "motion_speed_raw": motion_speed,
            "motion_update_ticks": 256 - mapped_speed,
            "motion_speed_logical_offset": body_offset + tail_pos + 2,
            "shift_raw": tail[3:6].hex(" "),
            "shift_enabled": bool(tail[3] >> 4), "shift_mode": tail[3] & 15,
            "shift_step": tail[4] + 1, "shift_update_ticks": 256 - tail[5],
            "auxiliary_raw": tail[6], "blend_priority": tail[6],
            "window_override": tail[6] == 255,
            "target_mode_raw": tail[7], "target_selectors": list(tail[9:9 + target_count]),
            "sync_group_raw": tail[-1],
        })
        pos += size + 1
    if pos != len(primary):
        raise ValueError("Unexpected primary trailing bytes")
    secondary = payload[primary_end:]
    if len(secondary) < 3:
        raise ValueError("Missing secondary scene header")
    secondary_end = 2 + int.from_bytes(secondary[:2], "big")
    if secondary_end > len(secondary) or secondary_end < 3 or not 1 <= secondary[2] <= 5:
        raise ValueError("Invalid secondary scene length/count")
    records = []
    pos = 3
    for _ in range(secondary[2]):
        if pos >= secondary_end:
            raise ValueError("Missing secondary record")
        size = secondary[pos]
        body = secondary[pos + 1:pos + size + 1]
        if size < 9 or size > 34 or pos + size + 1 > secondary_end:
            raise ValueError("Invalid secondary record")
        palette_count = body[9] if size >= 10 else 0
        if palette_count > 8 or size != (10 + palette_count * 3 if size >= 10 else 9):
            raise ValueError("Invalid secondary palette")
        duration = int.from_bytes(body[7:9], "big")
        palette = colors(body[10:], palette_count)
        records.append({
            "logical_offset": primary_end + pos + 1, "body_size": size,
            "mode_raw": body[0], "ignored_raw": body[1], "options_raw": body[2],
            "speed_raw": body[3], "motor_speed_percent": min(body[3], 100),
            "motor_initial_direction": {1: 0, 2: 1, 3: 0, 4: 1}.get(body[0]),
            "motor_reversal_interval_ms": body[2] * 1000 if body[0] in (3, 4) else None,
            "brightness_percent": body[4],
            "color_effect_raw": body[5],
            "color_effect": {0: "no_color_update", 1: "fade", 2: "chase", 3: "step",
                             4: "breathe", 5: "flash"}.get(body[5], "unknown"),
            "color_effect_speed": body[6],
            "duration_units_100ms": duration,
            "advance_after_ms": duration * 100 if duration > 1 and secondary[2] > 1 else None,
            "colors": palette,
            "palette_channels": [([0, 0, 0, 255, 0] if c == "FFFFFF" else
                                  [0, 0, 0, 0, 255] if c == "FFFFFE" else
                                  list(bytes.fromhex(c)) + [0, 0]) for c in palette],
        })
        pos += size + 1
    if pos != secondary_end or any(secondary[secondary_end:]):
        raise ValueError("Unexpected secondary trailing bytes")
    return {"family": "mixed_scene", "primary_length": len(primary), "layers": layers,
            "secondary_length": secondary_end - 2, "secondary": records,
            "padding_length": len(secondary) - secondary_end}


def decode_upload(payload):
    if len(payload) < 2:
        raise ValueError("Truncated upload")
    family, mode = payload[:2]
    data = payload[1:]
    if family == 0x5A:
        return decode_scene(payload)
    if family == 0x0B and mode == 1:
        if len(payload) < 9:
            raise ValueError("Truncated scene preset header")
        size = int.from_bytes(payload[7:9], "little")
        if len(payload) < 9 + size:
            raise ValueError("Truncated scene preset recipe")
        return {"family": "scene_preset", "scene_id": int.from_bytes(payload[2:4], "little"),
                "auxiliary": int.from_bytes(payload[4:6], "little"), "recipe_family": payload[6],
                "recipe_length": size, "recipe_hex": payload[9:9 + size].hex(" ")}
    if family == 0x41:
        if len(data) < 2:
            raise ValueError("Truncated music palette header")
        count = data[1]
        result = {"family": "music", "mode": mode, "colors": colors(data[2:], count)}
        end = 2 + count * 3
        if mode == 0x33:
            if len(data) < end + 4:
                raise ValueError("Truncated Hopping settings")
            result.update(background=data[end:end + 3].hex().upper(), relative_brightness=data[end + 3])
        if mode in (0x30, 0x31, 0x72):
            if len(data) < end + 1:
                raise ValueError("Truncated music style")
            result["style_raw"] = data[end]
            result["style"] = {0: "Dynamic", 1: "Calm"}.get(data[end], "Unknown")
        return result
    if family == 0x58 and 1 <= mode <= 10:
        if len(payload) < 5:
            raise ValueError("Truncated standalone DIY header")
        count = payload[4]
        end = 5 + count * 3
        palette = colors(payload[5:], count)
        result = {"family": "DIY", "mode": mode,
                  "effect": {1: "gradual", 2: "breath", 3: "flash", 4: "rainbow",
                             5: "colorwall", 6: "flow", 7: "alternate", 8: "twilight",
                             9: "spread", 10: "colorful"}[mode],
                  "submode": payload[2], "speed": payload[3]}
        if mode == 8:
            if end >= len(payload):
                raise ValueError("Missing standalone Gleam second palette")
            second_count = payload[end]
            result["palettes"] = [palette, colors(payload[end + 1:], second_count)]
            end += 1 + second_count * 3
        else:
            result["colors"] = palette
        if any(payload[end:]):
            raise ValueError("Unexpected standalone DIY trailing bytes")
        result["padding_length"] = len(payload) - end
        return result
    if family != 0x58 or mode != 0x0D:
        return {"family": family, "mode": mode, "raw": data.hex(" ")}
    tracks = []
    pos = 1
    for index in range(2):
        if len(data) < pos + 2:
            raise ValueError("Missing DIY track")
        effect, size = data[pos:pos + 2]
        body = data[pos + 2:pos + 2 + size]
        if len(body) != size:
            raise ValueError("Truncated DIY track")
        track = {"effect": effect, "body_size": size}
        if effect != 0:
            if len(body) < 3:
                raise ValueError("Truncated DIY palette header")
            submode, speed, count = body[:3]
            palette = colors(body[3:], count)
            track.update(submode=submode, speed=speed)
            end = 3 + count * 3
            if effect == 8:
                if end >= len(body):
                    raise ValueError("Missing DIY Gleam second palette")
                second_count = body[end]
                track["palettes"] = [palette, colors(body[end + 1:], second_count)]
                end += 1 + second_count * 3
            else:
                track["colors"] = palette
            if index == 0:
                if len(body) < end + 2:
                    raise ValueError("Missing DIY motor settings")
                track.update(motor_direction=body[end], motor_speed=body[end + 1])
                end += 2
            if end != len(body):
                raise ValueError("Unexpected DIY track trailing bytes")
        else:
            if size:
                raise ValueError("Disabled DIY track must have empty body")
            track["raw"] = body.hex(" ")
        tracks.append(track)
        pos += size + 2
    if any(data[pos:]):
        raise ValueError("Unexpected DIY trailing bytes")
    return {"family": "DIY", "mode": mode, "tracks": tracks}


def inventory(image):
    if len(image) != 0x100000 or hashlib.sha256(image).hexdigest() != EXPECTED_SHA256:
        raise ValueError("Unexpected controller image")

    def string(address):
        if not 0x1000000 <= address < 0x1069000:
            raise ValueError("String outside analyzed firmware")
        return image[address - 0x1000000:].split(b"\0", 1)[0].decode("ascii")

    report = {"sha256": EXPECTED_SHA256, "model": string(0x1049730), "dispatch": {}}
    for offset in range(0x483C4, 0x48400, 12):
        family, table, count = struct.unpack_from("<III", image, offset)
        rows = []
        for i in range(count):
            command, function = struct.unpack_from("<II", image, table - 0x1000000 + i * 8)
            rows.append({"command": f"{command:02X}", "handler": f"{function & ~1:08X}"})
        report["dispatch"][f"{family:02X}"] = rows
    for name, start, count, stride in (("legacy_scenes", 0x4F3DC, 23, 12),
                                        ("DIY_effects", 0x4F4F0, 13, 12),
                                        ("music_effects", 0x4F58C, 9, 16)):
        report[name] = []
        for i in range(count):
            address, identifier = struct.unpack_from("<II", image, start + i * stride)
            report[name].append({"id": identifier, "name": string(address)})
    return report


def main():
    image = (ROOT / "h60b0-fr8018hd-full-backup-20261102.bin").read_bytes()
    report = inventory(image)
    report["captured_uploads"] = {}
    for name in ("sea-diy-20261102-decoded.json", "music-20261102-decoded.json",
                 "hopping-20261102-decoded.json", "hopping-purple-removed-decoded.json",
                 "bloom-20261102-decoded.json", "rhythm-20261102-decoded.json",
                 "shiny-20261102-decoded.json", "meteor-preset-add-20261102-decoded.json",
                 "leisure-preset-add-20261102-decoded.json"):
        capture = json.loads((ROOT.parent / name).read_text())
        decoded = []
        for frame in capture["frames"]:
            if frame["direction"] != "send" or frame["cmd"] != "83":
                continue
            blocks = capture_blocks(frame)
            fragments = [b for b in blocks if b[0] == 0xA3]
            if fragments:
                decoded.append(decode_upload(reassemble_a3(fragments)))
        report["captured_uploads"][name] = {"source_sha256": capture["source_sha256"], "uploads": decoded}
    output = ROOT / "controller-inventory.json"
    output.write_text(json.dumps(report, indent=2) + "\n")
    print(f"Saved {output}; {sum(map(len, report['dispatch'].values()))} registered command handlers")


if __name__ == "__main__":
    main()
