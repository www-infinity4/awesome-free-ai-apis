#!/data/data/com.termux/files/usr/bin/bash
set -u
BUBBLES_HOME="${BUBBLES_HOME:-$HOME/BubblesOS}"
mkdir -p "$BUBBLES_HOME"/{kernel,journal,memory,brain,api,repos,storage,backups,imports,logs}
cd "$BUBBLES_HOME" || exit 1
{
echo "===== BUBBLES OS BOOTSTRAP ====="
date
echo "home: $BUBBLES_HOME"
echo "===== INVENTORY CHECK ====="
if [ -f logs/inventory.txt ]; then
  wc -l logs/inventory.txt
  sha256sum logs/inventory.txt 2>/dev/null || shasum -a 256 logs/inventory.txt
else
  echo "logs/inventory.txt MISSING - run inventory first"
fi
echo "===== TERMUX / DEVICE ====="
command -v termux-info >/dev/null && termux-info 2>/dev/null | head -40
command -v termux-battery-status >/dev/null && termux-battery-status 2>/dev/null
echo "shared storage:"; ls -ld "$HOME/storage" 2>/dev/null || echo "not set up"
echo "===== LISTENING PORTS ====="
ss -tln 2>/dev/null || netstat -tln 2>/dev/null || echo "ss/netstat unavailable"
echo "===== HOME TOP LEVEL ====="
ls -la "$HOME" | head -60
echo "===== CONFIG ====="
if [ ! -f kernel/config.json ]; then
cat > kernel/config.json <<'JSON'
{
  "system": "BubblesOS",
  "kernel": "phone-termux",
  "journal": "hash-chained-sqlite",
  "services": {
    "cloudflare": "disconnect-after-migration",
    "github": "disconnect-after-migration",
    "ionos": "disconnect-after-migration"
  },
  "gates": {"import": "purple", "export": "orange", "direct": "green"},
  "secrets_in_config": false
}
JSON
echo "kernel/config.json created"
else
echo "kernel/config.json already exists, kept"
fi
cat kernel/config.json
echo "===== LOCAL GIT (no GitHub) ====="
if command -v git >/dev/null; then
  [ -d .git ] || git init -q
  if [ ! -f .gitignore ]; then
    printf 'logs/\nbackups/\nstorage/\nimports/\n*.db\n*.sqlite\n*.sqlite3\n' > .gitignore
  fi
  git status --short | head -40
else
  echo "git unavailable"
fi
echo "===== JOURNAL DATABASE ====="
PY="$(command -v python3 || command -v python || true)"
if [ -n "$PY" ]; then
BUBBLES_HOME="$BUBBLES_HOME" "$PY" <<'PYEOF'
import hashlib, json, os, sqlite3, time
home = os.environ["BUBBLES_HOME"]
db_path = os.path.join(home, "memory", "bubbles.db")
db = sqlite3.connect(db_path)
db.executescript("""
CREATE TABLE IF NOT EXISTS journal(
  seq INTEGER PRIMARY KEY, ts REAL, kind TEXT,
  payload_json TEXT, prev_hash TEXT, hash TEXT);
CREATE TABLE IF NOT EXISTS tickets(
  id INTEGER PRIMARY KEY, ts REAL, title TEXT, status TEXT, payload_json TEXT);
CREATE TABLE IF NOT EXISTS kv(key TEXT PRIMARY KEY, value TEXT);
""")
row = db.execute("SELECT hash FROM journal ORDER BY seq DESC LIMIT 1").fetchone()
if row is None:
    payload = {"event": "genesis", "system": "BubblesOS",
               "direction": "phone-termux kernel and journal"}
    body = {"seq": 0, "kind": "genesis", "payload": payload, "prev": "0" * 64}
    digest = hashlib.sha256(json.dumps(body, sort_keys=True).encode()).hexdigest()
    db.execute("INSERT INTO journal VALUES(?,?,?,?,?,?)",
               (0, time.time(), "genesis", json.dumps(payload, sort_keys=True),
                "0" * 64, digest))
    print("genesis journal entry created")
else:
    print("journal already exists, kept")
db.commit()
count, head = db.execute(
    "SELECT COUNT(*), (SELECT hash FROM journal ORDER BY seq DESC LIMIT 1) "
    "FROM journal").fetchone()
print("journal entries:", count)
print("journal head:", head)
print("database:", db_path)
db.close()
PYEOF
else
echo "python unavailable - journal database not created"
fi
echo "===== TREE ====="
find "$BUBBLES_HOME" -maxdepth 2 | sort
echo "===== BOOTSTRAP COMPLETE ====="
} | tee "$BUBBLES_HOME/logs/bootstrap.txt"
