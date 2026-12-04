from copy import deepcopy
import base64
import json
from pathlib import Path
import struct
import subprocess
import sys
import tempfile
import unittest

from analyze_controller import ROOT, SCRIPT_ROOT, decode_scene, reassemble_a3
from scene_codec import edit_scene, encode_scene, scene_frame


class SceneCodecTest(unittest.TestCase):
    def setUp(self):
        self.catalogue = json.loads((ROOT.parent / "universe-scenes-20261102-decoded.json").read_text())
        self.scenes = self.catalogue["scenes"]

    def payload(self, name):
        return bytes.fromhex(next(s for s in self.scenes if s["name"] == name)
                             ["logical_payload_including_padding"])

    def test_all_scenes_and_uart_frames_round_trip(self):
        wire = (ROOT.parent / "captures/h60b0-20261102-164628.bin").read_bytes()
        for scene in self.scenes:
            with self.subTest(scene=scene["name"]):
                payload = bytes.fromhex(scene["logical_payload_including_padding"])
                self.assertEqual(encode_scene(decode_scene(payload)), payload)
                offset = scene["frame_offset"]
                size = struct.unpack_from("<I", wire, offset + 2)[0] + 8
                self.assertEqual(scene_frame(payload, scene["scene_id"]), wire[offset:offset + size])

    def test_earth_variants_round_trip(self):
        capture = json.loads((ROOT.parent / "earth-speed-20261102-decoded.json").read_text())
        wire = (ROOT.parent / "captures/h60b0-20261102-164925.bin").read_bytes()
        for stage in capture["stages"]:
            payload = bytes.fromhex(stage["logical_payload_including_padding"])
            self.assertEqual(encode_scene(decode_scene(payload)), payload)
            offset = stage["frame_offset"]
            size = struct.unpack_from("<I", wire, offset + 2)[0] + 8
            self.assertEqual(scene_frame(payload, int(stage["scene_id_hex"], 16)), wire[offset:offset + size])

    def test_natural_scenes_round_trip(self):
        self.check_catalogue_round_trip("natural", [("Rainbow", 3), ("Moonlight", 21)])

    def test_festival_scenes_round_trip(self):
        self.check_catalogue_round_trip("festival", [])

    def test_emotion_scenes_round_trip(self):
        self.check_catalogue_round_trip("emotion", [("White Light", 99), ("Leisure", 17)], 10)

    def test_funny_scenes_round_trip(self):
        self.check_catalogue_round_trip("funny", [
            ("Gradient", 1), ("Breathe", 2), ("Twinkle", 4), ("Graffiti", 5),
            ("Flow", 6), ("Alternate", 7), ("Gleam", 8), ("Cover", 9), ("Colorful", 10)
        ], 10)

    def test_soothing_scenes_round_trip(self):
        self.check_catalogue_round_trip("soothing", [
            ("Colorful Clouds", 18), ("Moonlight Sprinkles", 19),
            ("Blue Sky & White Clouds", 20), ("Dense fog", 22)
        ], 17)

    def check_catalogue_round_trip(self, category, built_in, expected_count=24):
        catalogue = json.loads((ROOT.parent / f"{category}-scenes-20261102-decoded.json").read_text())
        wire = (ROOT.parent / catalogue["archived_file"].removeprefix("H6080/").removeprefix("H60B0/")).read_bytes()
        self.assertEqual(catalogue["category"], category.title())
        self.assertTrue(all(s["category"] == category.title() for s in catalogue["scenes"]))
        self.assertEqual(len(catalogue["scenes"]), expected_count)
        self.assertEqual([(s["name"], s["scene_id"]) for s in catalogue["scenes"]
                          if s["kind"] == "built_in"], built_in)
        for scene in catalogue["scenes"]:
            for capture in scene["captures"]:
                with self.subTest(scene=scene["name"], offset=capture["frame_offset"]):
                    offset = capture["frame_offset"]
                    size = struct.unpack_from("<I", wire, offset + 2)[0] + 8
                    frame = wire[offset:offset + size]
                    self.assertEqual(sum(frame[:-1]) & 255, frame[-1])
                    if scene["kind"] == "uploaded_recipe":
                        payload = bytes.fromhex(capture["logical_payload_including_padding"])
                        self.assertEqual(encode_scene(decode_scene(payload)), payload)
                        self.assertEqual(scene_frame(payload, scene["scene_id"]), frame)
                    else:
                        self.assertEqual(bytes.fromhex(capture["activation"]), frame[7:-1])

    def test_motor_edit_only_changes_one_wire_field(self):
        payload = self.payload("Earth")
        scene = decode_scene(payload)
        changed = edit_scene(scene, motor_speed=20)
        rebuilt = encode_scene(changed)
        content = payload[:-scene["padding_length"]] if scene["padding_length"] else payload
        self.assertEqual(len(content), len(rebuilt))
        self.assertEqual([i for i, (a, b) in enumerate(zip(content, rebuilt)) if a != b],
                         [scene["secondary"][0]["logical_offset"] + 3])
        self.assertEqual(changed["secondary"][0]["motor_speed_percent"], 20)
        self.assertEqual(scene["secondary"][0]["motor_speed_percent"], 40)

    def test_app_palette_and_speed_edits(self):
        reports = {}
        for name in ("classic-christmas-palettes", "snowing-speed"):
            report = json.loads((ROOT.parent / f"{name}-20261102-decoded.json").read_text())
            wire = (ROOT.parent / report["archived_file"].removeprefix("H6080/").removeprefix("H60B0/")).read_bytes()
            reports[name] = report["stages"]
            for stage in report["stages"]:
                payload = bytes.fromhex(stage["logical_payload_including_padding"])
                self.assertEqual(encode_scene(decode_scene(payload)), payload)
                offset = stage["frame_offset"]
                size = struct.unpack_from("<I", wire, offset + 2)[0] + 8
                self.assertEqual(scene_frame(payload, stage["scene_id"]), wire[offset:offset + size])

        christmas = [decode_scene(bytes.fromhex(s["logical_payload_including_padding"]))
                     for s in reports["classic-christmas-palettes"]]
        self.assertNotEqual(christmas[0]["layers"][0]["colors"], christmas[1]["layers"][0]["colors"])
        for layer, original in zip(christmas[1]["layers"], christmas[0]["layers"]):
            layer["colors"] = original["colors"]
        self.assertEqual(encode_scene(christmas[0]), encode_scene(christmas[1]))

        snow = reports["snowing-speed"]
        self.assertEqual(snow[0]["logical_payload_including_padding"],
                         snow[2]["logical_payload_including_padding"])
        for stage, ramp1, ramp2, motor, effect in zip(snow, [204, 201, 204, 206, 209],
                                                    [201, 198, 201, 204, 206],
                                                    [35, 20, 35, 50, 35], [50, 50, 50, 65, 50]):
            decoded = decode_scene(bytes.fromhex(stage["logical_payload_including_padding"]))
            self.assertEqual(decoded["layers"][1]["brightness"][0]["speed_raw"], ramp1)
            self.assertEqual(decoded["layers"][2]["brightness"][0]["speed_raw"], ramp2)
            self.assertEqual([r["motor_speed_percent"] for r in decoded["secondary"]], [motor] * 3)
            self.assertEqual([r["color_effect_speed"] for r in decoded["secondary"]], [effect] * 3)

    def test_palette_resize_and_fragment_checksums(self):
        scene = decode_scene(self.payload("Earth"))
        for palette in (["FF0000", "00FF00", "0000FF"], ["FFFFFF"]):
            changed = edit_scene(scene, palette=palette, secondary_palette=["FFFFFE"])
            self.assertEqual(changed["layers"][0]["colors"], palette)
            self.assertEqual(changed["secondary"][0]["palette_channels"], [[0, 0, 0, 0, 255]])
            frame = scene_frame(encode_scene(changed), 0x3605)
            self.assertEqual(sum(frame[:-1]) & 255, frame[-1])
            data = frame[7:-1]
            self.assertEqual(struct.unpack_from("<I", frame, 2)[0], len(data))
            blocks = [data[i:i + 20] for i in range(0, len(data), 20)]
            decoded = decode_scene(reassemble_a3(blocks[:-1]))
            self.assertEqual(decoded["layers"][0]["colors"], palette)
            self.assertEqual(blocks[-1][:5], b"\x33\x05\x04\x05\x36")

    def test_brightness_and_motion_edits(self):
        scene = decode_scene(self.payload("Earth"))
        changed = edit_scene(scene, brightness_scale=50)
        self.assertEqual(changed["layers"][0]["brightness"][0]["high"], 64)
        self.assertEqual(changed["layers"][0]["brightness"][0]["low"], 21)
        self.assertEqual(changed["layers"][1:], scene["layers"][1:])
        changed = edit_scene(scene, layer=1, motion_speed=209)
        self.assertEqual(changed["layers"][1]["motion_update_ticks"], 19)
        self.assertEqual(changed["layers"][0], scene["layers"][0])

    def test_short_secondary_record_preserved(self):
        scene = decode_scene(self.payload("Earth"))
        scene["secondary"][0]["body_size"] = 9
        payload = encode_scene(scene)
        self.assertEqual(encode_scene(decode_scene(payload)), payload)

    def test_invalid_edits_rejected(self):
        scene = decode_scene(self.payload("Earth"))
        for changes in ({"motor_speed": -1}, {"motor_speed": 101}, {"motor_speed": True},
                        {"brightness_scale": 101}, {"motion_speed": 256}, {"layer": -1},
                        {"secondary": 99}, {"palette": []}, {"palette": ["FFFF"]},
                        {"secondary_palette": ["FF0000"] * 9}):
            with self.subTest(changes=changes), self.assertRaises(ValueError):
                edit_scene(scene, **changes)
        broken = deepcopy(scene)
        broken["layers"][0]["motion_raw"] = "00"
        with self.assertRaises(ValueError):
            encode_scene(broken)

    def test_cli_lan_bundle_and_no_overwrite(self):
        with tempfile.TemporaryDirectory() as folder:
            output = Path(folder) / "edited scene.json"
            command = [sys.executable, str(SCRIPT_ROOT / "scene_codec.py"), "Earth", str(output),
                       "--palette", "FF0000"]
            run = subprocess.run(command, capture_output=True, text=True)
            self.assertEqual(run.returncode, 0, run.stderr)
            saved = output.read_bytes()
            bundle = json.loads(saved)
            frame = bytes.fromhex(bundle["uart_frame"])
            commands = bundle["lan_message"]["msg"]["data"]["command"]
            self.assertEqual(b"".join(base64.b64decode(c) for c in commands), frame[7:-1])
            self.assertEqual(bundle["decoded"]["layers"][0]["colors"], ["FF0000"])
            self.assertEqual(bundle["decoded"]["secondary"][0]["motor_speed_percent"], 40)
            self.assertEqual(subprocess.run(command, capture_output=True).returncode, 2)
            self.assertEqual(output.read_bytes(), saved)


if __name__ == "__main__":
    unittest.main()
