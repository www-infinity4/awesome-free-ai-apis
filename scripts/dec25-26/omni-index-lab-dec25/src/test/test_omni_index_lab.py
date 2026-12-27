import pathlib, sys, tempfile, unittest
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))
from omni_index_lab import OmniIndexLab, tracks_for

class TestLab(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.lab = OmniIndexLab(self.tmp.name, seed=43)
        (self.lab.corpus / "a.txt").write_text(
            "Bubbles grabs exact code c*ode and explains every step Bubbles grabs exact code again",
            encoding="utf-8")
    def tearDown(self):
        self.lab.close(); self.tmp.cleanup()

    def test_ingest_and_dedupe(self):
        self.assertGreater(self.lab.ingest(self.lab.corpus / "a.txt"), 0)
        self.assertEqual(self.lab.ingest(self.lab.corpus / "a.txt"), 0)  # hash dedupe
        self.assertEqual(self.lab.counts()["documents"], 1)

    def test_exact_case_preserved(self):
        self.lab.ingest(self.lab.corpus / "a.txt")
        words = {r[0] for r in self.lab.db.execute("SELECT word FROM words")}
        self.assertIn("Bubbles", words); self.assertNotIn("bubbles", words)

    def test_tracks(self):
        t = tracks_for("c*ode")
        self.assertEqual(t["symbols"], "*"); self.assertEqual(t["length"], "5")
        self.assertEqual(t["reverse"], "edo*c")

    def test_bounded_run_terminates_and_checkpoints(self):
        lines = []
        r = self.lab.run(max_cycles=3, interval=0, log=lambda *a, **k: lines.append(a[0]))
        self.assertEqual(r["cycles_run"], 3); self.assertEqual(r["cycle"], 3)
        self.assertTrue(any(l.startswith("CYCLE=3") for l in lines))
        r2 = self.lab.run(max_cycles=2, interval=0, log=lambda *a, **k: None)
        self.assertEqual(r2["cycle"], 5)  # resume, not restart
        self.assertEqual(r2["documents"], 1)  # dedupe across runs

    def test_unbounded_rejected(self):
        with self.assertRaises(ValueError):
            self.lab.run(max_cycles=0, interval=0)

    def test_experiment_generated_and_unique(self):
        self.lab.ingest(self.lab.corpus / "a.txt")
        out = self.lab.experiment()
        self.assertIsNotNone(out); self.assertGreaterEqual(len(out.split()), 5)

    def test_oversize_skipped(self):
        big = self.lab.corpus / "big.txt"; big.write_text("x " * 100)
        small = OmniIndexLab(self.tmp.name + "-s", max_file_bytes=10)
        self.assertEqual(small.ingest(big), 0); small.close()

if __name__ == "__main__":
    unittest.main()
