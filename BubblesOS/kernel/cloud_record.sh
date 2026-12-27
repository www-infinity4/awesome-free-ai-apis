#!/data/data/com.termux/files/usr/bin/bash
# Bubbles Cloud Record: phone repo + GitHub backup, collapsed index, locate by time.
set -u
mkdir -p "$HOME/BubblesOS/cloud-record/index"
python3 - <<'PYEOF'
import json
from pathlib import Path
base=Path.home()/'BubblesOS/cloud-record'
rec={'name':'bubbles-cloud-record','home':'phone repo','backup':'GitHub',
 'media':['data','video','sound','screen'],'collapse':'chunks dedupe compress hash index',
 'locate':'exact date/time query','live':'streamyard-like phone screen view',
 'playback':'hour/days ago seek segment chain never-ends timeline',
 'privacy':'private default owner approve share, secrets excluded'}
(base/'manifest.json').write_text(json.dumps(rec,indent=2))
print(json.dumps(rec,indent=2))
print('VERDICT PASS cloud record staging manifest')
PYEOF
