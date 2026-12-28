#!/usr/bin/env python3
"""Script 336: restore missing Bubbles source from verified GitHub manifests."""
import base64
import hashlib
import json
import os
from pathlib import Path, PurePosixPath
import re
import subprocess
import tempfile
import time

REPO="www-infinity4/awesome-free-ai-apis"
BRANCH="bubbles-termux-recovery"
DEST="infrastructure/bubbles-termux/phone-source"

def api(path):
    result=subprocess.run(["gh","api","repos/"+REPO+"/"+path],
                          capture_output=True,text=True,check=True,timeout=90)
    return json.loads(result.stdout)

def get_file(path,ref):
    data=api("contents/"+path+"?ref="+ref)
    if data.get("type")!="file" or data.get("encoding")!="base64":
        raise RuntimeError("Unexpected GitHub file response: "+path)
    return base64.b64decode(data["content"])

def safe_name(name):
    p=PurePosixPath(name)
    return (not p.is_absolute() and len(p.parts) in (1,2)
            and all(re.fullmatch(r"[A-Za-z0-9_][A-Za-z0-9_.-]*",x) for x in p.parts)
            and (len(p.parts)==1 or p.parts[0]=="guido") and p.suffix==".py")

def main():
    os.umask(0o077)
    root=Path.home()/"omni-index-lab"
    if root.is_symlink():
        raise SystemExit("Unsafe source root")
    root.mkdir(exist_ok=True)
    ref=api("git/ref/heads/"+BRANCH)["object"]["sha"]
    if not re.fullmatch(r"[a-f0-9]{40}",ref):
        raise RuntimeError("Invalid GitHub commit")
    paths=[DEST+"/manifest.json"]
    manifests=api("contents/"+DEST+"/earlier-manifests?ref="+ref)
    for entry in manifests:
        if entry.get("type")=="file" and re.fullmatch(r"[0-9]+\.json",entry["name"]):
            paths.append(DEST+"/earlier-manifests/"+entry["name"])
    expected={}
    for path in paths:
        manifest=json.loads(get_file(path,ref))
        for name,meta in manifest.items():
            if not safe_name(name) or not re.fullmatch(r"[a-f0-9]{64}",meta["sha256"]):
                raise RuntimeError("Invalid manifest entry: "+name)
            if not isinstance(meta["bytes"],int) or not 0<meta["bytes"]<=1000000:
                raise RuntimeError("Invalid source size")
            if name in expected and expected[name]!=meta:
                raise RuntimeError("Conflicting manifests: "+name)
            expected[name]=meta
    if not expected:
        raise RuntimeError("Empty archive")
    backup=Path.home()/".bubbles-recovery"/("restore-"+str(time.time_ns()))
    backup.mkdir(parents=True)
    staged={}
    report={}
    for name,meta in sorted(expected.items()):
        target=root/name
        if target.is_symlink() or target.parent.is_symlink():
            report[name]="unsafe_path_not_modified"
            continue
        if target.exists():
            if not target.is_file():
                report[name]="nonfile_not_modified"
            else:
                digest=hashlib.sha256(target.read_bytes()).hexdigest()
                report[name]="already_verified" if digest==meta["sha256"] else "local_version_preserved"
            print(report[name].upper(),name)
            continue
        raw=get_file(DEST+"/"+name,ref)
        if len(raw)!=meta["bytes"] or hashlib.sha256(raw).hexdigest()!=meta["sha256"]:
            raise RuntimeError("Archive checksum mismatch: "+name)
        compile(raw,name,"exec")
        out=backup/name
        out.parent.mkdir(parents=True,exist_ok=True)
        out.write_bytes(raw)
        staged[name]=out
    # All missing modules have been verified before any source is installed.
    for name,out in staged.items():
        target=root/name
        target.parent.mkdir(parents=True,exist_ok=True)
        if target.parent.is_symlink():
            report[name]="unsafe_path_not_modified"
            continue
        try:
            with target.open("xb") as f:
                f.write(out.read_bytes())
        except FileExistsError:
            report[name]="concurrent_local_version_preserved"
            continue
        if hashlib.sha256(target.read_bytes()).hexdigest()!=expected[name]["sha256"]:
            raise RuntimeError("Installed checksum mismatch: "+name)
        report[name]="restored_verified"
        print("RESTORED",name)
    receipt={"commit":ref,"manifest_files":len(paths),"source_count":len(expected),"results":report}
    (backup/"receipt.json").write_text(json.dumps(receipt,indent=2)+"\n")
    from collections import Counter
    print("SOURCE ARCHIVE:",len(expected))
    print("RESULTS:",dict(Counter(report.values())))
    print("RECEIPT:",backup/"receipt.json")
    print("No existing source overwritten; no memory databases modified.")
    if any(v not in ("already_verified","restored_verified") for v in report.values()):
        raise SystemExit("Restore finished with preserved differences; see receipt.")
    print("RESTORE VERIFIED")

if __name__=="__main__":
    main()
