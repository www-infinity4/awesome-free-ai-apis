import tempfile
import unittest
from pathlib import Path
import grow

class TestGrow(unittest.TestCase):
    def test_weight_and_type(self):
        models=[dict(type=t,name=n,id=n,provider="a") for t,n in
                [("image","coder"),("chat","normal"),("chat","coder")]]
        ranks=grow.rank("repair",models,{"a":{"tier":"renewable"}})
        self.assertEqual([r["model"] for r in ranks],["coder","normal"])
        self.assertEqual(ranks[0]["score"],85)
        self.assertEqual(grow.rank("video",models,{"a":{}}),[])
    def test_rebuild(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/"index.json"
            p.write_text("broken")
            self.assertTrue(grow.publish({"test":1},p))
            self.assertFalse(grow.publish({"test":1},p))
    def test_missing_entry(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)
            (p/"wrangler.toml").write_text('name="bubbles-tools"\nmain="worker.mjs"\ncompatibility_date="2026-01-01"')
            with self.assertRaises(ValueError):
                grow.worker_check(p)
            (p/"worker.mjs").touch()
            self.assertEqual(grow.worker_check(p)["entry"],"worker.mjs")
if __name__=="__main__":
    unittest.main()
