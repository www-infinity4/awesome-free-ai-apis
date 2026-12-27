#!/data/data/com.termux/files/usr/bin/bash
# Script 56: ownerTickets + conversationMemory definitions. READ-ONLY.
set -u
Q="$HOME/QuantaPhi/workers/infinity-brain-clock"
{
echo "===== OWNER TICKETS READ ====="
date
grep -rn 'function ownerTickets\|function conversationMemory' "$Q" | head
grep -rn 'ownerTickets\|conversationMemory' "$Q/worker.js" | head -5
ls "$Q" | head -40
echo "===== OWNER TICKETS READ COMPLETE ====="
} | tee "$HOME/BubblesOS/logs/owner_tickets_read.txt"
