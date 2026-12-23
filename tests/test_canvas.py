"""Viewport and raster geometry for all diagram families."""
import json
from pathlib import Path
import struct
import unittest
from unittest.mock import patch
from xml.etree import ElementTree as ET

from scripts import render

ROOT = Path(__file__).resolve().parents[1]
EXAMPLES = ROOT / "references/examples"
IMAGES = ROOT / "docs/images"


def drawing(filename):
    return render.render(json.loads((EXAMPLES / filename).read_text()))


class CanvasTest(unittest.TestCase):
    def test_responsive_viewport(self):
        plans = sorted(EXAMPLES.rglob("*.json"))
        self.assertEqual({p.parent.name for p in plans}, {"flow", "grid", "sequence", "structure", "schematic"})
        previews = {p.name for p in IMAGES.glob("*.svg")}
        self.assertTrue(previews)
        for path in plans:
            with self.subTest(plan=path.name):
                plan = json.loads(path.read_text())
                kind = "grid" if "rows" in plan else plan["type"]
                self.assertEqual(path.parent.name, kind)
                svg = render.render(plan)
                root = ET.fromstring(svg)
                self.assertEqual(root.get("width"), "100%")
                self.assertIsNone(root.get("height"))
                self.assertEqual(root.get("preserveAspectRatio"), "xMidYMid meet")
                x, y, w, h = map(int, root.get("viewBox").split())
                self.assertEqual((x, y), (0, 0))
                self.assertTrue(w > 0 and h > 0)
                if plan["filename"] in previews:
                    self.assertEqual((IMAGES / plan["filename"]).read_bytes(), svg)
                    previews.remove(plan["filename"])
        self.assertFalse(previews, f"Missing source plans for {previews}")

    def test_centered_layout(self):
        for name in ("flow/report_export_workflow.json", "sequence/report_export_polling_sequence.json"):
            root = ET.fromstring(drawing(name))
            boxes = root.findall(".//{*}rect[@rx]")
            left = min(float(b.get("x")) for b in boxes)
            right = max(float(b.get("x")) + float(b.get("width")) for b in boxes)
            self.assertAlmostEqual(left + right, render.canvas_size(root)[0])

    def test_fixed_raster_copy(self):
        svg = drawing("sequence/report_export_polling_sequence.json")
        w, h = render.canvas_size(ET.fromstring(svg))
        for scale in (1, 2, 3):
            # Capture the converter input without depending on an installed PNG backend.
            header = b"\x89PNG\r\n\x1a\n" + bytes(8) + struct.pack(">II", w*scale, h*scale) + bytes(9)
            with patch("shutil.which", return_value="/mock"), patch("subprocess.run") as run:
                run.return_value.returncode = 0
                run.return_value.stdout = header
                self.assertEqual(render.png_bytes(svg, scale), header)
                raster = ET.fromstring(run.call_args.kwargs["input"])
                self.assertEqual((raster.get("width"), raster.get("height")), (str(w), str(h)))
                self.assertEqual(raster.get("viewBox"), ET.fromstring(svg).get("viewBox"))
                self.assertEqual(ET.fromstring(svg).get("width"), "100%")


if __name__ == "__main__":
    unittest.main()
