"""Build one deterministic Omni routing/index patch. Python 3.11+, standard library."""
import argparse
import datetime
import hashlib
import json
import os
from pathlib import Path
import re
import subprocess
import tempfile
import tomllib

ROOT = Path(__file__).resolve().parents[2]
OUTPUT = ROOT / "omni/index.json"
TASKS = {"build": "chat", "repair": "chat", "research": "chat", "image": "image",
         "video": "video", "speech": "speech", "transcription": "transcription"}
WEIGHTS = {"type": 45, "specialist": 30, "context": 15, "renewable": 10}
SPECIAL = {"build": r"cod(e|ing|er)|devstral", "repair": r"cod(e|ing|er)|devstral",
           "research": r"reason|research|think"}

def require(ok, why):
    if not ok:
        raise ValueError(why)

def load(path):
    return json.loads(path.read_text(encoding="utf8"))

def rank(task, models, providers):
    result = []
    for m in models:
        if m["type"] != TASKS[task]:
            continue
        provider = providers[m["provider"]]
        context = max(0, int(m.get("context") or 0))
        specialist = re.search(SPECIAL.get(task, r"(?!)"), m["name"]+" "+m["id"], re.I)
        points = dict(type=WEIGHTS["type"], specialist=WEIGHTS["specialist"] if specialist else 0,
                      context=min(WEIGHTS["context"], context * WEIGHTS["context"] // 128000),
                      renewable=WEIGHTS["renewable"] if provider.get("tier") in
                      ("permanent", "renewable") or m["provider"].startswith("local-") else 0)
        result.append(dict(provider=m["provider"], model=m["id"], name=m["name"],
                           points=points, score=sum(points.values())))
    return sorted(result, key=lambda r: (-r["score"], r["provider"], r["model"]))

def worker_check(folder):
    cfg = tomllib.loads((folder / "wrangler.toml").read_text())
    require(cfg["name"] == "bubbles-tools", "unexpected Worker")
    datetime.date.fromisoformat(cfg["compatibility_date"])
    require(cfg["main"] == "worker.mjs" and (folder/"worker.mjs").is_file()
            and not (folder/"worker.mjs").is_symlink(), "missing or unsafe Worker entry")
    return dict(worker=cfg["name"], entry=cfg["main"], date=cfg["compatibility_date"],
                status="manifest and entry present; deployment untested")

def index():
    paths = subprocess.check_output(["git","ls-files","-z"],cwd=ROOT).decode().split("\0")
    entries = {}
    for name in sorted(filter(None, paths)):
        path = ROOT/name
        if name == "omni/index.json" or path.is_symlink() or not path.is_file():
            continue
        entries[name] = hashlib.sha256(path.read_bytes()).hexdigest()
    return entries

def assemble(phi):
    print("Orange | indexing tracked inputs", flush=True)
    files = index()
    providers = {}
    for name in ["providers","local-tools"]:
        for p in load(ROOT / ("data/"+name+".json")):
            require(p["id"] not in providers, "duplicate provider")
            providers[p["id"]] = p
    models = load(ROOT/"data/models.json")
    require(all(m["provider"] in providers for m in models), "unresolved provider")
    routes = {t: rank(t,models,providers)[:3] for t in TASKS}
    require(all(routes.values()), "empty routing category")
    print("Blue |",len(models),"models; repair candidate",routes["repair"][0]["model"])
    skills = {s["id"]:s["label"] for s in load(phi/"bubbles-skill-catalog.json")["localCapabilities"]}
    workers = worker_check(phi/"workers/bubbles-tools")
    print("Green | linking GitHub build checks and Cloudflare configuration checks")
    bindings = [
        dict(skill=skills["bubbles:github-projects"], task="build",
             adapter="git tracked-file index and repository checks", files=len(files)),
        dict(skill=skills["bubbles:cloudflare-projects"], task="repair",
             adapter="read-only Worker preflight", result=workers)]
    revision = subprocess.check_output(["git","rev-parse","HEAD"],cwd=phi,text=True).strip()
    return dict(schema=1, quantaphi=revision, bindings=bindings, weights=WEIGHTS,
                routes=routes, models=len(models), providers=len(providers), files=files)

def publish(data, path=OUTPUT):
    raw = (json.dumps(data,sort_keys=True,indent=2,ensure_ascii=False)+"\n").encode()
    require(not path.is_symlink() and not path.parent.is_symlink(), "unsafe output")
    if path.exists() and path.read_bytes()==raw:
        print("Yellow | unchanged")
        return False
    path.parent.mkdir(exist_ok=True)
    with tempfile.NamedTemporaryFile(dir=path.parent,delete=False) as f:
        f.write(raw)
    tmp = Path(f.name)
    try:
        require(load(tmp)==data, "round-trip failed")
        tmp.chmod(0o644)
        os.replace(tmp,path)
    finally:
        tmp.unlink(missing_ok=True)
    print("Yellow | generated index rebuilt")
    return True

if __name__ == "__main__":
    parser=argparse.ArgumentParser()
    parser.add_argument("phi",type=Path,help="QuantaPhi checkout")
    parser.add_argument("--check", action="store_true")
    args=parser.parse_args()
    candidate=assemble(args.phi.resolve())
    if args.check:
        require(load(OUTPUT)==candidate,"stale generated index")
    else:
        publish(candidate)
