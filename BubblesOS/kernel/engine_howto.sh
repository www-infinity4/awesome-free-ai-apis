#!/data/data/com.termux/files/usr/bin/bash
# Script 17: how is the engine started? READ-ONLY.
set -u
{
echo "===== ENGINE HOWTO ====="
date
echo "-- engine README: run/dispatch/schedule lines --"
grep -niE 'run|dispatch|schedule|cron|workflow|lease|claim' \
  "$HOME/Moltnook/agents/repository-engine/README.md" 2>/dev/null | head -40
echo "-- Moltnook workflows --"
ls "$HOME/Moltnook/.github/workflows" 2>/dev/null
echo "-- workflow triggers (names only) --"
grep -hE '^name:|^on:|schedule:|workflow_dispatch|cron:' \
  "$HOME"/Moltnook/.github/workflows/*.yml 2>/dev/null | head -40
echo "-- engine test files count --"
ls "$HOME/Moltnook/agents/repository-engine"/*.test.mjs 2>/dev/null | wc -l
echo "-- brain origin default (host only) --"
grep -oE 'https://[a-zA-Z0-9.-]+' "$HOME/Moltnook/agents/repository-engine/brain-origin.mjs" 2>/dev/null | head -5
echo "===== ENGINE HOWTO COMPLETE ====="
} | tee "$HOME/BubblesOS/logs/engine_howto.txt"
