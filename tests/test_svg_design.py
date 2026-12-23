"""Visual contracts from the five SVG templates, independent of any browser."""
import json
from pathlib import Path
import unittest
from xml.etree import ElementTree as ET

from scripts import render


EXAMPLES = Path(__file__).resolve().parents[1] / "references/examples"


def plan(name):
    return json.loads((EXAMPLES / (name + ".json")).read_bytes())


def draw(p):
    return ET.fromstring(render.render(p))


def boxes(root):
    return root.findall(".//{*}rect[@rx='8']")


def paths(root, weight="1.5"):
    return root.findall(f".//{{*}}path[@stroke-width='{weight}']")


class TemplateTests(unittest.TestCase):
    def test_four_steps_and_legend(self):
        svg = draw(plan("flow/diagram_design_steps"))
        self.assertEqual(render.canvas_size(svg), (680, 178))
        self.assertEqual([float(r.get("x")) for r in boxes(svg)], [40, 200, 360, 520])
        self.assertEqual({r.get("width") for r in boxes(svg)}, {"120"})
        self.assertEqual(paths(svg)[0].get("d"), "M164 68 L196 68")
        self.assertEqual(len(svg.findall(".//{*}rect[@rx='2']")), 2)

    def test_measured_layouts(self):
        for count, rows in [(2,1),(3,1),(4,1),(5,2),(6,2)]:
            p = dict(type="flow", title="Order", steps=[dict(title=str(i)) for i in range(count)])
            self.assertEqual(len({r.get("y") for r in boxes(draw(p))}), rows)
            self.assertEqual(render.render(p), render.render(p))
            if count <= 4:
                p["steps"][0]["title"] = "Long label that needs the full column"
                self.assertEqual(len({r.get("x") for r in boxes(draw(p))}), 1)

    def test_decision_and_loop(self):
        svg = draw(plan("flow/data_quality_check"))
        self.assertEqual(render.canvas_size(svg), (680, 340))
        self.assertIn("↻", "".join(svg.itertext()))
        self.assertEqual(len(paths(svg)), 6)  # three lines and their heads
        loop = draw(plan("flow/kmeans"))
        self.assertTrue(any(p.get("d").count("L") == 3 for p in paths(loop)))

    def test_container_boundary_and_nesting(self):
        p = plan("structure/server_login_structure")
        svg = draw(p)
        self.assertEqual(render.canvas_size(svg), (680, 212))
        self.assertEqual(paths(svg)[0].get("d"), "M124 124 L176 124")
        self.assertEqual(float(svg.find(".//{*}rect[@rx='20']").get("x")), 180)
        p["parts"] = [dict(title="Platform", axis="column", parts=p["parts"])]
        self.assertEqual(len(paths(draw(p))), 2)  # only the inner connection
        for _ in range(2):
            p["parts"] = [dict(title="Parent", parts=p["parts"])]
        with self.assertRaises(ValueError):
            draw(p)

    def test_section_and_callouts(self):
        p = plan("schematic/water_heater_section")
        root = draw(p)
        self.assertEqual(render.canvas_size(root), (680,394))
        self.assertEqual(len(root.findall(".//{*}circle")), 5)
        self.assertEqual(len(paths(root,"0.5")), 5)
        self.assertEqual({t.get("x") for t in root.findall(".//{*}text")}, {"410"})
        def fills(svg):
            return [r.get("fill") for r in svg.findall(".//{*}rect[@data-fixed]")]
        self.assertEqual(fills(root), ["#f5c4b3","#b5d4f4"])
        self.assertEqual(fills(root), fills(draw(dict(p, theme="dark"))))
        p["ports"][0]["layer"] = 0
        with self.assertRaises(ValueError):
            draw(p)

    def test_four_messages(self):
        svg = draw(plan("sequence/user_login_sequence"))
        self.assertEqual(render.canvas_size(svg), (680,344))
        self.assertEqual([float(b.get("x"))+60 for b in boxes(svg)], [120,340,560])
        rails = paths(svg,"0.5")
        self.assertEqual([l.get("d") for l in rails], [f"M{x} 84 L{x} 304" for x in (120,340,560)])
        self.assertEqual({l.get("stroke-dasharray") for l in rails}, {"4 3"})
        arrows = paths(svg)[::2]
        self.assertEqual([a.get("stroke-dasharray") for a in arrows], [None,None,"5 4","5 4"])
        labels = svg.findall(".//{*}text[@font-size='12']")
        self.assertEqual(len(labels), 4)
        for i, (line, text) in enumerate(zip(arrows,labels)):
            x,y,u,v = map(float,line.get("d")[1:].replace("L","").split())
            self.assertEqual(y, 132+i*48)
            self.assertEqual(y,v)
            self.assertEqual(float(text.get("x")), (x+u)/2)
            self.assertAlmostEqual(float(text.get("y"))-12*.34, y-14)

    def test_four_actors_and_crossing_label(self):
        p = plan("sequence/user_login_sequence")
        p["events"] = [dict(p["events"][0],to="db")]
        svg = draw(p)
        self.assertEqual(len(paths(svg,"0.5")), 4)  # middle lifeline interrupted behind text
        p["actors"].append(dict(id="audit",title="Audit"))
        self.assertEqual([float(b.get("x"))+60 for b in boxes(draw(p))], [100,260,420,580])
        for changes in (dict(text=" "),dict(line={"arrow":False})):
            with self.assertRaises(ValueError):
                draw(dict(p,events=[dict(p["events"][0],**changes)]))

    def test_group_modes_preserve_messages(self):
        p = plan("sequence/user_login_sequence")
        p["events"] = [{"group":"Login","events":p["events"]}]
        for style, frames in (("none",0),("gray",1),("dashed",1)):
            root = draw(dict(p,group_style=style))
            self.assertEqual(len(root.findall(".//{*}rect")),3+frames)
            self.assertEqual(len(paths(root)),8)

    def test_palette_and_theme_resolution(self):
        self.assertEqual(set(render.COLORS), set("white gray purple teal coral pink blue green amber red".split()))
        for key, colors in render.COLORS.items():
            p = dict(type="flow",title="Test", steps=[dict(title="Check",color=key)])
            auto = draw(p)
            self.assertEqual(len(auto.findall(".//{*}rect")), 1)
            self.assertIn("prefers-color-scheme", auto.find("{*}style").text)
            self.assertEqual(boxes(auto)[0].get("fill"),colors[0])
            dark = draw(dict(p,background="dark"))
            self.assertEqual(boxes(dark)[0].get("fill"),render.DARK[colors[0]])
            self.assertEqual(dark.find("{*}rect").get("fill"),render.PAPER["dark"])
            self.assertIsNone(dark.find("{*}style"))
        with self.assertRaises(ValueError):
            draw(dict(p,theme="light",background="dark"))
