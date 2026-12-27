import pathlib, sys, tempfile, unittest
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))
from infinity_runtime import (awaken_representations, even_flow, Indexxer,
                              route, feed_job, apply_job, shred, run_demo)

class TestRuntime(unittest.TestCase):
    def test_awaken_exact_preserved(self):
        r = awaken_representations("Bu*t th*i*s")
        self.assertEqual(r["literal"], "Bu*t th*i*s")
        self.assertEqual(r["alpha"], "But this")
    def test_taught_exact_key_only(self):
        self.assertEqual(even_flow("43")["taught"], "fights meth")
        self.assertEqual(even_flow("043")["taught"], "UNASSIGNED")
        self.assertEqual(even_flow("4.3e1")["taught"], "UNASSIGNED")
    def test_even_flow_separate(self):
        self.assertEqual((even_flow("343")["sum"], even_flow("343")["symmetric"],
                          even_flow("343")["parity"]), (10, True, "OEO"))
        self.assertFalse(even_flow("153")["symmetric"])
    def test_indexxer_dedupe_and_case(self):
        with tempfile.TemporaryDirectory() as d:
            idx = Indexxer(pathlib.Path(d) / "i.db")
            self.assertGreater(idx.ingest("a.md", "Bubbles bubbles"), 0)
            self.assertEqual(idx.ingest("a.md", "Bubbles bubbles"), 0)
            words = {r[0] for r in idx.db.execute("SELECT word FROM words")}
            self.assertIn("Bubbles", words); self.assertIn("bubbles", words)
    def test_bubbles_ask_candidate_labeled(self):
        with tempfile.TemporaryDirectory() as d:
            idx = Indexxer(pathlib.Path(d) / "i.db")
            idx.ingest("b.md", "Green directs blue\nOther line")
            hits = idx.ask("green directs")
            self.assertEqual(len(hits), 1)
            self.assertIn("not-verified", hits[0]["status"])
    def test_color_route_always_review_seal(self):
        colors = [r["color"] for r in route("build fix from source evidence")]
        self.assertEqual(colors[0], "red")
        self.assertEqual(colors[-3:], ["pink", "white", "black"])
        self.assertIn("green", colors)
    def test_feeder_only_exact_fault(self):
        with tempfile.TemporaryDirectory() as d:
            p = pathlib.Path(d) / "x.py"; p.write_text("A=1\nA=1\n")
            job, why = feed_job(d, "x.py", "A=1", "A=2", ["true"])
            self.assertIsNone(job); self.assertIn("count=2", why)
    def test_builder_apply_and_rollback(self):
        with tempfile.TemporaryDirectory() as d:
            p = pathlib.Path(d) / "x.py"; p.write_text("V='broken'\n")
            job, _ = feed_job(d, "x.py", "V='broken'", "V='fixed'",
                              [sys.executable, "-c", "import x; assert x.V=='fixed'"])
            self.assertEqual(apply_job(d, job), "applied")
            job2 = {"edit": {"path": "x.py", "find": "V='fixed'", "replace": "V='bad'"},
                    "test": [sys.executable, "-c", "raise SystemExit(1)"]}
            self.assertEqual(apply_job(d, job2), "rolled-back-test-failed")
            self.assertIn("fixed", p.read_text())
    def test_builder_blocks(self):
        with tempfile.TemporaryDirectory() as d:
            self.assertEqual(apply_job(d, {}), "blocked-no-edit-spec")
            job = {"edit": {"path": "../escape.py", "find": "a", "replace": "b"},
                   "test": ["true"]}
            self.assertEqual(apply_job(d, job), "blocked-escape")
            job = {"edit": {"path": "my_token.py", "find": "a", "replace": "b"},
                   "test": ["true"]}
            self.assertEqual(apply_job(d, job), "blocked-secret-named")
    def test_shredder_own_only(self):
        with tempfile.TemporaryDirectory() as d:
            base = pathlib.Path(d) / "shred"; base.mkdir()
            (base / "junk.txt").write_text("junk")
            self.assertEqual(shred(base, "junk.txt", "no"), "blocked-no-confirm")
            self.assertTrue((base / "junk.txt").exists())
            self.assertEqual(shred(base, "../outside.txt", "SHRED-OWN-FILE"),
                             "blocked-outside-shred-dir")
            self.assertTrue(shred(base, "junk.txt", "SHRED-OWN-FILE").startswith("shredded"))
            self.assertFalse((base / "junk.txt").exists())
    def test_demo_end_to_end(self):
        with tempfile.TemporaryDirectory() as d:
            r = run_demo(pathlib.Path(d) / "rt")
            self.assertEqual(r["builder"], "applied")
            self.assertTrue(r["shredder"].startswith("shredded"))
            self.assertGreater(r["indexxer_counts"]["documents"], 0)
            self.assertTrue((pathlib.Path(d) / "rt" / "receipt.json").exists())

if __name__ == "__main__":
    unittest.main()
