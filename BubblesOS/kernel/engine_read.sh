#!/data/data/com.termux/files/usr/bin/bash
# Script 16: read the repository engine. READ-ONLY, runs no jobs.
set -u
ENG="$HOME/Moltnook/agents/repository-engine"
{
echo "===== ENGINE READ ====="
date
ls -la "$ENG" 2>/dev/null | head -40
echo "-- runner.mjs first 60 lines --"
head -60 "$ENG/runner.mjs" 2>/dev/null
echo "-- usage / env names mentioned (names only) --"
grep -ohE 'process\.env\.[A-Z_]+' "$ENG"/*.mjs 2>/dev/null | sort -u
grep -nE 'usage|Usage|--help|argv' "$ENG/runner.mjs" 2>/dev/null | head -20
echo "-- node syntax check --"
node --check "$ENG/runner.mjs" && echo "runner.mjs syntax OK"
node --check "$ENG/color-core.mjs" && echo "color-core.mjs syntax OK"
echo "-- lease / state files --"
find "$HOME/Moltnook/agents" -maxdepth 3 \( -iname '*lease*' -o -iname '*state*' -o -iname '*queue*' \) 2>/dev/null | head -20
echo "===== ENGINE READ COMPLETE ====="
} | tee "$HOME/BubblesOS/logs/engine_read.txt"
