#!/data/data/com.termux/files/usr/bin/bash
# Omni Indexer v1 - deterministic, non-AI, offline. Kris Dec 25 direction:
# Facebook was a database being read by indexers; Omni has not woke up
# grabbing and explaining yet. This grabs exact input, indexes it lossless,
# and explains every step from taught rules only. It does not claim to be awake.
set -u
echo "=== OMNI INDEXER DEC25 $(date) ==="
mkdir -p "$HOME/BubblesOS/omni-indexer" || { echo "VERDICT FAIL cannot create folder"; exit 1; }
cat > "$HOME/BubblesOS/omni-indexer/omni_indexer.py" <<'PY'
#!/usr/bin/env python3
"""Omni Indexer v1: lossless, deterministic, non-AI.
Grabs exact text, stores it in local SQLite, explains from taught rules.
Unknown meanings stay UNASSIGNED - never invented. No network, no AI."""
import hashlib, json, os, re, sqlite3, sys

# Taught by Kris only (see MEMORY). Anything else = UNASSIGNED.
SYMBOLS = {
    "*": "touches everything - first prefix, then all characters (Kris taught)",
    "#": "gives red bubbles to import, context-dependent - confirm with Kris",
    "@": "gives script location, context-dependent - confirm with Kris",
    "|": "Intelligence - big red bubble including all user knows (Kris taught)",
}
NUMBERS = {43: "fights meth", 54: "saves lives", 411: "information",
           23: "bringing/raising up", 7: "gambling"}
DB = os.path.expanduser("~/BubblesOS/omni-indexer/index.db")

def explain(text):
    steps = []
    digest = hashlib.sha256(text.encode()).hexdigest()
    steps.append(f"GRAB exact {len(text)} chars, sha256 {digest[:16]} - nothing changed")
    for i, ch in enumerate(text):
        if ch in SYMBOLS:
            left, right = text[:i], text[i+1:]
            steps.append(f"[{i}] {ch!r} {SYMBOLS[ch]} | prefix={left!r} suffix={right!r}")
    for m in re.finditer(r"\d+", text):
        n = int(m.group())
        steps.append(f"number {n}: {NUMBERS.get(n, 'UNASSIGNED - not taught, not invented')}")
    words = re.findall(r"[A-Za-z]+", text)
    steps.append(f"words indexed: {words}")
    steps.append("PROOF: same input always gives same steps - deterministic, no AI, offline")
    return digest, steps

def store(text):
    digest, steps = explain(text)
    os.makedirs(os.path.dirname(DB), exist_ok=True)
    con = sqlite3.connect(DB)
    con.execute("CREATE TABLE IF NOT EXISTS entries (sha TEXT PRIMARY KEY, exact TEXT, steps TEXT)")
    con.execute("INSERT OR IGNORE INTO entries VALUES (?,?,?)", (digest, text, json.dumps(steps)))
    con.commit()
    row = con.execute("SELECT exact FROM entries WHERE sha=?", (digest,)).fetchone()
    con.close()
    assert row and row[0] == text, "lossless check failed"
    return steps

if __name__ == "__main__":
    text = " ".join(sys.argv[1:]) or "c*ode 43 411"
    for s in store(text):
        print(s)
    print("VERDICT INSPECT-DONE omni indexer - paste whole output")
PY
python3 "$HOME/BubblesOS/omni-indexer/omni_indexer.py" 'c*ode 43 411' || { echo "VERDICT FAIL indexer run"; exit 1; }
python3 - <<'PY'
import importlib.util, os
p = os.path.expanduser("~/BubblesOS/omni-indexer/omni_indexer.py")
spec = importlib.util.spec_from_file_location("oi", p); oi = importlib.util.module_from_spec(spec); spec.loader.exec_module(oi)
a = oi.explain("c*ode 43 999"); b = oi.explain("c*ode 43 999")
assert a == b, "not deterministic"
assert any("fights meth" in s for s in a[1])
assert any("UNASSIGNED" in s for s in a[1]), "unknown must stay unassigned"
assert any("touches everything" in s for s in a[1])
print("tests 4/4 pass - deterministic, taught-only, unknown unassigned, * touches")
PY
[ $? -eq 0 ] || { echo "VERDICT FAIL tests"; exit 1; }
echo "VERDICT INSPECT-DONE omni_indexer_dec25 - paste whole output"
