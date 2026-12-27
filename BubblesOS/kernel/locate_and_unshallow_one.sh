#!/data/data/com.termux/files/usr/bin/bash
# BubblesOS script 6:
#  A) Locate GPT's shared-shard / distributed-vault program (read-only).
#  B) Unshallow ONE repo (Bubbles-Memory-People) as the test case,
#     rebundle it, and restore-test. This DOES use the network to fetch
#     full history from its existing origin - that is the export step.
#     It changes nothing on the origin and disconnects nothing.
set -u
BUBBLES_HOME="${BUBBLES_HOME:-$HOME/BubblesOS}"
cd "$BUBBLES_HOME" || exit 1
{
echo "===== LOCATE SHARD PROGRAM ====="
date
echo "-- files with shard/vault/distributed in the name --"
find "$HOME" -maxdepth 4 \
  \( -iname '*shard*' -o -iname '*distributed*vault*' -o -iname '*vault*' \) \
  -not -path '*/.git/*' -not -path '*/__pycache__/*' 2>/dev/null | head -60
echo "-- QuantaPhi distributed-vault --"
ls -la "$HOME/QuantaPhi/distributed-vault" 2>/dev/null || echo "not present"
echo "-- code files mentioning shard/erasure (names only) --"
grep -rliE 'shard|erasure|reed.?solomon' \
  "$HOME/QuantaPhi" "$HOME/BubblesVault" "$HOME/Moltnook" \
  "$HOME/Memory-Control" "$HOME/continuity" \
  --include='*.py' --include='*.js' --include='*.html' --include='*.md' \
  2>/dev/null | grep -v __pycache__ | head -40

echo "===== UNSHALLOW ONE: Bubbles-Memory-People ====="
REPO="$HOME/Bubbles-Memory-People"
echo "before: commits=$(git -C "$REPO" rev-list --count HEAD 2>/dev/null) shallow=$([ -f "$REPO/.git/shallow" ] && echo yes || echo no)"
git -C "$REPO" fetch --unshallow origin 2>&1 | tail -10
echo "after:  commits=$(git -C "$REPO" rev-list --count HEAD 2>/dev/null) shallow=$([ -f "$REPO/.git/shallow" ] && echo yes || echo no)"
echo "HEAD: $(git -C "$REPO" rev-parse HEAD 2>/dev/null)"

echo "===== REBUNDLE AND RESTORE TEST ====="
mkdir -p backups/unshallow-test
BUNDLE="backups/unshallow-test/Bubbles-Memory-People.bundle"
git -C "$REPO" bundle create "$BUBBLES_HOME/$BUNDLE" --all 2>&1 | tail -3
ls -lh "$BUNDLE"
TESTDIR="$(mktemp -d)"
BRANCH="$(git bundle list-heads "$BUNDLE" 2>/dev/null \
  | awk '$2 ~ /^refs\/heads\// {sub("refs/heads/","",$2); print $2; exit}')"
git clone -b "$BRANCH" "$BUNDLE" "$TESTDIR/restore" 2>&1 | tail -3
if [ -d "$TESTDIR/restore/.git" ]; then
  echo "restored HEAD: $(git -C "$TESTDIR/restore" rev-parse HEAD)"
  echo "expected HEAD: 1681960ac2421c889ec2699326569d62beafd811"
  echo "restored commits: $(git -C "$TESTDIR/restore" rev-list --count HEAD)"
  ls "$TESTDIR/restore" | head -20
else
  echo "RESTORE STILL FAILING - output above is the diagnosis"
fi
rm -rf "$TESTDIR"
echo "===== LOCATE AND UNSHALLOW ONE COMPLETE ====="
} | tee "$BUBBLES_HOME/logs/locate_and_unshallow_one.txt"
