#!/data/data/com.termux/files/usr/bin/bash
# Script 14: read builder state files. READ-ONLY.
set -u
{
echo "===== BUILDER READ ====="
date
for f in "$HOME/.omni-builder/status.json" "$HOME/.omni-builder/checkpoint.json" "$HOME/.omni-builder/checks.json"; do
  echo "### $f"; cat "$f" 2>/dev/null; echo
done
echo "### queue.json (keys and counts only)"
python3 - <<'PYEOF'
import json, os
p = os.path.expanduser('~/.omni-builder/queue.json')
try:
    data = json.load(open(p))
    print(type(data).__name__, list(data)[:10] if isinstance(data, dict) else len(data))
    print(json.dumps(data, indent=1)[:2000])
except Exception as e:
    print('unreadable:', e)
PYEOF
echo "### bubbles-builder README"
cat "$HOME/Omni-Traffic-Recovery/scripts/bubbles-builder/README.md" 2>/dev/null
echo "### bubbles-builder build.sh"
cat "$HOME/Omni-Traffic-Recovery/scripts/bubbles-builder/build.sh" 2>/dev/null
echo "===== BUILDER READ COMPLETE ====="
} | tee "$HOME/BubblesOS/logs/builder_read.txt"
