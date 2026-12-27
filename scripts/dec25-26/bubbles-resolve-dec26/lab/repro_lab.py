#!/usr/bin/env python3
"""Reproduce Omni Index Lab restart regressions against a given module dir.

Usage: python3 repro_lab.py [dir-containing-omni_index_lab.py]
Default: the original Dec 25 packet (expected FAIL). Point it at this
packet's src/ to see PASS. Exit 0 = all restart-equivalence checks pass.
"""
import pathlib, sys, tempfile
src = sys.argv[1] if len(sys.argv) > 1 else str(
    pathlib.Path.home() / "workspace/proactivity/omni-index-lab-dec25/src")
sys.path.insert(0, src)
from omni_index_lab import OmniIndexLab

CORPUS = ("Bubbles grabs exact code and explains every step "
          "Bubbles grabs exact code again and explains more steps "
          "exact code explains Bubbles every single time again")
failures = []

def check(name, ok, detail):
    print(("PASS " if ok else "FAIL ") + name + " :: " + detail)
    if not ok:
        failures.append(name)

def fresh(root):
    lab = OmniIndexLab(root, seed=43)
    (lab.corpus / "a.txt").write_text(CORPUS, encoding="utf-8")
    return lab

def snapshot(lab):
    exps = [r[0] for r in lab.db.execute(
        "SELECT output FROM experiments ORDER BY id")]
    total_meta = lab._meta_get("total_tokens", 0)
    total_docs = lab.db.execute(
        "SELECT COALESCE(SUM(tokens),0) FROM documents").fetchone()[0]
    return {"exp_outputs": exps, "total_meta": total_meta,
            "total_docs": total_docs, **lab.counts()}

# 1) Uninterrupted 4 cycles (reference).
with tempfile.TemporaryDirectory() as td:
    lab = fresh(td + "/ref")
    gen_ref = []
    lab.run(max_cycles=4, interval=0,
            log=lambda *a, **k: gen_ref.append(a[0]) if a[0].startswith("GENERATED") else None)
    ref = snapshot(lab); lab.close()

# 2) Restart: 2 cycles, close, reopen (new process equivalent), 2 more.
with tempfile.TemporaryDirectory() as td:
    lab = fresh(td + "/split")
    gen_split = []
    log = lambda *a, **k: gen_split.append(a[0]) if a[0].startswith("GENERATED") else None
    lab.run(max_cycles=2, interval=0, log=log); lab.close()
    lab = OmniIndexLab(td + "/split", seed=43)
    lab.run(max_cycles=2, interval=0, log=log)
    split = snapshot(lab); lab.close()

check("restart 2+2 experiments == 4 uninterrupted",
      split["exp_outputs"] == ref["exp_outputs"],
      f"ref={len(ref['exp_outputs'])} experiments, split={len(split['exp_outputs'])}")
check("restart 2+2 GENERATED output == 4 uninterrupted",
      gen_split == gen_ref,
      f"ref_lines={len(gen_ref)} split_lines={len(gen_split)} identical={gen_split == gen_ref}")
check("restart 2+2 token total recorded == indexed",
      split["total_meta"] == split["total_docs"] == ref["total_docs"],
      f"recorded={split['total_meta']} indexed={split['total_docs']}")

# 3) Interrupt mid-cycle: KeyboardInterrupt raised from experiment(),
#    after ingest already committed its document.
with tempfile.TemporaryDirectory() as td:
    lab = fresh(td + "/int")
    orig_experiment = lab.experiment
    def boom(*a, **k):
        raise KeyboardInterrupt
    lab.experiment = boom
    lab.run(max_cycles=4, interval=0, log=lambda *a, **k: None)
    mid = snapshot(lab)
    check("interrupt mid-cycle keeps token total (indexed == recorded)",
          mid["total_meta"] == mid["total_docs"] and mid["total_docs"] > 0,
          f"indexed={mid['total_docs']} recorded={mid['total_meta']}")
    lab.close()
    # Resume in a fresh object and finish the remaining cycles.
    lab = OmniIndexLab(td + "/int", seed=43)
    lab.run(max_cycles=4, interval=0, log=lambda *a, **k: None)
    resumed = snapshot(lab); lab.close()
    check("interrupt + resume == uninterrupted 4 cycles",
          resumed["exp_outputs"] == ref["exp_outputs"]
          and resumed["total_meta"] == ref["total_docs"],
          f"experiments={len(resumed['exp_outputs'])} vs ref={len(ref['exp_outputs'])}, "
          f"recorded={resumed['total_meta']} indexed={resumed['total_docs']}")

print("RESULT:", "ALL PASS" if not failures else f"{len(failures)} FAILURE(S): {failures}")
sys.exit(1 if failures else 0)
