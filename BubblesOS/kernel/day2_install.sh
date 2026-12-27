#!/data/data/com.termux/files/usr/bin/bash
# Script 96: extract GPT Day2, run tests on phone.
set -u
{
echo "===== DAY1 INSTALL ====="
date
mkdir -p "$HOME/BubblesOS/day2-code"
cd "$HOME/BubblesOS/day2-code"
python3 - <<'PYEOF'
from pathlib import Path
import hashlib, re
docs=list((Path.home()/'storage/downloads').glob('Bubbles-Day-2*.md'))
doc=max(docs,key=lambda p:p.stat().st_mtime).read_text()
manifest=dict(re.findall(r'^([a-f0-9]{64})  ([a-z_]+\.py)$',doc,re.M))
parts=re.findall(r'^### ([a-z_]+\.py)\n\n```python\n(.*?)^```$',doc,re.M|re.S)
for name,body in parts:
    d=hashlib.sha256(body.encode()).hexdigest()
    assert manifest.get(d)==name, name
    Path(name).write_text(body); print('extracted',name,'seal-ok')
PYEOF
python3 -m unittest test_mouth test_genesis 2>&1 | tail -4
df -h "$HOME" | tail -1
echo "===== DAY1 INSTALL COMPLETE ====="
} | tee "$HOME/BubblesOS/logs/day2_install.txt"
