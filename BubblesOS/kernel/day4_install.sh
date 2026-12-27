#!/data/data/com.termux/files/usr/bin/bash
# Script 100: extract GPT Day4, run 94 tests + widget checks on phone.
set -u
{
echo "===== DAY4 INSTALL ====="
date
mkdir -p "$HOME/BubblesOS/day4-code"
cd "$HOME/BubblesOS/day4-code"
python3 - <<'PYEOF'
from pathlib import Path
import hashlib, re
docs=list((Path.home()/'storage/downloads').glob('Bubbles-Day-4*.md'))
doc=max(docs,key=lambda p:p.stat().st_mtime).read_text()
manifest=dict(re.findall(r'^([a-f0-9]{64})  ([a-z_]+\.(?:py|html|js))$',doc,re.M))
parts=re.findall(r'^### ([a-z_]+\.(?:py|html|js))\n\n```(?:python|html|javascript)\n(.*?)^```$',doc,re.M|re.S)
for name,body in parts:
    d=hashlib.sha256(body.encode()).hexdigest()
    assert manifest.get(d)==name, name
    Path(name).write_text(body); print('extracted',name,'seal-ok')
PYEOF
python3 -m unittest test_mouth test_genesis test_tools test_brain 2>&1 | tail -4
node widget_check.js 2>&1 | tail -3
df -h "$HOME" | tail -1
echo "===== DAY4 INSTALL COMPLETE ====="
} | tee "$HOME/BubblesOS/logs/day4_install.txt"
