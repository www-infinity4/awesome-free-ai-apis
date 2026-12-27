import hashlib, json, os, threading, time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

HOME = os.path.expanduser("~")
JOURNAL = os.path.join(HOME, "BubblesOS", "hash", "chain.jsonl")
LOCK = threading.Lock()
state = {"counter": 0, "head": "0" * 64}

def roll(kind, incoming=""):
    with LOCK:
        state["counter"] += 1
        stamp = time.time_ns()
        raw = f"{state['head']}|{state['counter']}|{stamp}|{kind}|{incoming}"
        new_head = hashlib.sha256(raw.encode()).hexdigest()
        row = {"counter": state["counter"], "prev": state["head"],
               "head": new_head, "time_ns": stamp, "kind": kind}
        if incoming:
            row["incoming"] = incoming
        with open(JOURNAL, "a", encoding="utf-8") as f:
            f.write(json.dumps(row, separators=(",", ":")) + "\n")
            f.flush()
            os.fsync(f.fileno())
        state["head"] = new_head
        print(f"ROLL {state['counter']} {kind} head={new_head[:16]}...", flush=True)
        return dict(state)

def load_chain():
    if not os.path.exists(JOURNAL):
        return
    prev = "0" * 64
    count = 0
    with open(JOURNAL, encoding="utf-8") as f:
        for line in f:
            line = line.strip()
            if not line:
                continue
            row = json.loads(line)
            if row.get("prev") != prev:
                raise SystemExit("CHAIN BROKEN: a prev link does not match. Stopping, nothing overwritten.")
            prev = row["head"]
            count = int(row["counter"])
    state["counter"] = count
    state["head"] = prev
    print(f"RESUMED counter={count} head={prev[:16]}...", flush=True)

def verify_chain():
    prev = "0" * 64
    count = 0
    if os.path.exists(JOURNAL):
        with open(JOURNAL, encoding="utf-8") as f:
            for line in f:
                if not line.strip():
                    continue
                row = json.loads(line)
                if row.get("prev") != prev:
                    return {"ok": False, "counter": count, "head": prev}
                prev = row["head"]
                count = int(row["counter"])
    return {"ok": True, "counter": count, "head": prev}

def roller():
    while True:
        time.sleep(5)
        roll("tick")

class Handler(BaseHTTPRequestHandler):
    def send_json(self, obj):
        body = json.dumps(obj).encode()
        self.send_response(200)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def do_GET(self):
        if self.path == "/verify":
            self.send_json(verify_chain())
        else:
            with LOCK:
                snap = dict(state)
            self.send_json({"rolling": True, "every_seconds": 5, **snap})

    def do_POST(self):
        # Transfer: another Bubbles node sends its head; we chain it in,
        # so the transfer itself becomes part of this chain.
        try:
            length = int(self.headers.get("Content-Length") or 0)
            data = json.loads(self.rfile.read(length) or b"{}")
            incoming = str(data.get("head", "")).lower()
            if len(incoming) != 64 or any(c not in "0123456789abcdef" for c in incoming):
                self.send_json({"ok": False, "error": "send a 64-character hex head"})
                return
            snap = roll("transfer", incoming)
            self.send_json({"ok": True, **snap})
        except Exception as e:
            self.send_json({"ok": False, "error": str(e)})

    def log_message(self, *args):
        pass

load_chain()
threading.Thread(target=roller, daemon=True).start()
print("HASH SERVER PAGE-UP on this phone only, port 18792", flush=True)
print("It rolls by itself every 5 seconds. Ctrl-C stops it.", flush=True)
print("Second Termux window: curl -s http://127.0.0.1:18792/", flush=True)
try:
    ThreadingHTTPServer(("127.0.0.1", 18792), Handler).serve_forever()
except OSError as e:
    raise SystemExit(f"PORT BUSY OR BLOCKED: {e}. Old server may still be running.")
