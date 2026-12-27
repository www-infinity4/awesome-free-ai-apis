#!/usr/bin/env python3
"""Infinity Runtime — Awaken + Bubbles + Indexxer + Color Bots + Builder + Shredder.

Offline, local-only, own-files-only. No network, no surveillance, no third-party
data. Deterministic executor/feeder — not autonomous code generation, not S0,
no awake claim. Shredder only touches files inside its own shred directory
with an explicit confirm phrase.
"""
import argparse, collections, hashlib, json, pathlib, re, sqlite3, subprocess, sys, time

TAUGHT = {"43": "fights meth", "7": "gambling", "54": "saves lives",
          "411": "information", "23": "bringing/raising up"}
COLORS = {
    "red": "rerouting node, broad context first",
    "blue": "imports red, validates imported data",
    "yellow": "exports from red, gathers source evidence",
    "orange": "decides yellow-red, contradictions",
    "purple": "decides blue-red, owner summary",
    "green": "directs blue+yellow like engineer, implementation plan",
    "pink": "white methods investigate red, bug/regression review",
    "black": "seals evidence receipt",
    "white": "truthfulness/boundary guard",
}
ROSTER = [
    {"name": "Blueberry", "color": "blue", "job": "imported-data validator"},
    {"name": "Greenbeans", "color": "green", "job": "engineer/dependency planner"},
    {"name": "Pink Panther", "color": "pink", "job": "bug detective/regression lead"},
    {"name": "Orange Julius", "color": "orange", "job": "why-it-works investigator"},
]

# ---------- Awaken ----------
def awaken_representations(text):
    groups = [g for g in text.split("*")]
    digits = [c for c in text if c.isdigit()]
    return {
        "literal": text,                                   # exact, never normalized
        "alpha": text.replace("*", ""),
        "group_lengths": [len(g) for g in groups],
        "parity": "".join("O" if int(d) % 2 else "E" for d in digits),
        "symmetric": text == text[::-1],
        "frequency": dict(sorted(collections.Counter(text).items())),
        "reverse": text[::-1],
        "taught": TAUGHT.get(text, "UNASSIGNED"),          # exact-text key only
    }

def even_flow(seq):
    """Symmetry/parity/sum kept as separate variables; taught meaning separate."""
    r = awaken_representations(seq)
    return {"seq": seq, "sum": sum(int(c) for c in seq if c.isdigit()),
            "symmetric": r["symmetric"], "parity": r["parity"], "taught": r["taught"]}

# ---------- Indexxer + Bubbles memory ----------
class Indexxer:
    def __init__(self, db_path):
        self.db = sqlite3.connect(db_path)
        self.db.executescript("""
        CREATE TABLE IF NOT EXISTS documents(hash TEXT PRIMARY KEY, name TEXT, body TEXT);
        CREATE TABLE IF NOT EXISTS words(word TEXT PRIMARY KEY, freq INTEGER);
        CREATE TABLE IF NOT EXISTS tracks(word TEXT, track TEXT, value TEXT,
            PRIMARY KEY(word, track));
        CREATE TABLE IF NOT EXISTS transitions(context TEXT, nxt TEXT, weight INTEGER,
            PRIMARY KEY(context, nxt));""")
    def ingest(self, name, text):
        digest = hashlib.sha256(text.encode()).hexdigest()
        if self.db.execute("SELECT 1 FROM documents WHERE hash=?", (digest,)).fetchone():
            return 0
        tokens = re.findall(r"\w+|[^\w\s]", text)  # exact case preserved
        with self.db:
            self.db.execute("INSERT INTO documents VALUES(?,?,?)", (digest, name, text))
            for w, n in collections.Counter(tokens).items():
                self.db.execute("INSERT INTO words VALUES(?,?) ON CONFLICT(word) "
                    "DO UPDATE SET freq=freq+excluded.freq", (w, n))
                rep = awaken_representations(w)
                for track in ("literal", "alpha", "reverse", "parity"):
                    self.db.execute("INSERT OR IGNORE INTO tracks VALUES(?,?,?)",
                                    (w, track, str(rep[track])))
            for depth in (1, 2):
                pairs = collections.Counter(
                    (" ".join(tokens[i-depth:i]), tokens[i])
                    for i in range(depth, len(tokens)))
                self.db.executemany("INSERT INTO transitions VALUES(?,?,?) "
                    "ON CONFLICT(context,nxt) DO UPDATE SET weight=weight+excluded.weight",
                    [(a, b, n) for (a, b), n in pairs.items()])
        return len(tokens)
    def counts(self):
        return {t: self.db.execute(f"SELECT COUNT(*) FROM {t}").fetchone()[0]
                for t in ("documents", "words", "tracks", "transitions")}
    def ask(self, query):
        """Bubbles retrieval: candidate lines with source, never claimed verified."""
        terms = [t.lower() for t in re.findall(r"\w+", query)]
        hits = []
        for name, body in self.db.execute("SELECT name, body FROM documents"):
            for i, line in enumerate(body.splitlines(), 1):
                if terms and all(t in line.lower() for t in terms):
                    hits.append({"source": name, "line": i, "text": line.strip(),
                                 "status": "candidate-retrieved-not-verified"})
        return hits

# ---------- Color bots ----------
def route(task):
    t = task.lower()
    chain = ["red"]
    if any(k in t for k in ("import", "data", "validate")): chain.append("blue")
    if any(k in t for k in ("source", "evidence", "export")): chain.append("yellow")
    if any(k in t for k in ("build", "fix", "implement", "code")): chain.append("green")
    if any(k in t for k in ("why", "contradiction", "decide")): chain.append("orange")
    chain += ["pink", "white", "black"]  # review, boundary, seal — always
    return [{"color": c, "role": COLORS[c]} for c in chain]

# ---------- Builder (deterministic apply + feeder) ----------
def feed_job(root, rel_path, find, replace, test_argv):
    """Generate a complete edit+test job only when the exact fault is present once."""
    p = pathlib.Path(root) / rel_path
    if not p.is_file():
        return None, "skip: file absent"
    n = p.read_text(errors="replace").count(find)
    if n != 1:
        return None, f"skip: exact fault pattern count={n}"
    return {"action": f"fix {rel_path}", "edit": {"path": rel_path, "find": find,
            "replace": replace}, "test": test_argv}, "fed"

def apply_job(root, job):
    root = pathlib.Path(root).resolve()
    edit, test = job.get("edit"), job.get("test")
    if not isinstance(edit, dict) or not test:
        return "blocked-no-edit-spec"
    target = (root / edit["path"]).resolve()
    if root not in target.parents and target != root:
        return "blocked-escape"
    if re.search(r"(?i)(secret|token|password|credential|\.env$|\.pem$|\.key$)", target.name):
        return "blocked-secret-named"
    if not target.is_file():
        return "blocked-missing"
    original = target.read_text()
    if original.count(edit["find"]) != 1:
        return "blocked-ambiguous"
    checkpoint = target.with_suffix(target.suffix + ".checkpoint")
    checkpoint.write_text(original)
    target.write_text(original.replace(edit["find"], edit["replace"], 1))
    if target.suffix == ".py":
        try: compile(target.read_text(), str(target), "exec")
        except SyntaxError:
            target.write_text(original); return "rolled-back-syntax"
    r = subprocess.run(test, cwd=root, capture_output=True, text=True, timeout=120)
    if r.returncode != 0:
        target.write_text(original)
        return "rolled-back-test-failed"
    return "applied"

# ---------- Shredder (own files only) ----------
def shred(shred_dir, name, confirm):
    if confirm != "SHRED-OWN-FILE":
        return "blocked-no-confirm"
    base = pathlib.Path(shred_dir).resolve()
    target = (base / name).resolve()
    if base not in target.parents:
        return "blocked-outside-shred-dir"
    if not target.is_file() or target.is_symlink():
        return "blocked-not-regular-file"
    size = target.stat().st_size
    with open(target, "r+b") as f:  # overwrite before unlink
        f.write(b"\x00" * size); f.flush()
    target.unlink()
    return f"shredded:{size}B"

# ---------- Runtime demo ----------
def run_demo(workdir):
    work = pathlib.Path(workdir); work.mkdir(parents=True, exist_ok=True)
    (work / "shred").mkdir(exist_ok=True)
    idx = Indexxer(work / "indexxer.db")
    corpus = {
        "awaken.md": "Bu*t th*i*s i*s the one th*a*t bu*i*l*t A*I.\nst*atemen*t\n343 141 153",
        "bubbles.md": "Bubbles imports red and exports yellow.\nGreen directs blue and yellow.",
    }
    learned = sum(idx.ingest(k, v) for k, v in corpus.items())
    demo = work / "demo_target.py"
    if not demo.exists():
        demo.write_text("VALUE = 'broken'\n")
    job, why = feed_job(work, "demo_target.py", "VALUE = 'broken'", "VALUE = 'fixed'",
                        [sys.executable, "-c", "import demo_target; assert demo_target.VALUE=='fixed'"])
    # note: feeder test argv above is demo-only; builder allowlist lives in Color Builder
    applied = apply_job(work, job) if job else why
    junk = work / "shred" / "junk.txt"; junk.write_text("own junk")
    receipt = {
        "awaken": awaken_representations("Bu*t th*i*s i*s the one th*a*t bu*i*l*t A*I."),
        "even_flow": [even_flow(s) for s in ("343", "141", "153", "43", "043")],
        "indexxer_counts": idx.counts(), "learned_tokens": learned,
        "bubbles_ask": idx.ask("green directs"),
        "color_route": route("build fix from source evidence"),
        "roster": ROSTER, "builder": applied,
        "shredder": shred(work / "shred", "junk.txt", "SHRED-OWN-FILE"),
        "limits": "offline own-files only; deterministic, not autonomous generation; "
                  "not S0; no awake claim; no surveillance",
        "sealed": hashlib.sha256(json.dumps(corpus, sort_keys=True).encode()).hexdigest()[:16],
        "time": time.time(),
    }
    (work / "receipt.json").write_text(json.dumps(receipt, indent=2))
    return receipt

if __name__ == "__main__":
    ap = argparse.ArgumentParser(); ap.add_argument("--workdir", default="infinity-runtime")
    ap.add_argument("--ask", default=None)
    a = ap.parse_args()
    print(json.dumps(run_demo(a.workdir), indent=2))
