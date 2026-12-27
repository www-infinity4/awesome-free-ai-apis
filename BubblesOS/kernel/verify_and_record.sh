#!/data/data/com.termux/files/usr/bin/bash
# BubblesOS script 3: verify bundles, check storage, record preservation
# in the journal, first BubblesOS commit. No network, no deletions except
# its own temporary restore-test directory.
set -u
BUBBLES_HOME="${BUBBLES_HOME:-$HOME/BubblesOS}"
cd "$BUBBLES_HOME" || exit 1
{
echo "===== BUBBLES VERIFY AND RECORD ====="
date
echo "===== STORAGE ====="
df -h "$HOME"
du -sh backups/* 2>/dev/null | sort -h
echo "-- largest home directories --"
du -sk "$HOME"/* 2>/dev/null | sort -nr | head -15

echo "===== UNCOMMITTED WORK ====="
echo "-- QuantaPhi --"
git -C "$HOME/QuantaPhi" status --short 2>/dev/null || echo "not found"
git -C "$HOME/QuantaPhi" diff --stat 2>/dev/null | tail -5
echo "-- BubblesOS --"
git status --short

echo "===== BUNDLE VERIFICATION ====="
LATEST="$(ls -td backups/*/ 2>/dev/null | head -1)"
echo "latest backup: $LATEST"
OK=0; FAIL=0; TOTAL=0
for bundle in "$LATEST"bundles/*.bundle; do
  [ -e "$bundle" ] || continue
  TOTAL=$((TOTAL+1))
  if git bundle list-heads "$bundle" >/dev/null 2>&1; then
    OK=$((OK+1))
  else
    FAIL=$((FAIL+1)); echo "FAIL: $bundle"
  fi
done
echo "bundles readable: $OK / $TOTAL (failed: $FAIL)"
du -sh "$LATEST" 2>/dev/null

echo "===== RESTORE TEST (small memory repo) ====="
TESTDIR="$(mktemp -d)"
if git clone -q "$LATEST/bundles/Bubbles-Memory-People.bundle" "$TESTDIR/restore" 2>/dev/null; then
  echo "restored HEAD: $(git -C "$TESTDIR/restore" rev-parse HEAD)"
  echo "expected HEAD: 1681960ac2421c889ec2699326569d62beafd811"
else
  echo "restore test could not run (bundle missing?)"
fi
rm -rf "$TESTDIR"

echo "===== JOURNAL RECORD ====="
PY="$(command -v python3 || command -v python)"
BUBBLES_HOME="$BUBBLES_HOME" "$PY" <<'PYEOF'
import hashlib, json, os, sqlite3, time
home = os.environ["BUBBLES_HOME"]
db = sqlite3.connect(os.path.join(home, "memory", "bubbles.db"))
stamp = "20261214-230615-405039"
already = db.execute(
    "SELECT COUNT(*) FROM journal WHERE kind='preservation' "
    "AND payload_json LIKE ?", (f"%{stamp}%",)).fetchone()[0]
if already:
    print("preservation entry already recorded, kept")
else:
    seq, prev = db.execute(
        "SELECT COALESCE(MAX(seq)+1,0), "
        "COALESCE((SELECT hash FROM journal ORDER BY seq DESC LIMIT 1),"
        "'0000000000000000000000000000000000000000000000000000000000000000') "
        "FROM journal").fetchone()
    payload = {"backup": stamp, "components": 30, "bundles": 27,
               "db_sha256": "73dec37a6047c341b30bfea48fd683856a681c5f7a48fc91209018598e6cff52",
               "free_mib_at_preserve": 702,
               "quantaphi_changed_items": 1,
               "external_services_changed": "NONE"}
    body = {"seq": seq, "kind": "preservation", "payload": payload, "prev": prev}
    digest = hashlib.sha256(json.dumps(body, sort_keys=True).encode()).hexdigest()
    db.execute("INSERT INTO journal VALUES(?,?,?,?,?,?)",
               (seq, time.time(), "preservation",
                json.dumps(payload, sort_keys=True), prev, digest))
    db.commit()
    print("preservation entry recorded at seq", seq)
# verify whole chain
previous, count = "0" * 64, 0
for seq, kind, payload, prev, digest in db.execute(
        "SELECT seq,kind,payload_json,prev_hash,hash FROM journal ORDER BY seq"):
    body = {"seq": seq, "kind": kind, "payload": json.loads(payload), "prev": prev}
    expected = hashlib.sha256(json.dumps(body, sort_keys=True).encode()).hexdigest()
    assert seq == count and prev == previous and digest == expected, seq
    previous, count = digest, count + 1
print("PASS: journal chain, entries:", count)
print("NEW HEAD:", previous)
db.close()
PYEOF

echo "===== BUBBLESOS FIRST COMMIT ====="
if git rev-parse HEAD >/dev/null 2>&1; then
  echo "already has commits:"; git log --oneline -3
else
  git config user.name >/dev/null 2>&1 || git config user.name "Kris Watson"
  git config user.email >/dev/null 2>&1 || git config user.email "bubbles@localhost"
  for path in .gitignore README.md kernel/config.json kernel/inventory.sh \
              kernel/bootstrap.sh kernel/preserve.py kernel/verify_and_record.sh; do
    [ -e "$path" ] && git add "$path"
  done
  git status --short
  git commit -q -m "BubblesOS genesis: kernel, journal, preservation" \
    && git log --oneline -1 || echo "commit did not happen - see status above"
fi
echo "===== VERIFY AND RECORD COMPLETE ====="
} | tee "$BUBBLES_HOME/logs/verify_and_record.txt"
