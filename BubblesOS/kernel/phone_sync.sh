#!/usr/bin/env bash
# phone_sync.sh — pull GitHub backup down into the phone journal/home.
# Phone is home, GitHub is backup: this only pulls (fast-forward only).
# Never pushes, never deletes, never overwrites uncommitted work.
# Dirty repos are skipped and named. No secrets asked, none printed.
set -u

SYNC_HOME="${SYNC_HOME:-$HOME}"
LOG_DIR="${SYNC_LOG_DIR:-$SYNC_HOME/BubblesOS/logs}"
mkdir -p "$LOG_DIR"
TS="$(date +%Y%m%d-%H%M%S)"
RECEIPT="$LOG_DIR/phone_sync_$TS.txt"
JOURNAL="$LOG_DIR/phone_sync_journal.txt"

updated=0; current=0; skipped_dirty=0; local_only=0; failed=0; total=0

log() { echo "$*" | tee -a "$RECEIPT"; }

log "PHONE SYNC $TS  home=$SYNC_HOME"
log "Rule: pull fast-forward only. Dirty work is never touched."

for dir in "$SYNC_HOME"/*/; do
  [ -d "$dir/.git" ] || continue
  name="$(basename "$dir")"
  total=$((total+1))
  before="$(git -C "$dir" rev-parse --short HEAD 2>/dev/null || echo none)"

  # Ignore this script's own receipt/journal files so BubblesOS can still sync.
  if [ -n "$(git -C "$dir" status --porcelain -- . ':(exclude)logs/phone_sync*' 2>/dev/null)" ]; then
    log "SKIP-DIRTY $name head=$before (uncommitted work left exactly as-is)"
    skipped_dirty=$((skipped_dirty+1)); continue
  fi
  if ! git -C "$dir" remote get-url origin >/dev/null 2>&1; then
    log "LOCAL-ONLY $name head=$before (no GitHub remote; phone copy is the only copy)"
    local_only=$((local_only+1)); continue
  fi
  if ! git -C "$dir" fetch --quiet origin 2>/dev/null; then
    log "FAIL-FETCH $name head=$before (network or login; nothing changed)"
    failed=$((failed+1)); continue
  fi
  if git -C "$dir" pull --ff-only --quiet 2>/dev/null; then
    after="$(git -C "$dir" rev-parse --short HEAD 2>/dev/null || echo none)"
    if [ "$before" = "$after" ]; then
      log "CURRENT $name head=$after"
      current=$((current+1))
    else
      changed="$(git -C "$dir" diff --name-only "$before" "$after" 2>/dev/null | wc -l | tr -d ' ')"
      log "UPDATED $name $before -> $after files_changed=$changed"
      updated=$((updated+1))
    fi
  else
    log "FAIL-PULL $name head=$before (not fast-forward; needs a human look, nothing overwritten)"
    failed=$((failed+1))
  fi
done

log "SUMMARY repos=$total updated=$updated current=$current skip_dirty=$skipped_dirty local_only=$local_only failed=$failed"
if [ "$failed" -eq 0 ]; then
  log "VERDICT PASS phone journal synced from GitHub backup"
else
  log "VERDICT PARTIAL some repos need attention above; nothing was overwritten"
fi
log "RECEIPT $RECEIPT"

# Seal the receipt into the phone journal log.
if command -v sha256sum >/dev/null 2>&1; then
  HASH="$(sha256sum "$RECEIPT" | awk '{print $1}')"
else
  HASH="$(python3 -c "import hashlib,sys;print(hashlib.sha256(open(sys.argv[1],'rb').read()).hexdigest())" "$RECEIPT")"
fi
echo "$TS receipt=$RECEIPT sha256=$HASH updated=$updated current=$current skip_dirty=$skipped_dirty failed=$failed" >> "$JOURNAL"
echo "JOURNAL $JOURNAL sha256=$HASH"
