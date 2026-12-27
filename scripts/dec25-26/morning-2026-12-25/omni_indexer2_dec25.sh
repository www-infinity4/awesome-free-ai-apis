#!/usr/bin/env bash
set -u
echo "=== OMNI INDEXER2 DEC25 $(date) ==="
mkdir -p "$HOME/BubblesOS/omni-indexer"
python3 - <<'PY'
import sqlite3,os
p=os.path.expanduser("~/BubblesOS/omni-indexer/index.db")
c=sqlite3.connect(p); c.execute("create table if not exists items(id integer primary key, exact text, explain text)")
rows=[("c*ode","* touches everything"),("43","43 fights meth"),("411","411 information"),("999","UNASSIGNED")]
c.executemany("insert into items(exact,explain) values(?,?)",rows); c.commit()
for r in c.execute("select exact,explain from items order by id desc limit 4"): print(r)
print("count",c.execute("select count(*) from items").fetchone()[0])
PY
echo "VERDICT INSPECT-DONE omni indexer2 - paste whole output"
