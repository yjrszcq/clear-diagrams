"""Regression checks for planning examples, layout and publication proofs."""
import copy
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from xml.etree import ElementTree as ET

from scripts import render

ROOT = Path(__file__).resolve().parents[1]
EXAMPLES = ROOT / "references/examples"


def example(name):
    return json.loads((EXAMPLES / name).read_bytes())


class LayoutTests(unittest.TestCase):
    def test_reading_order(self):
        steps = [dict(title=str(i), color="gray" if i < 3 else "teal") for i in range(6)]
        plan = dict(type="flow", title="Two stages", steps=steps)
        original = copy.deepcopy(plan)
        svg = render.render(plan)
        self.assertEqual(original, plan)
        self.assertEqual(svg, render.render(plan))
        self.assertEqual(svg, render.render(dict(plan, layout="row-major")))
        root = ET.fromstring(svg)
        xs = {t.text: float(t.get("x")) for t in root.findall(".//{*}text")}
        self.assertEqual([xs[str(i)] for i in range(6)], [120, 340, 560] * 2)
        for step in steps:
            step.pop("color")
        self.assertEqual(render.render(plan), render.render(dict(plan, layout="snake")))
        self.assertNotEqual(render.render(plan), render.render(dict(plan, layout="row-major")))
        with self.assertRaises(ValueError):
            render.render(dict(example("flow/kmeans.json"), layout="row-major"))

    def test_clearance(self):
        rect = (10, 10, 30, 30)
        self.assertFalse(render.crosses(((0, 10), (40, 10)), rect))
        self.assertFalse(render.crosses(((0, 0), (10, 10)), rect))
        self.assertTrue(render.crosses(((40, 40), (0, 0)), rect))
        for obstacle in ("node", "label"):
            plan = dict(title="Obstacle")
            canvas = render.Canvas(plan, 680)
            if obstacle == "node":
                render.Box(dict(title="Card"), 120).draw(canvas, 340, 80)
            else:
                canvas.text(340, 80, "Label")
            canvas.line([(100, 80), (580, 80)])
            with self.assertRaisesRegex(ValueError, "穿过"):
                canvas.finish(160, plan)

    def test_group_styles_keep_content(self):
        grid = example("grid/document_review_parallel_checks.json")
        seq = example("sequence/sequence.json")
        parts = example("structure/server_login_structure.json")
        for plan, target, key, title in [
            (grid, grid["groups"][0], "style", "检查格式"),
            (seq, seq, "group_style", "填写修改意见"),
            (parts, parts["parts"][1], "style", "登录检查"),
        ]:
            results = {}
            for style in ("dashed", "solid", "shaded", "none", "gray"):
                target[key] = style
                results[style] = render.render(plan)
                self.assertIn(title.encode(), results[style])
            self.assertEqual(results["gray"], results["shaded"])
            self.assertEqual(len(set(results.values())), 4)

    def test_line_key_extends_module_legend(self):
        plan = dict(type="flow", title="Test", steps=[dict(module="a", title="Check")],
                    modules={"a": dict(color="purple", label="Review")},
                    line_legend=[dict(label="Related", dashed=True, arrow=False, color="gray")])
        root = ET.fromstring(render.render(plan))
        self.assertEqual([e.text for e in root.findall(".//{*}text")], ["Check", "Review", "Related"])
        paths = root.findall(".//{*}path")
        self.assertEqual(len(paths), 1)
        self.assertTrue(paths[0].get("stroke-dasharray"))

    def test_wide_badges(self):
        plan = dict(type="flow", title="IDs", steps=[dict(title="Check", badges=[1, 12, "WW"])])
        root = ET.fromstring(render.render(plan))
        capsules = root.findall(".//{*}rect[@height='20']")
        self.assertEqual(len(capsules), 2)
        a, b = capsules
        self.assertLess(float(a.get("x")) + float(a.get("width")), float(b.get("x")))
        self.assertGreater(float(b.get("width")), float(a.get("width")))
        self.assertEqual([t.get("font-size") for t in root.findall(".//{*}text")][1:], ["12"] * 3)


class ReviewTests(unittest.TestCase):
    def test_shipped_plans(self):
        for path in EXAMPLES.rglob("*.json"):
            with self.subTest(plan=path.name):
                plan = json.loads(path.read_bytes())
                report = render.review(plan)
                self.assertTrue(report["ok"], report)
                self.assertFalse(report["warnings"])
                proof = dict(plan, theme="grayscale", background="white")
                self.assertTrue(render.review(proof)["ok"])
                for e in ET.fromstring(render.render(proof)).iter():
                    for attr in ("fill", "stroke"):
                        c = e.get(attr, "")
                        if c.startswith("#"):
                            self.assertEqual(c[1:3], c[3:5])
                            self.assertEqual(c[1:3], c[5:7])

    def test_palette_and_description_warning(self):
        steps = [dict(title=k, color=k, detail="Details") for k in render.COLORS]
        report = render.review(dict(type="flow", title="Palette", steps=steps))
        self.assertTrue(report["ok"])
        self.assertTrue(report["warnings"])
        self.assertEqual(set(report["contrast"]), {"light", "dark"})
        self.assertGreaterEqual(min(report["contrast"].values()), 4.5)

    def test_read_only_cli(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "sample.json"
            path.write_bytes((EXAMPLES / "flow/kmeans.json").read_bytes())

            def check(*args):
                run = subprocess.run([sys.executable, "-B", str(ROOT / "scripts/render.py"),
                                      str(path), "--check", *args], cwd=tmp, capture_output=True)
                result = json.loads(run.stdout)
                self.assertEqual(run.returncode == 0, result["ok"])
                self.assertEqual(list(Path(tmp).iterdir()), [path])
                return result

            small = check("--width-mm", "85", "--min-pt", "8")
            self.assertEqual(small["min_font_pt"], 4.25)
            self.assertFalse(small["ok"])
            self.assertTrue(check("--width-mm", "170", "--min-pt", "8")["ok"])
            self.assertFalse(check("--min-pt", "8")["ok"])
            path.write_text("{")
            self.assertFalse(check()["ok"])
