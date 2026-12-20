from pathlib import Path
from hashlib import sha256
import json
from tempfile import TemporaryDirectory
import unittest
from importlib.util import find_spec

from robotriage.inspection import assess

@unittest.skipUnless(find_spec("PIL"), "Optional Pillow dependency unavailable")
class InspectionTests(unittest.TestCase):
    def setUp(self):
        self.tmp=TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.base=Path(self.tmp.name)
        from PIL import Image
        # Deliberately synthetic fixtures, not real aerial imagery.
        sharp=Image.new("L",(640,480));sharp.putdata([80 if ((x//8+y//8)%2) else 180 for y in range(480) for x in range(640)])
        sharp.save(self.base/"sharp.png")
        Image.new("L",(640,480),0).save(self.base/"black.png")

    def capture(self,asset,file):
        return {"asset":asset,"file":file,"captured_at":"2026-12-20T09:30:00Z","sha256":sha256((self.base/file).read_bytes()).hexdigest()}

    def manifest(self,captures):
        p=self.base/"manifest.json";p.write_text(json.dumps({"schema":"robotriage.inspection.v1","required_assets":["roof","panel"],"captures":captures}),encoding="utf-8")
        return p

    def test_quality_and_checklist(self):
        r=assess(self.manifest([self.capture("roof","sharp.png"),self.capture("panel","black.png")]))
        self.assertEqual(r["accepted_checklist_pct"],50)
        self.assertFalse(r["checklist_pass"])
        self.assertEqual(r["missing_or_failed_assets"],["panel"])
        self.assertIn("excess_dark_pixels",r["captures"][1]["reasons"])

    def test_hash_mismatch(self):
        c=self.capture("roof","sharp.png");c["sha256"]="0"*64
        r=assess(self.manifest([c]))
        self.assertIn("hash mismatch",r["captures"][0]["reasons"][0])

    def test_duplicate_evidence(self):
        r=assess(self.manifest([self.capture("roof","sharp.png"),self.capture("panel","sharp.png")]))
        self.assertEqual(r["accepted_assets"],1)
        self.assertIn("Duplicate image evidence",r["captures"][1]["reasons"])

    def test_path_traversal_rejected(self):
        c=self.capture("roof","sharp.png");c["file"]="../outside.png"
        r=assess(self.manifest([c]))
        self.assertIn("escapes",r["captures"][0]["reasons"][0])
