import json
import unittest
from analyze_controller import ROOT, SCRIPT_ROOT, capture_blocks, decode_scene, decode_upload, inventory, reassemble_a3


class AnalysisTest(unittest.TestCase):
    def test_advanced_diy_effect_lists(self):
        for role, expected in (("projector", [1, 2, 4, 11, 12, 0]),
                               ("ring", [1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 0])):
            report = json.loads((ROOT.parent / f"diy-advanced-{role}-effects-20261102-decoded.json").read_text())
            self.assertEqual(len(report["frames"]), len(expected))
            for frame, effect in zip(report["frames"], expected):
                with self.subTest(role=role, effect=effect):
                    payload = reassemble_a3(capture_blocks(frame)[:-1])
                    decoded = decode_upload(payload)
                    edited = decoded["tracks"][0 if role == "projector" else 1]
                    self.assertEqual(edited["effect"], effect)
                    if effect == 0:
                        self.assertEqual(edited, {"effect": 0, "body_size": 0, "raw": ""})
                    if effect == 8:
                        self.assertEqual(edited["palettes"], [["010101"], ["00FF00", "FFFFFF"]])
                    rebuilt = b"\x58\x0d"
                    for track in decoded["tracks"]:
                        body = b""
                        if track["effect"]:
                            body = bytes([track["submode"], track["speed"]])
                            palettes = track["palettes"] if track["effect"] == 8 else [track["colors"]]
                            for palette in palettes:
                                body += bytes([len(palette)]) + b"".join(bytes.fromhex(c) for c in palette)
                            if "motor_direction" in track:
                                body += bytes([track["motor_direction"], track["motor_speed"]])
                        self.assertEqual(len(body), track["body_size"])
                        rebuilt += bytes([track["effect"], len(body)]) + body
                    self.assertEqual(rebuilt + bytes(len(payload) - len(rebuilt)), payload)
        for payload in (bytes.fromhex("58 0d 00 01 ff 00 00"),
                        bytes.fromhex("58 0d 00 00 00 00 01"),
                        bytes.fromhex("58 0d 00 00 08 03 00 32 00"),
                        bytes.fromhex("58 0d 00 00 01 04 00 32 00 01")):
            with self.assertRaises(ValueError):
                decode_upload(payload)

    def test_advanced_diy_motor_controls(self):
        report = json.loads((ROOT.parent / "diy-advanced-motor-20261102-decoded.json").read_text())
        self.assertEqual(len(report["frames"]), 4)
        payloads = []
        for frame, speed, direction in zip(report["frames"], [0, 100, 100, 100], [1, 1, 2, 3]):
            payload = reassemble_a3(capture_blocks(frame)[:-1])
            decoded = decode_upload(payload)
            projector, ring = decoded["tracks"]
            self.assertEqual(projector["motor_speed"], speed)
            self.assertEqual(projector["motor_direction"], direction)
            self.assertEqual(projector["speed"], 100)
            self.assertEqual(projector["colors"], ["FF0000", "0000FF"])
            self.assertEqual(ring, {"effect": 2, "body_size": 9, "submode": 0,
                                   "speed": 50, "colors": ["00FF00", "FFFFFF"]})
            normalized = bytearray(payload)
            normalized[13:15] = b"\x01\x00"
            payloads.append(normalized)
        self.assertTrue(all(p == payloads[0] for p in payloads))

    def test_advanced_diy_projector_speed(self):
        report = json.loads((ROOT.parent / "diy-advanced-projector-speed-20261102-decoded.json").read_text())
        payloads = []
        for frame, speed in zip(report["frames"], [51, 100]):
            payload = reassemble_a3(capture_blocks(frame)[:-1])
            decoded = decode_upload(payload)
            self.assertEqual(decoded["mode"], 13)
            projector, ring = decoded["tracks"]
            self.assertEqual(projector, {"effect": 1, "body_size": 11, "submode": 0,
                                        "speed": speed, "colors": ["FF0000", "0000FF"],
                                        "motor_direction": 1, "motor_speed": 50})
            self.assertEqual(ring, {"effect": 2, "body_size": 9, "submode": 0,
                                   "speed": 50, "colors": ["00FF00", "FFFFFF"]})
            rebuilt = b"\x58\x0d"
            for track in decoded["tracks"]:
                body = bytes([track["submode"], track["speed"], len(track["colors"])])
                body += b"".join(bytes.fromhex(c) for c in track["colors"])
                if "motor_direction" in track:
                    body += bytes([track["motor_direction"], track["motor_speed"]])
                rebuilt += bytes([track["effect"], len(body)]) + body
            self.assertEqual(rebuilt + bytes(len(payload) - len(rebuilt)), payload)
            payloads.append(payload)
        self.assertEqual([i for i, (a, b) in enumerate(zip(*payloads)) if a != b], [5])

    def test_gleam_background_edit(self):
        report = json.loads((ROOT.parent / "diy-gleam-background-20261102-decoded.json").read_text())
        modes = json.loads((ROOT.parent / "diy-simple-modes-20261102-decoded.json").read_text())
        before = bytes.fromhex(next(s for s in modes["stages"] if s["app_name"] == "Gleam")
                               ["logical_payload_including_padding"])
        after = reassemble_a3(capture_blocks(report["frames"][0])[:-1])
        self.assertEqual(len(before), len(after))
        self.assertEqual([i for i, (a, b) in enumerate(zip(before, after)) if a != b], [5, 6, 7])
        self.assertEqual(decode_upload(before)["palettes"], [["010101"], ["FF0000", "00FF00"]])
        self.assertEqual(decode_upload(after)["palettes"], [["FF0000"], ["FF0000", "00FF00"]])
        self.assertEqual(after, bytes.fromhex(report["logical_payload_including_padding"]))

    def test_all_simple_diy_modes(self):
        report = json.loads((ROOT.parent / "diy-simple-modes-20261102-decoded.json").read_text())
        self.assertEqual(len(report["stages"]), 10)
        names = ["gradual", "breath", "flash", "rainbow", "colorwall", "flow",
                 "alternate", "twilight", "spread", "colorful"]
        for mode, (frame, stage) in enumerate(zip(report["frames"], report["stages"]), 1):
            with self.subTest(mode=mode):
                payload = reassemble_a3(capture_blocks(frame)[:-1])
                decoded = decode_upload(payload)
                self.assertEqual(decoded["mode"], mode)
                self.assertEqual(decoded["effect"], names[mode - 1])
                self.assertEqual(decoded["speed"], 100)
                self.assertEqual(decoded["submode"], 1 if mode == 9 else 0)
                palettes = decoded["palettes"] if mode == 8 else [decoded["colors"]]
                self.assertEqual(palettes, [["010101"], ["FF0000", "00FF00"]]
                                 if mode == 8 else [["FF0000", "00FF00"]])
                rebuilt = bytes([0x58, mode, decoded["submode"], decoded["speed"]])
                for palette in palettes:
                    rebuilt += bytes([len(palette)]) + b"".join(bytes.fromhex(c) for c in palette)
                rebuilt += bytes(decoded["padding_length"])
                self.assertEqual(rebuilt, payload)
        for payload in (bytes.fromhex("58 08 00 64 01 01 01 01"),
                        bytes.fromhex("58 08 00 64 01 01 01 01 02 ff 00 00"),
                        bytes.fromhex("58 08 00 64 00 00 01")):
            with self.assertRaises(ValueError):
                decode_upload(payload)

    def test_simple_diy_gradient_edits(self):
        report = json.loads((ROOT.parent / "diy-gradient-20261102-decoded.json").read_text())
        decoded = []
        for frame, stage in zip(report["frames"], report["stages"]):
            payload = reassemble_a3(capture_blocks(frame)[:-1])
            self.assertEqual(payload, bytes.fromhex(stage["logical_payload_including_padding"]))
            item = decode_upload(payload)
            self.assertEqual(item["family"], "DIY")
            self.assertEqual(item["mode"], 1)
            self.assertEqual(item["submode"], 0)
            self.assertEqual(item["padding_length"], 21)
            decoded.append(item)
        self.assertEqual([d["speed"] for d in decoded], [1, 100, 100])
        self.assertEqual([d["colors"] for d in decoded], [
            ["FF0000", "0000FF"], ["FF0000", "0000FF"], ["FF0000", "00FF00"]])
        for payload in (b"\x58\x01", bytes.fromhex("58 01 00 01 02 ff 00 00"),
                        bytes.fromhex("58 01 00 01 01 ff 00 00 01")):
            with self.assertRaises(ValueError):
                decode_upload(payload)

    def test_universe_scene_records(self):
        catalogue = json.loads((ROOT.parent / "universe-scenes-20261102-decoded.json").read_text())
        self.assertEqual(len(catalogue["scenes"]), 17)
        for scene in catalogue["scenes"]:
            with self.subTest(scene=scene["name"]):
                decoded = decode_upload(bytes.fromhex(scene["logical_payload_including_padding"]))
                self.assertEqual(decoded["primary_length"], scene["first_program_length"])
                self.assertGreater(len(decoded["layers"]), 0)
                self.assertGreater(len(decoded["secondary"]), 0)

    def test_earth_scene_speed_semantics(self):
        stages = json.loads((ROOT.parent / "earth-speed-20261102-decoded.json").read_text())["stages"]
        decoded = [decode_scene(bytes.fromhex(s["logical_payload_including_padding"])) for s in stages]
        self.assertEqual(decoded[0], decoded[-1])
        self.assertEqual([s["layers"][0]["brightness"][0]["step"] for s in decoded], [2, 5, 1, 2])
        self.assertEqual([s["layers"][0]["brightness"][0]["update_ticks"] for s in decoded], [1, 1, 3, 1])
        self.assertEqual([s["secondary"][0]["speed_raw"] for s in decoded], [40, 60, 20, 40])
        self.assertEqual([s["layers"][1]["motion_update_ticks"] for s in decoded], [21, 19, 21, 21])
        self.assertTrue(decoded[0]["layers"][1]["motion_enabled"])
        self.assertFalse(decoded[0]["layers"][0]["motion_enabled"])
        self.assertEqual(decoded[0]["layers"][0]["colors"], ["005FFF"])
        self.assertEqual(decoded[0]["layers"][0]["target_selectors"], [0, 1])
        for s in decoded:
            self.assertEqual(s["layers"][1]["motion_speed_logical_offset"], 64)
            self.assertEqual([b["logical_offset"] + 3 for layer in s["layers"] for b in layer["brightness"]],
                             [14, 20, 52, 84])

    def test_mixed_scene_rejects_bad_boundaries(self):
        scene = json.loads((ROOT.parent / "universe-scenes-20261102-decoded.json").read_text())["scenes"][0]
        original = bytes.fromhex(scene["logical_payload_including_padding"])
        broken = bytearray(original)
        broken[4] = 255  # First primary record extends beyond its program.
        bad_secondary = bytearray(original)
        bad_secondary[3 + scene["first_program_length"] + 3] = 255
        for data in (b"", original[:2], original[:20], bytes(broken), bytes(bad_secondary), original + b"\x01"):
            with self.assertRaises(ValueError):
                decode_scene(data)

    def test_secondary_motor_and_palette_semantics(self):
        scenes = json.loads((ROOT.parent / "universe-scenes-20261102-decoded.json").read_text())["scenes"]
        decoded = {s["name"]: decode_scene(bytes.fromhex(s["logical_payload_including_padding"]))
                   for s in scenes}
        earth = decoded["Earth"]["secondary"][0]
        self.assertEqual(earth["motor_speed_percent"], 40)
        self.assertEqual(earth["motor_initial_direction"], 0)
        self.assertIsNone(earth["motor_reversal_interval_ms"])
        self.assertIsNone(earth["advance_after_ms"])  # Duration 1 holds this step.
        self.assertEqual(decoded["Space Walk"]["secondary"][0]["motor_reversal_interval_ms"], 5000)
        moving_layer = decoded["Space Walk"]["layers"][1]
        self.assertTrue(moving_layer["shift_enabled"])
        self.assertEqual(moving_layer["shift_step"], 2)
        self.assertEqual(moving_layer["shift_update_ticks"], 65)
        self.assertEqual(moving_layer["blend_priority"], 1)
        self.assertFalse(moving_layer["window_override"])
        voyage = decoded["Interstellar Voyage"]["secondary"][0]
        self.assertEqual(voyage["motor_initial_direction"], 0)
        self.assertEqual(voyage["motor_reversal_interval_ms"], 10000)
        self.assertEqual(voyage["color_effect"], "fade")
        self.assertEqual(voyage["palette_channels"][2], [0, 0, 0, 255, 0])
        self.assertEqual(decoded["Venus"]["secondary"][0]["palette_channels"][0], [0, 0, 0, 0, 255])
        payload = bytearray(bytes.fromhex(scenes[0]["logical_payload_including_padding"]))
        body_at = decoded[scenes[0]["name"]]["secondary"][0]["logical_offset"]
        payload[body_at + 7:body_at + 9] = (25).to_bytes(2, "big")
        self.assertEqual(decode_scene(payload)["secondary"][0]["advance_after_ms"], 2500)
        payload[body_at + 3] = 255
        self.assertEqual(decode_scene(payload)["secondary"][0]["motor_speed_percent"], 100)

    def captured_uploads(self, filename):
        capture = json.loads((ROOT.parent / filename).read_text())
        uploads = []
        for frame in capture["frames"]:
            if frame["direction"] == "send" and frame["cmd"] == "83":
                blocks = [x for x in capture_blocks(frame) if x[0] == 0xA3]
                if blocks:
                    uploads.append(blocks)
        return uploads

    def test_sea_two_tracks(self):
        blocks = self.captured_uploads("sea-diy-20261102-decoded.json")[0]
        decoded = decode_upload(reassemble_a3(blocks))
        self.assertEqual(decoded["family"], "DIY")
        first, second = decoded["tracks"]
        self.assertEqual(first, {"effect": 1, "body_size": 14, "submode": 0, "speed": 89,
                                 "colors": ["00FF00", "0000FF", "00FFFF"],
                                 "motor_direction": 1, "motor_speed": 15})
        self.assertEqual(second, {"effect": 10, "body_size": 12, "submode": 0, "speed": 100,
                                  "colors": ["00FF00", "0000FF", "00FFFF"]})
        self.assertNotEqual(blocks[0][4], 98)  # 58 is the family; activation carries ID 0062.

    def test_music_palette_removal(self):
        pairs = self.captured_uploads("music-20261102-decoded.json")
        decoded = [decode_upload(reassemble_a3(x)) for x in pairs]
        self.assertEqual([x["mode"] for x in decoded], [0x83, 0x83])
        self.assertEqual(decoded[0]["colors"][-1], "8B00FF")
        self.assertEqual(decoded[0]["colors"][:-1], decoded[1]["colors"])

    def test_hopping_background_and_relative_brightness(self):
        decoded = [decode_upload(reassemble_a3(x)) for x in
                   self.captured_uploads("hopping-20261102-decoded.json")]
        self.assertEqual([(x["background"], x["relative_brightness"]) for x in decoded],
                         [("010101", 25), ("FF0000", 25), ("FF0000", 36)])
        final = decode_upload(reassemble_a3(self.captured_uploads("hopping-purple-removed-decoded.json")[0]))
        self.assertEqual(final["colors"], decoded[-1]["colors"][:-1])
        self.assertEqual((final["background"], final["relative_brightness"]), ("FF0000", 36))

    def test_invalid_fragments_and_truncation(self):
        blocks = self.captured_uploads("sea-diy-20261102-decoded.json")[0]
        corrupt = blocks[0][:-1] + bytes([blocks[0][-1] ^ 1])
        for fragments in ([blocks[0]], [corrupt, blocks[1]], blocks[::-1]):
            with self.assertRaises(ValueError):
                reassemble_a3(fragments)
        with self.assertRaises(ValueError):
            decode_upload(reassemble_a3(blocks)[:9])
        with self.assertRaises(ValueError):
            decode_upload(bytes.fromhex("41 83"))

    def test_bloom_style_and_palette(self):
        decoded = [decode_upload(reassemble_a3(x)) for x in
                   self.captured_uploads("bloom-20261102-decoded.json")]
        self.assertEqual([x["style_raw"] for x in decoded], [1, 0, 1, 1])
        self.assertEqual([x["style"] for x in decoded], ["Calm", "Dynamic", "Calm", "Calm"])
        self.assertEqual([len(x["colors"]) for x in decoded], [7, 7, 7, 6])
        self.assertEqual(decoded[0]["colors"], decoded[1]["colors"])
        self.assertEqual(decoded[1]["colors"], decoded[2]["colors"])
        self.assertEqual(decoded[2]["colors"][-1], "8B00FF")
        self.assertEqual(decoded[2]["colors"][:-1], decoded[3]["colors"])
        with self.assertRaises(ValueError):
            decode_upload(bytes.fromhex("41 30 00"))

    def test_rhythm_style_and_palette(self):
        decoded = [decode_upload(reassemble_a3(x)) for x in
                   self.captured_uploads("rhythm-20261102-decoded.json")]
        self.assertEqual([x["style"] for x in decoded], ["Calm", "Dynamic", "Calm", "Calm"])
        self.assertEqual([len(x["colors"]) for x in decoded], [7, 7, 7, 6])
        self.assertEqual(decoded[0]["colors"], decoded[1]["colors"])
        self.assertEqual(decoded[1]["colors"], decoded[2]["colors"])
        self.assertEqual(decoded[2]["colors"][-1], "8B00FF")
        self.assertEqual(decoded[2]["colors"][:-1], decoded[3]["colors"])

    def test_shiny_style_and_palette(self):
        decoded = [decode_upload(reassemble_a3(x)) for x in
                   self.captured_uploads("shiny-20261102-decoded.json")]
        self.assertEqual([x["mode"] for x in decoded], [0x31] * 4)
        self.assertEqual([x["style"] for x in decoded], ["Calm", "Dynamic", "Calm", "Calm"])
        self.assertEqual([len(x["colors"]) for x in decoded], [7, 7, 7, 6])
        self.assertEqual(decoded[0]["colors"], decoded[1]["colors"])
        self.assertEqual(decoded[1]["colors"], decoded[2]["colors"])
        self.assertEqual(decoded[2]["colors"][-1], "8B00FF")
        self.assertEqual(decoded[2]["colors"][:-1], decoded[3]["colors"])

    def test_exact_image_and_tables(self):
        image = (ROOT / "h60b0-fr8018hd-full-backup-20261102.bin").read_bytes()
        report = inventory(image)
        self.assertEqual(report["model"], "H60B0")
        self.assertEqual([len(report["dispatch"][k]) for k in ("33", "AA", "A1", "A3", "AC")],
                         [15, 22, 1, 9, 1])
        self.assertIn({"id": 13, "name": "combination"}, report["DIY_effects"])
        self.assertIn({"id": 0x33, "name": "dynamism"}, report["music_effects"])
        with self.assertRaises(ValueError):
            inventory(image[:-1])

    def test_meteor_preset_preserves_recipe(self):
        blocks = self.captured_uploads("meteor-preset-add-20261102-decoded.json")[0]
        payload = reassemble_a3(blocks)
        decoded = decode_upload(payload)
        self.assertEqual((decoded["scene_id"], decoded["recipe_family"], decoded["recipe_length"]),
                         (0x35FE, 0x5A, 208))
        scenes = json.loads((ROOT.parent / "scenes-20261102-decoded.json").read_text())
        previous = bytes.fromhex(scenes["stages"][3]["logical_payload"])
        self.assertEqual(bytes.fromhex(decoded["recipe_hex"]), previous[1:209])
        for truncated in (payload[:8], payload[:216]):
            with self.assertRaises(ValueError):
                decode_upload(truncated)

    def test_leisure_preset_is_builtin_reference(self):
        blocks = self.captured_uploads("leisure-preset-add-20261102-decoded.json")[0]
        decoded = decode_upload(reassemble_a3(blocks))
        self.assertEqual(decoded, {"family": "scene_preset", "scene_id": 0x11,
                                  "auxiliary": 0, "recipe_family": 0xFF,
                                  "recipe_length": 0, "recipe_hex": ""})


if __name__ == "__main__":
    unittest.main()
