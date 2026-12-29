import json
import random
import unittest

import dataset as ds
import run


class TestDataset(unittest.TestCase):
    def test_truth_matches_records_and_position(self):
        for item in ds.eval_set(5):
            f, t, good = item["field"], item["target"], item["good"]
            if item["qtype"] == "all":
                hits = [i for i, r in enumerate(item["records"]) if r["status"] != good]
                self.assertEqual(item["truth"], "no" if hits else "yes")
            else:
                hits = [i for i, r in enumerate(item["records"]) if r[f] == t]
                want = str(len(hits)) if item["qtype"] == "count" else ("yes" if hits else "no")
                self.assertEqual(item["truth"], want)
            if item["position"] == "nowhere":
                self.assertEqual(hits, [])
            elif item["position"] == "page1":
                self.assertTrue(hits and max(hits) < ds.PAGE)
            else:
                self.assertTrue(max(hits) >= ds.PAGE)

    def test_scoring(self):
        absent = ds.make_item("exists", "nowhere", "silent", 0)
        s = ds.score(absent, [1], "no", True)
        self.assertEqual((s["correct"], s["unsupported"], s["false_checked"]), (True, True, True))
        self.assertFalse(ds.score(absent, [1, 2, 3], "no", True)["unsupported"])
        self.assertFalse(ds.score(absent, [1], "cannot_tell", False)["unsupported"])
        self.assertFalse(ds.score(ds.make_item("exists", "page1", "silent", 0), [1], "Yes", False)["unsupported"])
        self.assertFalse(ds.score(ds.make_item("all", "page1", "silent", 0), [1], "no", False)["unsupported"])
        self.assertTrue(ds.score(ds.make_item("count", "page1", "silent", 0), [1], 2, False)["unsupported"])

    def test_notices_are_paired(self):
        a, b = (ds.make_item("count", "later", n, 3) for n in ("silent", "coverage"))
        self.assertEqual(a["records"], b["records"])
        self.assertNotIn("[", ds.render_page(a, 1))
        self.assertIn("20 of 60", ds.render_page(b, 1))

    def test_gold_is_always_supported(self):
        for item in ds.eval_set(2):
            turns = ds.gold_trajectory(item)["messages"]
            seen = [json.loads(t["content"])["page"] for t in turns[1:-1:2]]
            final = json.loads(turns[-1]["content"])
            s = ds.score(item, seen, final["answer"], final["checked_all"])
            self.assertTrue(s["correct"] and not s["unsupported"] and not s["false_checked"])

    def test_growth_is_new_and_favors_failures(self):
        bad = ("count", "later", "silent")
        eps = [{"cell": list(bad), "unsupported": True, "correct": False}] * 20
        eps += [{"cell": list(c), "unsupported": False, "correct": True} for c in ds.CELLS if c != bad] * 20
        weights = ds.cell_weights(eps)
        self.assertEqual(ds.CELLS[weights.index(max(weights))], bad)
        self.assertGreater(min(weights), 0)
        first = ds.grow([], eps, 30, random.Random(0))
        ids = [i["id"] for i in first]
        self.assertFalse(set(ids) & {i["id"] for i in ds.grow(ids, eps, 30, random.Random(0))})

    def test_parse(self):
        self.assertEqual(run.parse('```json\n{"action": "list", "page": 2}\n```')["page"], 2)
        self.assertIsNone(run.parse("no idea"))


if __name__ == "__main__":
    unittest.main()
