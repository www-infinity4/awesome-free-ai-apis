#!/data/data/com.termux/files/usr/bin/bash
# Script 54: locate owner_ticket_request_failed + owner context. READ-ONLY.
set -u
Q="$HOME/QuantaPhi"
{
echo "===== TICKET FAIL CHECK ====="
date
grep -rn 'owner_ticket_request_failed' "$Q" --include='*.js' --include='*.mjs' \
  2>/dev/null | grep -v node_modules | head -10
echo "-- owner context unavailable source --"
grep -rn 'Owner context unavailable\|ownerContext' "$Q" \
  --include='*.js' --include='*.mjs' 2>/dev/null | grep -v node_modules | head -15
echo "===== TICKET FAIL CHECK COMPLETE ====="
} | tee "$HOME/BubblesOS/logs/ticket_fail_check.txt"
