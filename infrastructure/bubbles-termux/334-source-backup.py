#!/usr/bin/env python3
"""Archive the nine tested Bubbles modules from Termux. No memory or credentials."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import re
import subprocess
import time

REPO = "www-infinity4/awesome-free-ai-apis"
BRANCH = "bubbles-termux-recovery"
DEST = "infrastructure/bubbles-termux/phone-source"
FILES = (
    "synthesis_engine.py", "synthesis_router.py", "component_runtime.py",
    "runtime_router.py", "compound_execution.py", "intent_execution.py",
    "bubbles_execution.py", "answer_constructor.py", "guido/guido_pq_bootstrap.py",
)
SECRET = re.compile(
    r"-----BEGIN [A-Z ]*PRIVATE KEY-----|gh[pousr]_[A-Za-z0-9]{20,}|"
    r"github_pat_[A-Za-z0-9_]{20,}|sk-[A-Za-z0-9_-]{20,}|"
    r"AKIA[A-Z0-9]{16}|AIza[A-Za-z0-9_-]{30,}|"
    r"""(?i:(?:password|api_key|access_token|secret|authorization)\s*=\s*["'][^"'\n]{12,}["'])"""
)

def api(method, path, body=None):
    args = ["gh", "api", "--method", method, "repos/"+REPO+"/"+path]
    if body is not None:
        args += ["--input", "-"]
    result = subprocess.run(args, input=json.dumps(body) if body is not None else None,
                            text=True, capture_output=True, check=True, timeout=90)
    return json.loads(result.stdout)

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--publish", action="store_true",
                        help="Publish the reviewed source allowlist to the public recovery branch")
    args = parser.parse_args()
    os.umask(0o077)
    root = (Path.home() / "omni-index-lab").resolve()
    backup = Path.home()/".bubbles-recovery"/("exact-source-"+str(time.time_ns()))
    backup.mkdir(parents=True)
    receipt = {}
    sources = {}
    blocked = []
    for name in FILES:
        p = root/name
        if p.is_symlink() or not p.is_file() or not p.resolve().is_relative_to(root):
            blocked.append(name+": missing or unsafe path")
            continue
        raw = p.read_bytes()
        out = backup/name
        out.parent.mkdir(parents=True,exist_ok=True)
        out.write_bytes(raw)
        receipt[name] = {"sha256":hashlib.sha256(raw).hexdigest(),"bytes":len(raw)}
        try:
            source = raw.decode("utf-8")
            compile(source,name,"exec")
        except (UnicodeError,SyntaxError):
            blocked.append(name+": invalid Python source")
            continue
        if len(raw)>250000 or SECRET.search(source):
            blocked.append(name+": size or possible credential; kept local")
            continue
        sources[name]=source
        print("BACKED UP",name,receipt[name]["sha256"][:16])
    manifest=backup/"receipt.json"
    manifest.write_text(json.dumps(receipt,indent=2)+"\n")
    print("LOCAL BACKUP:",backup)
    if blocked:
        for item in blocked:
            print("BLOCKED",item)
        raise SystemExit("Publication stopped; local copies preserved.")
    if not args.publish:
        print("Local backup complete. Review the files before using --publish.")
        return
    print("Public source-only backup. No databases, logs, or private memory.")
    head=api("GET","git/ref/heads/"+BRANCH)["object"]["sha"]
    tree=api("GET","git/commits/"+head)["tree"]["sha"]
    changes=[{"path":DEST+"/"+name,"mode":"100644","type":"blob","content":source}
             for name,source in sources.items()]
    changes.append({"path":DEST+"/manifest.json","mode":"100644","type":"blob",
                    "content":json.dumps(receipt,indent=2)+"\n"})
    new_tree=api("POST","git/trees",{"base_tree":tree,"tree":changes})["sha"]
    if new_tree==tree:
        print("Already backed up; no changes.")
        return
    commit=api("POST","git/commits",{"message":"Preserve exact tested Bubbles Termux source",
               "tree":new_tree,"parents":[head]})["sha"]
    api("PATCH","git/refs/heads/"+BRANCH,{"sha":commit,"force":False})
    current=api("GET","git/ref/heads/"+BRANCH)["object"]["sha"]
    if current!=commit:
        raise SystemExit("Branch changed after publication; verify commit manually.")
    import base64
    for name,expected in receipt.items():
        obj=api("GET","contents/"+DEST+"/"+name+"?ref="+commit)
        actual=hashlib.sha256(base64.b64decode(obj["content"])).hexdigest()
        if actual!=expected["sha256"]:
            raise SystemExit("Readback mismatch: "+name)
        print("GITHUB VERIFIED",name)
    (backup/"github-commit.txt").write_text(commit+"\n")
    print("PUBLISHED",len(sources),"source files")
    print("COMMIT",commit)

if __name__=="__main__":
    main()
