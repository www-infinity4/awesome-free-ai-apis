import pathlib, sys, tempfile, unittest
from unittest import mock
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))
import omni_index_lab
from omni_index_lab import OmniIndexLab, tracks_for

CORPUS = ("Bubbles grabs exact code and explains every step "
          "Bubbles grabs exact code again and explains more steps "
          "exact code explains Bubbles every single time again")

def fresh(root, seed=43):
    lab = OmniIndexLab(root, seed=seed)
    (lab.corpus / "a.txt").write_text(CORPUS, encoding="utf-8")
    return lab

def generated(lines):
    return [l for l in lines if l.startswith("GENERATED")]

def snapshot(lab):
    return {
        "exp_outputs": [r[0] for r in lab.db.execute(
            "SELECT output FROM experiments ORDER BY id")],
        "indexed": lab.db.execute(
            "SELECT COALESCE(SUM(tokens),0) FROM documents").fetchone()[0],
        **lab.counts(),
    }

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

class TestRestartEquivalence(unittest.TestCase):
    """Dec 26 regressions: restart/interrupt must equal uninterrupted."""
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        ref = fresh(self.tmp.name + "/ref")
        self.ref_lines = []
        ref.run(max_cycles=4, interval=0,
                log=lambda *a, **k: self.ref_lines.append(a[0]))
        self.ref = snapshot(ref); ref.close()
        self.assertEqual(len(self.ref["exp_outputs"]), 4)
    def tearDown(self):
        self.tmp.cleanup()

    def assert_matches_ref(self, lab, lines):
        snap = snapshot(lab)
        self.assertEqual(snap["exp_outputs"], self.ref["exp_outputs"])
        self.assertEqual(generated(lines), generated(self.ref_lines))
        self.assertEqual(snap["total_tokens"], snap["indexed"])
        self.assertEqual(snap["total_tokens"], self.ref["total_tokens"])
        self.assertEqual(snap["documents"], self.ref["documents"])

    def test_restart_2_plus_2_equals_4(self):
        # Was: 2 experiments (RNG replay swallowed by UNIQUE dedupe).
        lines = []
        log = lambda *a, **k: lines.append(a[0])
        lab = fresh(self.tmp.name + "/split")
        lab.run(max_cycles=2, interval=0, log=log); lab.close()
        lab = OmniIndexLab(self.tmp.name + "/split", seed=43)
        lab.run(max_cycles=2, interval=0, log=log)
        self.assert_matches_ref(lab, lines); lab.close()

    def test_interrupt_mid_cycle_keeps_token_total_then_resume(self):
        # Was: tokens indexed but total_tokens recorded 0.
        lines = []
        log = lambda *a, **k: lines.append(a[0])
        lab = fresh(self.tmp.name + "/int")
        lab.experiment = lambda *a, **k: (_ for _ in ()).throw(KeyboardInterrupt)
        r = lab.run(max_cycles=4, interval=0, log=log)
        self.assertEqual(r["cycles_run"], 0); self.assertEqual(r["cycle"], 0)
        snap = snapshot(lab)
        self.assertGreater(snap["indexed"], 0)
        self.assertEqual(snap["total_tokens"], snap["indexed"])
        lab.close()
        lab = OmniIndexLab(self.tmp.name + "/int", seed=43)
        lab.run(max_cycles=4, interval=0, log=log)
        self.assert_matches_ref(lab, lines); lab.close()

    def test_interrupt_after_experiment_before_checkpoint(self):
        # Experiment + RNG state committed, cycle checkpoint rolled back:
        # retrying the cycle must return the same output, not add one.
        lines = []
        log = lambda *a, **k: lines.append(a[0])
        lab = fresh(self.tmp.name + "/ckpt")
        real_set = lab._meta_set
        def boom(key, value):
            if key == "cycle":
                raise KeyboardInterrupt
            return real_set(key, value)
        lab._meta_set = boom
        lab.run(max_cycles=4, interval=0, log=log)
        self.assertEqual(snapshot(lab)["experiments"], 1)
        lab.close()
        lab = OmniIndexLab(self.tmp.name + "/ckpt", seed=43)
        lab.run(max_cycles=4, interval=0, log=log)
        self.assert_matches_ref(lab, lines); lab.close()

    def test_interrupt_during_generation_rewinds_rng(self):
        # Interrupt inside generation (same object reused for resume):
        # in-memory RNG advanced, nothing committed -> must rewind.
        lines = []
        log = lambda *a, **k: lines.append(a[0])
        lab = fresh(self.tmp.name + "/gen")
        real_generate = lab._generate
        calls = {"n": 0}
        def flaky():
            calls["n"] += 1
            out = real_generate()
            if calls["n"] == 1:
                raise KeyboardInterrupt
            return out
        lab._generate = flaky
        lab.run(max_cycles=4, interval=0, log=log)
        lab._generate = real_generate
        lab.run(max_cycles=4, interval=0, log=log)
        self.assert_matches_ref(lab, lines); lab.close()

    def test_interrupt_during_sleep_then_resume(self):
        lines = []
        log = lambda *a, **k: lines.append(a[0])
        lab = fresh(self.tmp.name + "/sleep")
        with mock.patch.object(omni_index_lab.time, "sleep",
                               side_effect=KeyboardInterrupt):
            r = lab.run(max_cycles=4, interval=0.01, log=log)
        self.assertEqual(r["cycles_run"], 1); self.assertEqual(r["cycle"], 1)
        lab.close()
        lab = OmniIndexLab(self.tmp.name + "/sleep", seed=43)
        lab.run(max_cycles=3, interval=0, log=log)
        self.assert_matches_ref(lab, lines); lab.close()

    def test_interrupt_between_files_then_resume(self):
        lines = []
        log = lambda *a, **k: lines.append(a[0])
        lab = fresh(self.tmp.name + "/files")
        (lab.corpus / "b.txt").write_text(
            "more exact steps Bubbles explains again and again", encoding="utf-8")
        real_ingest = lab.ingest
        calls = {"n": 0}
        def flaky(path):
            calls["n"] += 1
            if calls["n"] == 2:
                raise KeyboardInterrupt
            return real_ingest(path)
        lab.ingest = flaky
        lab.run(max_cycles=4, interval=0, log=log)
        snap = snapshot(lab)
        self.assertEqual(snap["total_tokens"], snap["indexed"])  # file 1 kept
        lab.close()
        # Reference must see the same two-file corpus.
        ref = fresh(self.tmp.name + "/files-ref")
        (ref.corpus / "b.txt").write_text(
            "more exact steps Bubbles explains again and again", encoding="utf-8")
        ref_lines = []
        ref.run(max_cycles=4, interval=0,
                log=lambda *a, **k: ref_lines.append(a[0]))
        ref_snap = snapshot(ref); ref.close()
        lab = OmniIndexLab(self.tmp.name + "/files", seed=43)
        lab.run(max_cycles=4, interval=0, log=log)
        snap = snapshot(lab)
        self.assertEqual(snap["exp_outputs"], ref_snap["exp_outputs"])
        self.assertEqual(generated(lines), generated(ref_lines))
        self.assertEqual(snap["total_tokens"], ref_snap["total_tokens"])
        lab.close()

    def test_standalone_experiments_continue_across_reopen(self):
        lab = fresh(self.tmp.name + "/solo")
        lab.ingest(lab.corpus / "a.txt")
        outs = [lab.experiment(), lab.experiment()]
        lab.close()
        lab = OmniIndexLab(self.tmp.name + "/solo", seed=43)
        outs.append(lab.experiment()); lab.close()
        ref = fresh(self.tmp.name + "/solo-ref")
        ref.ingest(ref.corpus / "a.txt")
        self.assertEqual(outs, [ref.experiment() for _ in range(3)])
        ref.close()

    def test_damaged_token_total_healed_on_open(self):
        lab = fresh(self.tmp.name + "/heal")
        lab.ingest(lab.corpus / "a.txt")
        with lab.db:
            lab._meta_set("total_tokens", 0)  # pre-fix damage
        lab.close()
        lab = OmniIndexLab(self.tmp.name + "/heal", seed=43)
        snap = snapshot(lab)
        self.assertGreater(snap["indexed"], 0)
        self.assertEqual(snap["total_tokens"], snap["indexed"]); lab.close()

    def test_unseeded_rng_state_survives_reopen(self):
        lab = fresh(self.tmp.name + "/unseeded", seed=None)
        lab.run(max_cycles=2, interval=0, log=lambda *a, **k: None)
        state = lab.rng.getstate(); lab.close()
        lab = OmniIndexLab(self.tmp.name + "/unseeded", seed=None)
        self.assertEqual(lab.rng.getstate(), state); lab.close()

    def test_persisted_rng_state_beats_new_seed_on_reopen(self):
        lab = fresh(self.tmp.name + "/seeded")
        lab.run(max_cycles=2, interval=0, log=lambda *a, **k: None)
        state = lab.rng.getstate(); lab.close()
        lab = OmniIndexLab(self.tmp.name + "/seeded", seed=999)
        self.assertEqual(lab.rng.getstate(), state); lab.close()

if __name__ == "__main__":
    unittest.main()
