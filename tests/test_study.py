"""Run against the pinned wheel, with no Fieldbook source checkout on sys.path."""
import copy
import json
import os
from pathlib import Path
import subprocess
import sys
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
import study

WORK = Path(os.environ["STUDY_TEST_DIR"]).resolve()
WORK.mkdir(parents=True, exist_ok=False)
HARBOR = ROOT / "studies/harbor.json"
REVEAL = ROOT / "examples/harbor-readings.csv"


class Exercise(unittest.TestCase):
    def setUp(self):
        self.base = study.read_base(HARBOR)
        self.ed = self.base["editions"][-1]
        self.student = study.make_entry(self.base, self.ed["a"], "Steady slope.")
        self.observed = study.answers(self.base, REVEAL)

    def test_separation(self):
        dest = WORK / "separate"
        study.build(self.base, dest)
        self.assertEqual([f.name for f in dest.iterdir()], ["index.html"])
        page = (dest / "index.html").read_text(encoding="utf8")
        self.assertNotIn("14,1340", page)
        self.assertNotIn("15,1376", page)
        seed = page.split('<script id="activity" type="application/json">', 1)[1].split("</script>", 1)[0]
        self.assertEqual(json.loads(seed), {"base": self.base, "published": False})
        with self.assertRaises(FileExistsError):
            study.build(self.base, dest, REVEAL)

    def test_match_rules(self):
        study.validate_entry(self.base, self.student)
        self.assertEqual(len(self.base["editions"]), 1)
        changes = [
            lambda s: s["rows"][0].__setitem__(1, 799.1),
            lambda s: s["rows"].append([14, 1340]),
            lambda s: s.update(y_unit="cm"),
            lambda s: s["editions"][0].update(reason="new baseline"),
            lambda s: s["editions"][1].update(start=0),
            lambda s: s["editions"][1].update(a="(* 3 x)"),
            lambda s: s["editions"][1].update(limit=100),
            lambda s: s["editions"][1].update(offers=[[14,2],[15,1]]),
            lambda s: s["editions"][1].update(b="(display 3)"),
        ]
        for change in changes:
            altered = copy.deepcopy(self.student)
            change(altered)
            with self.assertRaises(ValueError):
                study.validate_entry(self.base, altered)

    def test_answers(self):
        for i, raw in enumerate(("x,y\n15,1\n14,2", "x,y\n14,1", "x,y\n14,1\n14,2",
                                 "x,y\n14,1\n15,NaN", "time_s,position_m\n14,1\n15,2")):
            path = WORK / f"invalid-{i}.csv"
            path.write_text(raw, encoding="utf8")
            with self.assertRaises(ValueError):
                study.answers(self.base, path)

    def test_refuse_changed_grid_cli(self):
        entry = WORK / "bad.json"
        self.student["editions"][-1]["offers"] = [[13,1]]
        study.write(entry, self.student)
        check = subprocess.run([sys.executable, "-B", str(ROOT / "study.py"), "check", str(entry)],
                               capture_output=True, timeout=30)
        self.assertEqual(check.returncode, 2)
        self.assertEqual(json.loads(check.stderr)["status"], "invalid")

    def test_native(self):
        if os.environ.get("STUDY_BROWSER_ONLY") == "1":
            self.skipTest("native replay runs in the native matrix")
        result, final = study.score(self.base, self.student, self.observed, WORK / "evidence")
        self.assertEqual(result["count"], 2)
        self.assertEqual(result["misses"], {"a": 0, "b": 0, "submitted": 0})
        self.assertAlmostEqual(result["mae"]["a"], 6.202214452214361, places=8)
        self.assertAlmostEqual(result["mae"]["b"], 8.609140859140774, places=8)
        self.assertEqual(len(final["rows"]), 14)
        self.assertEqual(len(self.student["rows"]), 12)
        custom = study.make_entry(self.base, "(+ 800 (* 30 x))", "Try a smaller slope.")
        poorer, _ = study.score(self.base, custom, self.observed, WORK / "evidence")
        self.assertEqual(poorer["misses"]["submitted"], 2)
        self.assertEqual(poorer["mae"]["submitted"], 123)
        self.assertEqual(result["rows"][0][:4], poorer["rows"][0][:4])


if __name__ == "__main__":
    unittest.main(verbosity=2)
