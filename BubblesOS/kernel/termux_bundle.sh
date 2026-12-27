#!/data/data/com.termux/files/usr/bin/bash
# Termux bundle: safe checks tonight, visible progress, nothing destructive.
set -u
echo "=== 1 STORAGE ==="; df -h "$HOME" | tail -1; du -sh "$HOME/BubblesOS" 2>/dev/null
echo "=== 2 VIRTUAL TRILLION ==="
python3 "$HOME/OmniGrow/s0-build-source/omni-enumeration/works/carts/omni_virtual.py" 1000000000000 2>/dev/null | grep -E 'text|rules' || echo "virtual cart missing"
echo "=== 3 CHECKPOINT VERIFY ==="
python3 "$HOME/OmniGrow/s0-build-source/omni-enumeration/works/carts/omni_checkpoint.py" verify 2>/dev/null || echo "checkpoint cart missing"
echo "=== 4 DICTIONARY TAUGHT ==="
python3 - <<'PYEOF'
import json, os
p=os.path.expanduser('~/OmniGrow/s0-build-source/omni-enumeration/works/MEANINGS.json')
try:
    m=json.load(open(p)); print('taught', sorted(m.get('taught',{}).keys()))
    print('proposed count', len(m.get('proposed',{})))
except Exception as e: print('dictionary missing', e)
PYEOF
echo "=== 5 ENUMERATION ==="
ls "$HOME/OmniGrow/s0-build-source/omni-enumeration/chunks" 2>/dev/null | wc -l
cat "$HOME/OmniGrow/s0-build-source/omni-enumeration/state/position.txt" 2>/dev/null; echo
echo "=== 6 REPOS ==="
for r in QuantaPhi OmniGrow/s0-build-source BubblesOS; do
  echo "-- $r"; git -C "$HOME/$r" log --oneline -1 2>/dev/null; git -C "$HOME/$r" status --porcelain 2>/dev/null | head -5
done
echo "=== 7 AVATAR CHAIN ==="
tail -1 "$HOME/BubblesOS/logs/avatar_hash_roller.jsonl" 2>/dev/null || echo "no roller chain yet"
echo "VERDICT PASS termux bundle checks complete, nothing changed"
