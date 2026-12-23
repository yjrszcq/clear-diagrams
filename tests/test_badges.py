"""Cross-reference geometry, routing and validation."""
import copy
import unittest
from xml.etree import ElementTree as ET

from scripts import render


def draw(plan):
    return ET.fromstring(render.render(plan))


def badges(root):
    return [e for e in root.iter() if
            (e.tag.endswith("}circle") and e.get("r")=="10") or
            (e.tag.endswith("}rect") and e.get("rx")=="10" and e.get("height")=="20")]


class BadgeTest(unittest.TestCase):
    def test_reference_style_and_order(self):
        plan = {"type":"flow", "title":"Checks",
                "steps":[{"title":"Review", "detail":"Verify sources", "badges":[1, 4]},
                         {"title":"Publish", "badges":[1]}],
                "legend":[{"color":"purple", "label":"Checks", "badge":True}]}
        root = draw(plan)
        first = root.find(".//{*}rect[@rx]")
        right = float(first.get("x")) + float(first.get("width"))
        a, b, repeated = badges(root)
        self.assertEqual([right-float(c.get("cx")) for c in (a,b)], [42,18])
        self.assertTrue(all(c.get("cy")==first.get("y") for c in (a,b)))
        self.assertEqual(repeated.get("cy"), b.get("cy"))
        self.assertGreater(float(repeated.get("cx")), float(b.get("cx")))
        vertical = badges(draw(dict(plan, layout="vertical")))
        self.assertGreater(float(vertical[-1].get("cy")), float(vertical[1].get("cy")))
        legend = root.find(".//{*}circle[@r='7']")
        self.assertEqual((a.get("fill"), a.get("stroke")), ("#eeedfe", "#534ab7"))
        self.assertEqual(a.get("fill"), legend.get("fill"))
        labels = [e.text for e in root.findall(".//{*}text") if e.text.isdigit()]
        self.assertEqual(labels, ["1", "4", "1"])

    def test_diagonal_input_reserves_space(self):
        plan = {"type":"flow", "title":"Inputs",
                "rows":[[{"id":k, "title":k} for k in "abc"],
                        [None, {"id":"d","title":"Join","badges":[1,2]}]],
                "links":[{"from":["a","b","c"],"to":"d","relation":"inputs"}]}
        original = copy.deepcopy(plan)
        result = render.render(plan)
        self.assertEqual(plan, original)
        self.assertEqual(result, render.render(plan))
        root = ET.fromstring(result)
        box = root.findall(".//{*}rect[@rx]")[-1]
        y = float(badges(root)[0].get("cy"))
        self.assertGreater(y-10, float(box.get("y")))
        title = next(e for e in root.findall(".//{*}text") if e.text=="Join")
        self.assertGreater(float(title.get("y")) - 12, y+10)

    def test_sequence_numbering_independent(self):
        plan = {"type":"sequence","title":"Review",
                "actors":[{"id":"a","title":"Editor","badges":[4]},
                          {"id":"b","title":"Reviewer"}],
                "events":[{"from":"a","to":"b","text":"Submit"},
                          {"at":"b","title":"Check","badge_color":"teal","badges":["02","A"]},
                          {"from":"b","to":"a","text":"Done","reply":True}]}
        root = draw(plan)
        self.assertEqual([e.get("fill") for e in badges(root)], ["#eeedfe","#e1f5ee","#e1f5ee"])
        labels = [e.text for e in root.findall(".//{*}text")]
        self.assertTrue({"① Submit","② Done","4","02","A"}.issubset(labels))

    def test_narrow_columns_and_repeated_steps(self):
        plan = {"type":"flow", "title":"Checks", "layout":"wrap",
                "steps":[{"title":str(i), "badges":[1,2,3,4,5,6,7]} for i in range(9)]}
        self.assertEqual(len(badges(draw(plan))), 63)

    def test_invalid_badges(self):
        for value in [[], False, 1, [True], [1,"1"], ["abc"], [" "], [0.5], [None]]:
            with self.subTest(value=value), self.assertRaises(ValueError):
                draw({"type":"flow","title":"Test","steps":[{"title":"Step","badges":value}]})
        with self.assertRaises(ValueError):
            draw({"type":"flow","title":"Test","steps":[
                {"title":"Go?", "decision":True, "badges":[1], "next":"Yes",
                 "right":{"when":"No","title":"Stop"}}, {"title":"Start"}]})


if __name__ == "__main__":
    unittest.main()
