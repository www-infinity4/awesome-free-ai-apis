#!/usr/bin/env bash
set -u
echo "=== PULL13 DEC25 $(date) ==="
cd "$HOME/QuantaPhi" && git pull --ff-only 2>&1 | tail -n 6; git log --oneline -2
node --test src/test/toy-api-brain-catalog.test.mjs src/test/awaken-indexer.test.mjs 2>&1 | tail -n 8
echo "VERDICT INSPECT-DONE pull13 - paste whole output"
