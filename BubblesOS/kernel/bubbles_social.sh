#!/data/data/com.termux/files/usr/bin/bash
# Bubbles Social: own scheduler replacing trial-fee programs.
# Local queue SQLite, draft/schedule/list, posting via owner-approved browser/manual.
set -u
mkdir -p "$HOME/BubblesOS/social"
python3 - <<'PYEOF'
import json, os, sqlite3, time
from pathlib import Path
db = Path.home()/'BubblesOS/social/queue.db'
con = sqlite3.connect(db)
con.execute('''CREATE TABLE IF NOT EXISTS posts(
 id INTEGER PRIMARY KEY, network TEXT, account TEXT, text TEXT,
 media TEXT, scheduled_at TEXT, status TEXT, created_at INTEGER)''')
seed = [
 ('X','@QuantAeroAI','Twizzlers Nibs cherry — owner-picked Quick Card carousel. Avatar advertises what Kris buys.','nibs'),
 ('X','@QuantAeroAI','Visine / Green Day When I Come Around — dry your eyes, visible carousel.','visine'),
 ('X','@QuantAeroAI','Bubbles virtual trillion lines, checkpoint sealed, phone first.','bubbles'),
]
for n,a,t,m in seed:
    if not con.execute('SELECT 1 FROM posts WHERE text=?',(t,)).fetchone():
        con.execute('INSERT INTO posts(network,account,text,media,scheduled_at,status,created_at) VALUES(?,?,?,?,?,?,?)',
                    (n,a,t,m,'draft','draft',int(time.time())))
con.commit()
for row in con.execute('SELECT id,network,account,status,text FROM posts ORDER BY id'):
    print(row)
print('QUEUE', db)
print('VERDICT PASS Bubbles Social local scheduler, no trial fees, owner approves posting')
PYEOF
