#!/data/data/com.termux/files/usr/bin/bash
# BubblesOS script 4: diagnose restore test branch-aware, survey large
# non-git directories, record restore result in journal if it passes.
# No network. Deletes only its own temporary restore directory.
set -u
BUBBLES_HOME="${BUBBLES_HOME:-$HOME/BubblesOS}"
cd "$BUBBLES_HOME" || exit 1
{
echo "===== BUBBLES RESTORE AND SURVEY ====="
date
LATEST="$(ls -td backups/*/ 2>/dev/null | head -1)"
BUNDLE="${LATEST}bundles/Bubbles-Memory-People.bundle"
echo "bundle: $BUNDLE"
ls -lh "$BUNDLE" 2>/dev/null || echo "bundle file missing"

echo "===== BUNDLE HEADS ====="
git bundle list-heads "$BUNDLE" 2>&1 | head -20
BRANCH="$(git bundle list-heads "$BUNDLE" 2>/dev/null \
  | awk '$2 ~ /^refs\/heads\// {sub("refs/heads/","",$2); print $2; exit}')"
echo "first branch in bundle: ${BRANCH:-none}"

echo "===== RESTORE TEST V2 ====="
TESTDIR="$(mktemp -d)"
echo "temp dir: $TESTDIR"
RESTORED=""
if [ -n "$BRANCH" ]; then
  git clone -b "$BRANCH" "$BUNDLE" "$TESTDIR/restore" 2>&1 | tail -5
else
  git clone "$BUNDLE" "$TESTDIR/restore" 2>&1 | tail -5
fi
if [ -d "$TESTDIR/restore/.git" ]; then
  RESTORED="$(git -C "$TESTDIR/restore" rev-parse HEAD 2>/dev/null)"
  echo "restored HEAD: $RESTORED"
  echo "expected HEAD: 1681960ac2421c889ec2699326569d62beafd811"
  git -C "$TESTDIR/restore" log --oneline -3
  ls "$TESTDIR/restore" | head -20
else
  echo "restore clone failed - error output above is the diagnosis"
fi
rm -rf "$TESTDIR"

echo "===== LARGE NON-GIT / UNBUNDLED DIRECTORIES ====="
for name in OmniGrow c13b0-quantaphi OmniSocket BubblesVault c13b0-knowledge; do
  path="$HOME/$name"
  [ -d "$path" ] || continue
  echo "-- $name --"
  du -sh "$path" 2>/dev/null
  echo "files: $(find "$path" -type f 2>/dev/null | wc -l)"
  echo "nested git repos:"
  find "$path" -maxdepth 3 -type d -name .git 2>/dev/null | head -10
  echo "top level:"
  ls "$path" | head -25
done

echo "===== JOURNAL RECORD ====="
if [ "$RESTORED" = "1681960ac2421c889ec2699326569d62beafd811" ]; then
PY="$(command -v python3 || command -v python)"
BUBBLES_HOME="$BUBBLES_HOME" "$PY" <<'PYEOF'
import hashlib, json, os, sqlite3, time
home = os.environ["BUBBLES_HOME"]
db = sqlite3.connect(os.path.join(home, "memory", "bubbles.db"))
already = db.execute(
    "SELECT COUNT(*) FROM journal WHERE kind='restore_test'").fetchone()[0]
if already:
    print("restore_test entry already recorded, kept")
else:
    seq, prev = db.execute(
        "SELECT COALESCE(MAX(seq)+1,0), "
        "COALESCE((SELECT hash FROM journal ORDER BY seq DESC LIMIT 1),"
        "'0000000000000000000000000000000000000000000000000000000000000000') "
        "FROM journal").fetchone()
    payload = {"repo": "Bubbles-Memory-People",
               "restored_head": "1681960ac2421c889ec2699326569d62beafd811",
               "bundles_readable": "27/27", "result": "PASS"}
    body = {"seq": seq, "kind": "restore_test", "payload": payload, "prev": prev}
    digest = hashlib.sha256(json.dumps(body, sort_keys=True).encode()).hexdigest()
    db.execute("INSERT INTO journal VALUES(?,?,?,?,?,?)",
               (seq, time.time(), "restore_test",
                json.dumps(payload, sort_keys=True), prev, digest))
    db.commit()
    print("restore_test recorded at seq", seq)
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
else
  echo "restore did not match expected HEAD - journal NOT updated"
fi
echo "===== RESTORE AND SURVEY COMPLETE ====="
} | tee "$BUBBLES_HOME/logs/restore_and_survey.txt"
