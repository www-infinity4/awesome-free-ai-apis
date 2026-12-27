#!/data/data/com.termux/files/usr/bin/bash
# Script 87: extract Session4, run tests on phone, staging import attempt.
set -u
{
echo "===== SESSION4 INSTALL ====="
date
mkdir -p "$HOME/BubblesOS/session4-code"
cd "$HOME/BubblesOS/session4-code"
python3 - <<'PYEOF'
from pathlib import Path
import hashlib, re
docs = list((Path.home()/'storage/downloads').glob('BubblesOS_Session4*.md'))
doc = max(docs, key=lambda p: p.stat().st_mtime).read_text()
seals = dict(re.findall(r'^\| `([\w.]+)` \| `([a-f0-9]{64})` \|$', doc, re.M))
blocks = re.findall(r'^### File · ([\w.]+)\n\n```\w+\n(.*?)^```$', doc, re.M|re.S)
print('seals', len(seals), 'blocks', len(blocks))
for name, body in blocks:
    assert hashlib.sha256(body.encode()).hexdigest() == seals[name], name
    Path(name).write_text(body)
    print('extracted', name)
PYEOF
python3 -m unittest 2>&1 | tail -5
echo "===== SESSION4 INSTALL COMPLETE ====="
} | tee "$HOME/BubblesOS/logs/session4_install.txt"
