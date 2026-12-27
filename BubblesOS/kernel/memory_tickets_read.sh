#!/data/data/com.termux/files/usr/bin/bash
# Script 57: conversation-memory + ownerTickets head. READ-ONLY.
set -u
Q="$HOME/QuantaPhi/workers/infinity-brain-clock"
{
echo "===== MEMORY TICKETS READ ====="
date
sed -n '1,120p' "$Q/conversation-memory.mjs"
echo "-- ownerTickets --"
sed -n '1682,1780p' "$Q/worker.js"
echo "===== MEMORY TICKETS READ COMPLETE ====="
} | tee "$HOME/BubblesOS/logs/memory_tickets_read.txt"
