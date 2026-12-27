#!/data/data/com.termux/files/usr/bin/bash
# BubblesOS script 7: unshallow every shallow top-level repo, rebundle,
# spot restore-test, record in journal. Network: fetches full history
# from each repo's existing origin (the export step). Changes nothing
# on any origin, disconnects nothing. GIT_TERMINAL_PROMPT=0 so a repo
# needing credentials fails fast and is reported, never hangs.
set -u
export GIT_TERMINAL_PROMPT=0
BUBBLES_HOME="${BUBBLES_HOME:-$HOME/BubblesOS}"
cd "$BUBBLES_HOME" || exit 1
STAMP="$(date +%Y%m%d-%H%M%S)"
OUT="backups/unshallowed-$STAMP"
mkdir -p "$OUT/bundles"
{
echo "===== UNSHALLOW ALL ====="
date
echo "bundle output: $OUT/bundles"
OK=0; FAIL=0; SKIPPED=0
for path in "$HOME"/*/; do
  [ -d "$path/.git" ] || continue
  name="$(basename "$path")"
  if [ ! -f "$path/.git/shallow" ]; then
    echo "SKIP full: $name"
    SKIPPED=$((SKIPPED+1))
    continue
  fi
  before="$(git -C "$path" rev-list --count HEAD 2>/dev/null || echo '?')"
  if git -C "$path" fetch --unshallow origin >/dev/null 2>&1; then
    after="$(git -C "$path" rev-list --count HEAD 2>/dev/null || echo '?')"
    if git -C "$path" bundle create "$BUBBLES_HOME/$OUT/bundles/$name.bundle" --all >/dev/null 2>&1; then
      echo "OK $name commits $before -> $after bundle=yes"
      OK=$((OK+1))
    else
      echo "OK-NOBUNDLE $name commits $before -> $after"
      OK=$((OK+1))
    fi
  else
    echo "FAIL $name (fetch failed - auth, network, or origin gone)"
    FAIL=$((FAIL+1))
  fi
done
echo "unshallowed ok: $OK  failed: $FAIL  already full: $SKIPPED"
du -sh "$OUT" 2>/dev/null

echo "===== SPOT RESTORE TESTS ====="
for name in Bubbles-Memory-People QuantaPhi Moltnook; do
  bundle="$OUT/bundles/$name.bundle"
  [ -e "$bundle" ] || bundle="backups/unshallow-test/$name.bundle"
  [ -e "$bundle" ] || { echo "$name: no bundle"; continue; }
  TESTDIR="$(mktemp -d)"
  BRANCH="$(git bundle list-heads "$bundle" 2>/dev/null \
    | awk '$2 ~ /^refs\/heads\// {sub("refs/heads/","",$2); print $2; exit}')"
  if git clone -q -b "$BRANCH" "$bundle" "$TESTDIR/restore" 2>/dev/null; then
    echo "$name restored HEAD $(git -C "$TESTDIR/restore" rev-parse --short HEAD) commits $(git -C "$TESTDIR/restore" rev-list --count HEAD)"
  else
    echo "$name RESTORE FAILED"
  fi
  rm -rf "$TESTDIR"
done

echo "===== JOURNAL RECORD ====="
PY="$(command -v python3 || command -v python)"
BUBBLES_HOME="$BUBBLES_HOME" OK="$OK" FAIL="$FAIL" OUT="$OUT" "$PY" <<'PYEOF'
import hashlib, json, os, sqlite3, time
home = os.environ["BUBBLES_HOME"]
db = sqlite3.connect(os.path.join(home, "memory", "bubbles.db"))
seq, prev = db.execute(
    "SELECT COALESCE(MAX(seq)+1,0), "
    "COALESCE((SELECT hash FROM journal ORDER BY seq DESC LIMIT 1),"
    "'0000000000000000000000000000000000000000000000000000000000000000') "
    "FROM journal").fetchone()
payload = {"unshallowed_ok": int(os.environ["OK"]),
           "failed": int(os.environ["FAIL"]),
           "bundle_dir": os.environ["OUT"],
           "external_services_changed": "NONE"}
body = {"seq": seq, "kind": "unshallow", "payload": payload, "prev": prev}
digest = hashlib.sha256(json.dumps(body, sort_keys=True).encode()).hexdigest()
db.execute("INSERT INTO journal VALUES(?,?,?,?,?,?)",
           (seq, time.time(), "unshallow",
            json.dumps(payload, sort_keys=True), prev, digest))
db.commit()
previous, count = "0" * 64, 0
for s, kind, payload_json, p, d in db.execute(
        "SELECT seq,kind,payload_json,prev_hash,hash FROM journal ORDER BY seq"):
    b = {"seq": s, "kind": kind, "payload": json.loads(payload_json), "prev": p}
    expected = hashlib.sha256(json.dumps(b, sort_keys=True).encode()).hexdigest()
    assert s == count and p == previous and d == expected, s
    previous, count = d, count + 1
print("PASS: journal chain, entries:", count)
print("NEW HEAD:", previous)
db.close()
PYEOF
echo "===== UNSHALLOW ALL COMPLETE ====="
} | tee "$BUBBLES_HOME/logs/unshallow_all.txt"
