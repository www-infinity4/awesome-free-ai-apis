#!/usr/bin/env python3
"""Read-only Termux monitor. Python standard library and authenticated GitHub CLI."""
import argparse
import collections
import concurrent.futures
import json
import os
from pathlib import Path
import re
import select
import shutil
import sqlite3
import subprocess
import sys
import termios
import time
import tty
import unicodedata

REPO = "www-infinity4/awesome-free-ai-apis"
DB = Path.home() / "OmniGrow/current/body.db"
COLORS = dict(orange=215, blue=81, pink=212, purple=141, green=84, yellow=221,
              red=203, dim=247, white=255)
VIEWS = ["files", "models", "builds", "local", "delta"]


def fit(value, width):
    out, size = [], 0
    for c in str(value):
        if not c.isprintable() or unicodedata.combining(c):
            c = " "
        size += 2 if unicodedata.east_asian_width(c) in "WF" else 1
        if size > width:
            break
        out.append(c)
    return "".join(out)


def github(path):
    result = subprocess.run(["gh", "api", "repos/" + REPO + "/" + path,
                             "-H", "Accept: application/vnd.github.raw+json" if path.startswith("contents/")
                             else "Accept: application/vnd.github+json"],
                            stdout=subprocess.PIPE, stderr=subprocess.PIPE, timeout=15,
                            env={**os.environ, "GH_PROMPT_DISABLED": "1"})
    if result.returncode:
        err = result.stderr.decode(errors="replace").lower()
        if "rate limit" in err or "429" in err:
            raise RuntimeError("rate limit")
        if "auth" in err or "401" in err:
            raise RuntimeError("check gh auth status")
        raise RuntimeError("GitHub unavailable")
    return json.loads(result.stdout)


def remote(kind, sha):
    if kind == "commits":
        data = github("commits?sha=main&per_page=6")
        return [(c["sha"], c["commit"]["message"].split("\n")[0]) for c in data]
    if kind == "runs":
        data = github("actions/runs?branch=main&per_page=12")
        return [(r["name"], r["head_sha"][:8], r["conclusion"] or r["status"],
                 r["run_number"]) for r in data["workflow_runs"]]
    if not re.fullmatch("[0-9a-f]{40}", sha):
        raise ValueError("invalid head")
    data = github("contents/omni/index.json?ref=" + sha)
    if data.get("schema") != 1 or not isinstance(data["files"], dict):
        raise ValueError("unexpected index")
    picks = [(task, m["score"], m["provider"], m["model"])
             for task, ranked in data["routes"].items() for m in ranked[:1]]
    return sha, data["files"], picks, data["models"], data["providers"], data


def local(path):
    db = sqlite3.connect(path.resolve().as_uri() + "?mode=ro", uri=True, timeout=.2)
    try:
        rows = db.execute("select kind,label from parts order by kind,label").fetchall()
        joins = db.execute("select count(*) from links").fetchone()[0]
        pairs = db.execute("select count(*) from suggestions").fetchone()[0]
        return rows, joins, pairs
    finally:
        db.close()


def changes(before, after):
    if before is None:
        return []
    return [("+" if f not in before else "-" if f not in after else "~", f)
            for f in sorted(before.keys() | after.keys()) if before.get(f) != after.get(f)]


# Only these fixed templates supply code. GitHub records enter as JSON literals.
PROGRAMS = {
    "route.py": ("routes", """task = ' '.join(sys.argv[1:]).lower() or 'build'
if task not in data:
    sys.exit('Choose ' + ', '.join(data))
for row in data[task]:
    print(row['score'], row['provider'], row['model'], row['points'])
"""),
    "find.py": ("files", """query = ' '.join(sys.argv[1:]).casefold()
for path, digest in data.items():
    if query in path.casefold():
        print(digest[:10], path)
"""),
    "ticket.py": ("plan", """task = sys.argv[1].lower() if len(sys.argv)>1 else 'repair'
if task not in data['routes']:
    sys.exit('Choose ' + ', '.join(data['routes']))
terms = {t.lower() for t in sys.argv[2:] if t.strip()}
files = [(sum(t in path.lower() for t in terms), path) for path in data['files']]
matches = [path for score,path in sorted(files,key=lambda pair:(-pair[0],pair[1])) if score][:8]
print(json.dumps(dict(task=task,terms=sorted(terms),sources=matches,
    checks=[b for b in data['bindings'] if b['task']==task],
    candidates=data['routes'][task],status='review' if matches else 'needs source'),
    indent=2,ensure_ascii=True))
""")
}


def make_kit(index, folder):
    import hashlib
    import tempfile
    if not all(index.get(k) for k in ("files","routes","bindings")):
        raise ValueError("missing build inputs")
    plan = dict(files=sorted(index["files"]), routes=index["routes"], bindings=index["bindings"])
    payload = dict(files=index["files"], routes=index["routes"], plan=plan)
    programs = {}
    for name, (key, body) in PROGRAMS.items():
        raw = json.dumps(payload[key], sort_keys=True, ensure_ascii=True, separators=(",",":"))
        source = ("# Generated Omni tool. Edit the template in watch.py instead.\n"
                  "import json, sys\ndata = json.loads(" + repr(raw) + ")\n" + body)
        compile(source, name, "exec")
        programs[name] = source.encode()
    tag = hashlib.sha256(b"".join(programs.values())).hexdigest()[:16]
    folder.mkdir(mode=0o700,parents=True,exist_ok=True)
    current = folder/"current"
    dest = folder/("kit-"+tag)
    changed = [n for n,b in programs.items() if not (current/n).is_file() or (current/n).read_bytes()!=b]
    if not dest.exists():
        with tempfile.TemporaryDirectory(dir=folder) as td:
            stage=Path(td)/"ready"
            stage.mkdir()
            for n,b in programs.items():
                (stage/n).write_bytes(b)
            try:
                stage.rename(dest)
            except OSError:
                if not dest.is_dir():
                    raise
    if any((dest/n).is_symlink() or (dest/n).read_bytes()!=b for n,b in programs.items()):
        raise ValueError("local kit modified")
    if not current.is_symlink() or current.resolve()!=dest.resolve():
        with tempfile.TemporaryDirectory(dir=folder) as td:
            link = Path(td)/"active"
            link.symlink_to(dest.resolve(),target_is_directory=True)
            link.replace(current)
    return tag, changed


class Monitor:
    def __init__(self, interval):
        self.interval = interval
        self.commits, self.runs, self.files, self.picks, self.parts = [], [], [], [], []
        self.hashes, self.revision, self.db_key = None, "", None
        self.counts, self.totals = "Reading index", "No local build yet"
        self.events = collections.deque(maxlen=32)
        self.errors, self.last, self.failures = {}, {}, {}
        self.due = dict(commits=0, runs=0, index=0)
        self.pending = {}
        self.view, self.pos, self.speed = 0, 0, 4
        self.paused = False
        self.next_db = 0
        self.delta = []
        self.build_dir = None
        self.kit_status = ""

    def log(self, color, text):
        self.events.appendleft((color, time.strftime("%H:%M:%S ") + text))

    def accept(self, kind, result, now):
        self.errors.pop(kind, None)
        self.failures[kind] = 0
        self.last[kind] = now
        if kind == "commits":
            if not result:
                raise ValueError("empty main")
            if self.commits and self.commits[0][0] != result[0][0]:
                known = {s for s, _ in self.commits}
                for sha, msg in reversed(result):
                    if sha not in known:
                        self.log("blue", sha[:7] + " " + msg)
                if not self.failures.get("runs"):
                    self.due["runs"] = 0
            self.commits = result
            self.due[kind] = now + self.interval
        elif kind == "runs":
            busy = {"queued", "in_progress", "waiting", "pending", "requested"}
            previous = {(n, i): s for n, _, s, i in self.runs}
            for name, sha, status, number in reversed(result):
                if previous and previous.get((name, number)) != status:
                    self.log("green" if status == "success" else "yellow" if status in busy else "red",
                             f"{name} #{number} {status}")
            self.runs = result
            self.due[kind] = now + (self.interval if any(r[2] in busy for r in result) else max(15, self.interval))
        else:
            sha, files, picks, models, providers, *source = result
            if self.build_dir:
                tag, updated = make_kit(source[0], self.build_dir)
                self.kit_status = f"Kit {tag[:6]}  3 tools  {len(updated)} changed"
                for name in updated:
                    self.log("green", "Built " + name)
            delta = changes(self.hashes, files)
            if delta:
                self.delta = delta
                self.log("green", f"{len(delta)} indexed files changed")
                self.pos = 0
            elif self.hashes is None:
                self.log("green", "Index read at " + sha[:8])
            self.files = sorted(files.items())
            self.hashes, self.revision, self.picks = files, sha, picks
            self.counts = f"{len(files)} files  {models} models  {providers} providers"
            self.due[kind] = now

    def tick(self, pool, now, once=False):
        if now >= self.next_db:
            self.next_db = now + 1
            try:
                path = DB.resolve(strict=True)
                key = (path, path.stat().st_mtime_ns)
                if key != self.db_key:
                    rows, joins, pairs = local(path)
                    self.parts, self.db_key = rows, key
                    self.totals = f"{len(rows)} parts  {joins} links  {pairs} hints"
                    self.log("purple", "Local " + path.parent.name)
            except (OSError, sqlite3.Error):
                self.totals = "Local DB offline" + (" · cached" if self.parts else "")
                self.db_key = None
        for k, future in list(self.pending.items()):
            if future.done():
                del self.pending[k]
                try:
                    self.accept(k, future.result(), now)
                except Exception as exc:
                    reason = str(exc) if isinstance(exc, RuntimeError) else type(exc).__name__
                    self.failures[k] = self.failures.get(k, 0) + 1
                    wait = 300 if reason == "rate limit" else min(180, 5 * 2**min(self.failures[k], 6))
                    self.errors[k] = reason
                    self.due[k] = now + wait
        for k in self.due:
            if k in self.pending or now < self.due[k] or (once and (k in self.last or k in self.errors)):
                continue
            head = self.commits[0][0] if self.commits else ""
            if k == "index" and head in ("", self.revision):
                continue
            self.pending[k] = pool.submit(remote, k, head)

    def key(self, key):
        if key in "fmbld" and key:
            self.view, self.pos = "fmbld".index(key), 0
        elif key in ("j", "k"):
            self.paused = True
            self.pos = int(self.pos) + (1 if key == "j" else -1)
        elif key == " ":
            self.paused = not self.paused
        elif key in ("+", "-"):
            self.speed = min(20, max(1, self.speed + (1 if key == "+" else -1)))
        elif key == "r":
            for k in self.due:
                if not self.failures.get(k) and time.monotonic() - self.last.get(k, 0) >= 3:
                    self.due[k] = 0

    def lines(self, now, height):
        lines = []
        def put(color, text):
            lines.append((color, text))
        age = f"{int(now-self.last['commits'])}s ago" if self.commits else "connecting"
        put("orange", "S0 / OMNI     " + time.strftime("%H:%M:%S") + "    " + age)
        put("dim", "awesome-free-ai-apis / main")
        if self.commits:
            sha, title = self.commits[0]
            put("blue", sha[:8] + " " + title)
        for k, reason in self.errors.items():
            put("red", f"{k} {reason} · retry {max(0,int(self.due[k]-now))}s")
        for name in ("Omni Grow", "checks"):
            row = next((r for r in self.runs if r[0] == name), None)
            if row:
                _, sha, status, number = row
                color = "green" if status == "success" else "red" if status in ("failure","cancelled") else "yellow"
                put(color, f"{name} #{number}  {status}  {sha}")
        put("green", self.counts)
        if self.kit_status:
            put("green",self.kit_status)
        put("purple", "Phone  " + self.totals)
        if self.revision and self.commits and self.revision != self.commits[0][0]:
            put("yellow", "Index snapshot from " + self.revision[:8])
        if self.delta:
            put("pink", f"Last source changes  {len(self.delta)}")
            for sign, path in self.delta[:2]:
                put("white", sign+" "+path)
        put("orange", "EVENTS / observed this session")
        lines.extend(list(self.events)[:min(5,max(1,height//7))])
        view = VIEWS[self.view]
        items = [self.files,self.picks,self.runs,self.parts,self.delta][self.view]
        pos = int(self.pos) % len(items) if items else 0
        put("orange", f"BROWSE / {view}  " + ("paused" if self.paused else f"{self.speed}/s") +
            (f"  {pos+1}/{len(items)}" if items else ""))
        for i in range(min(len(items),max(0,height-len(lines)-3))):
            row = items[(pos+i)%len(items)]
            if view == "files":
                text = row[1][:7]+"  "+row[0]
            elif view == "models":
                text = f"{row[0]} {row[1]}pt {row[2]}/{row[3]}"
            elif view == "builds":
                text = f"{row[1]} {row[2]} {row[0]} #{row[3]}"
            else:
                text = row[0]+"  "+row[1]
            put("blue" if i==0 else "dim", text)
        return lines[:max(0,height-3)]+[("white","f files m picks b runs l DB d delta"),
                ("yellow","space hold j/k +/- speed r poll q quit")]


def main():
    parser=argparse.ArgumentParser()
    parser.add_argument("--interval", type=int, default=5)
    parser.add_argument("--once", action="store_true")
    parser.add_argument("--build", action="store_true", help="assemble offline tools under ~/OmniGrow/tools")
    parser.add_argument("--assemble",type=Path,help="build from repository index into a staging directory")
    parser.add_argument("--quanta-build",type=Path,help="run the existing QuantaPhi package build stage")
    parser.add_argument("--quanta-tools",type=Path,help="existing esbuild/prettier bin directory")
    parser.add_argument("--bubbles-review",action="store_true",help="request one Bubbles source review during QuantaPhi build")
    args=parser.parse_args()
    if args.quanta_build:
        if not args.quanta_tools:
            parser.error("--quanta-build requires --quanta-tools")
        command=[sys.executable,str(Path(__file__).with_name("quanta-build.py")),"--repo",str(args.quanta_build),"--tools",str(args.quanta_tools)]
        if args.bubbles_review:
            command.append("--bubbles-review")
        return subprocess.call(command)
    if args.assemble:
        index = json.loads((Path(__file__).resolve().parents[2]/"omni/index.json").read_text())
        print(make_kit(index,args.assemble))
        return 0
    if not shutil.which("gh"):
        sys.exit("Install the GitHub CLI with pkg install gh")
    monitor = Monitor(max(3,args.interval))
    if args.build:
        monitor.build_dir = Path.home()/"OmniGrow/tools"
    pool = concurrent.futures.ThreadPoolExecutor(max_workers=3)
    interactive = sys.stdin.isatty() and sys.stdout.isatty() and not args.once
    previous = time.monotonic()
    if interactive:
        saved = termios.tcgetattr(sys.stdin)
    try:
        if interactive:
            tty.setcbreak(sys.stdin.fileno())
            print("\033[?1049h\033[?25l",end="",flush=True)
        while True:
            now=time.monotonic()
            monitor.tick(pool,now,not interactive)
            if not interactive:
                if not monitor.pending:
                    for _, line in monitor.lines(now,26):
                        print(fit(line,100))
                    return int(bool(monitor.errors))
                time.sleep(.1)
                continue
            if not monitor.paused:
                monitor.pos += (now-previous)*monitor.speed
            previous = now
            width,height=shutil.get_terminal_size()
            frame = [f"\033[38;5;{COLORS[c]}m{fit(s,width-1)}\033[0m\033[K"
                     for c,s in monitor.lines(now,height)]
            print("\033[H"+"\r\n".join(frame)+"\033[J",end="",flush=True)
            if select.select([sys.stdin],[],[],.25)[0]:
                key=os.read(sys.stdin.fileno(),1).decode("ascii",errors="ignore")
                if key in ("q","Q"):
                    break
                monitor.key(key)
    except KeyboardInterrupt:
        pass
    finally:
        if interactive:
            termios.tcsetattr(sys.stdin,termios.TCSADRAIN,saved)
            print("\033[0m\033[?25h\033[?1049l",end="",flush=True)
        pool.shutdown(wait=False,cancel_futures=True)

if __name__=="__main__":
    sys.exit(main())
