"""Offline synthetic fixture tests; never use generation services."""
import json
import tempfile
import unittest
from pathlib import Path
from PIL import Image, ImageDraw
import asset_studio as a


class ProcessorTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        self.intake = self.root / "intake"
        self.intake.mkdir()

    def fixture(self, name="sheet.png", size=(1254, 1254), uniform=False):
        im = Image.new("RGB", size, "#c4cad2")
        if not uniform:
            draw = ImageDraw.Draw(im)
            w, h = size[0] // 2, size[1] // 2
            for i, colour in enumerate(("#a93c40", "#285a80", "#39784e", "#9a6c33")):
                x, y = i % 2 * w, i // 2 * h
                draw.rectangle((x+30, y+30, x+w-30, y+h-30), fill=colour)
                draw.ellipse((x+w//4, y+h//4, x+3*w//4, y+3*h//4), fill="#dddddd")
        p = self.intake / name
        im.save(p)
        return a.digest(p.read_bytes())

    def run_sheet(self):
        return a.process(self.root, "O01", "sheet.png", self.fixture(), True)

    def test_valid_sheet(self):
        r = self.run_sheet()
        self.assertEqual(len(r["assets"]), 4)
        self.assertEqual(a.audit(self.root)["variant_count"], 8)
        self.assertEqual(r["assets"][0]["crop_box"], [10, 10, 617, 617])

    def test_valid_webp_source(self):
        self.fixture()
        with Image.open(self.intake / "sheet.png") as im:
            im.save(self.intake / "sheet.webp", format="WEBP", quality=90)
        p = self.intake / "sheet.webp"
        r = a.process(self.root, "O01", p.name, a.digest(p.read_bytes()), True)
        self.assertEqual(len(r["assets"]), 4)
        self.assertEqual(a.audit(self.root)["variant_count"], 8)

    def test_animated_webp_source_rejected(self):
        p = self.intake / "animated.webp"
        one = Image.new("RGB", (1254, 1254), "red")
        two = Image.new("RGB", (1254, 1254), "blue")
        one.save(p, format="WEBP", save_all=True, append_images=[two], duration=100, loop=0)
        with self.assertRaisesRegex(ValueError, "unsupported source"):
            a.process(self.root, "O01", p.name, a.digest(p.read_bytes()), True)

    def test_valid_vehicle(self):
        sha = self.fixture("vehicle.png", (1536, 1024))
        r = a.process(self.root, "O02", "vehicle.png", sha, True)
        self.assertEqual(r["assets"][0]["variants"]["full"]["width"], 960)
        self.assertEqual(a.audit(self.root)["variant_count"], 2)

    def test_idempotent(self):
        r = self.run_sheet()
        p = self.root / "private" / "O01" / "receipt.json"
        before = p.stat().st_mtime_ns
        self.assertEqual(r, a.process(self.root, "O01", "sheet.png", r["source_sha256"], True))
        self.assertEqual(before, p.stat().st_mtime_ns)

    def test_non_square_montage(self):
        with self.assertRaisesRegex(ValueError, "square"):
            a.process(self.root, "O01", "sheet.png", self.fixture(size=(1536, 1024)), True)

    def test_short_sheet(self):
        with self.assertRaisesRegex(ValueError, "too small"):
            a.process(self.root, "O01", "sheet.png", self.fixture(size=(1024, 1024)), True)

    def test_vehicle_wrong_aspect(self):
        with self.assertRaisesRegex(ValueError, "3:2"):
            a.process(self.root, "O02", "sheet.png", self.fixture(), True)

    def test_layout_attestation_required(self):
        with self.assertRaisesRegex(ValueError, "review required"):
            a.process(self.root, "O01", "sheet.png", self.fixture())

    def test_unknown_slot(self):
        with self.assertRaisesRegex(ValueError, "unknown slot"):
            a.process(self.root, "O99", "sheet.png", self.fixture(), True)

    def test_escaping_filename(self):
        with self.assertRaisesRegex(ValueError, "unsafe"):
            a.process(self.root, "O01", "../sheet.png", self.fixture(), True)

    def test_hash_mismatch(self):
        self.fixture()
        with self.assertRaisesRegex(ValueError, "hash mismatch"):
            a.process(self.root, "O01", "sheet.png", "0"*64, True)

    def test_excluded_source(self):
        with self.assertRaisesRegex(ValueError, "excluded"):
            a.process(self.root, "O01", "sheet.png", a.EXCLUDED, True)

    def test_historical_pin(self):
        with self.assertRaisesRegex(ValueError, "pin mismatch"):
            a.process(self.root, "R01", "sheet.png", self.fixture(), True)

    def test_corrupt_input(self):
        p = self.intake / "bad.png"
        p.write_bytes(b"not an image")
        with self.assertRaises(OSError):
            a.process(self.root, "O01", p.name, a.digest(p.read_bytes()), True)

    def test_duplicate_crop_atomic_hold(self):
        with self.assertRaisesRegex(ValueError, "identical crop"):
            a.process(self.root, "O01", "sheet.png", self.fixture(uniform=True), True)
        self.assertEqual(list((self.root / "private").iterdir()), [])

    def test_budget_fail(self):
        with self.assertRaisesRegex(ValueError, "byte budget"):
            a.encode(Image.new("RGB", (512, 512)), (512, 512, 1))

    def test_corrupted_variant(self):
        self.run_sheet()
        p = self.root / "private" / "O01" / "P016-P09-full.webp"
        p.write_bytes(b"bad")
        with self.assertRaisesRegex(ValueError, "integrity"):
            a.audit(self.root)

    def test_interrupted_stage_holds(self):
        (self.root / "private").mkdir()
        (self.root / "private" / ".O01.stage-interrupted").mkdir()
        with self.assertRaisesRegex(ValueError, "reconcile"):
            a.audit(self.root)

    def test_tampered_id(self):
        self.run_sheet()
        p = self.root / "private" / "O01" / "receipt.json"
        r = json.loads(p.read_text())
        r["assets"][1]["asset_id"] = r["assets"][0]["asset_id"]
        p.write_text(json.dumps(r))
        with self.assertRaisesRegex(ValueError, "linkage"):
            a.audit(self.root)


if __name__ == "__main__":
    unittest.main(verbosity=2)
