#!/usr/bin/env python3
"""Script 335: recover earlier known Bubbles source, without importing it."""
import argparse
import base64
import hashlib
import json
import os
from pathlib import Path
import re
import subprocess
import time

REPO="www-infinity4/awesome-free-ai-apis"
BRANCH="bubbles-termux-recovery"
DEST="infrastructure/bubbles-termux/phone-source"
FILES=tuple("""
worker.py meta_worker.py watcher.py containment.py contextual.py relevance.py
unified.py adaptive.py awaken_experiment.py awaken_encoder.py awaken_indexxer.py
awaken_search.py logic.py expand_knowledge.py purpose.py purpose_v2.py
intake_v3.py reason_indexxer.py hypothesis.py discover_purpose.py bubbles_brain.py
semantic.py omni_lab.py recursive_memory.py intelligent_retrieval.py
experimental_brain.py proof_engine.py reasoning_exam.py computational_brain.py
comprehension.py comprehension_memory.py adaptive_intent.py learning_interface.py
associative_memory.py atomic_memory.py intelligence_memory.py intelligence_migration.py
unified_indexxer.py purpose_indexxer.py bubbles_unified.py unified_intake.py
document_extractor.py document_recall.py natural_recall.py unified_learning.py
conversation_intent.py reading_intake.py reading_explorer.py deep_vocabulary.py
independent_explorer.py exploration_engine.py resonance_recall.py
contextual_resonance.py statement_intelligence.py semantic_differentiation.py
semantic_learning.py knowledge_awareness.py language_registry.py
language_lab.py language_router.py multilingual_bridge.py brain_memory_reader.py
brain_material_indexxer.py material_recombiner.py material_differentiation.py
source_intelligence.py guido/guido_builder.py
""".split())

SENSITIVE=re.compile(
    r"-----BEGIN [A-Z ]*PRIVATE KEY-----|gh[pousr]_[A-Za-z0-9]{20,}|"
    r"github_pat_[A-Za-z0-9_]{20,}|sk-[A-Za-z0-9_-]{20,}|"
    r"AKIA[A-Z0-9]{16}|AIza[A-Za-z0-9_-]{30,}|"
    r"""(?i:(?:password|api_key|access_token|secret|authorization)\s*=\s*["'][^"'\n]{8,}["'])|"""
    r"(?i:[A-Z0-9._%+-]+@[A-Z0-9.-]+\.[A-Z]{2,})"
)

def api(method,path,body=None):
    argv=["gh","api","--method",method,"repos/"+REPO+"/"+path]
    if body is not None:
        argv+=["--input","-"]
    r=subprocess.run(argv,input=json.dumps(body) if body is not None else None,
                     text=True,capture_output=True,check=True,timeout=120)
    return json.loads(r.stdout)

def main():
    p=argparse.ArgumentParser()
    p.add_argument("--publish",action="store_true",
                   help="Publish only after reviewing the allowlisted source for private information")
    args=p.parse_args()
    os.umask(0o077)
    root=(Path.home()/"omni-index-lab").resolve()
    backup=Path.home()/".bubbles-recovery"/("earlier-source-"+str(time.time_ns()))
    backup.mkdir(parents=True)
    missing=[]
    blocked=[]
    candidates={}
    receipts={}
    for name in FILES:
        f=root/name
        if not f.is_file() or f.is_symlink() or not f.resolve().is_relative_to(root):
            missing.append(name)
            continue
        if f.stat().st_size>1000000:
            blocked.append({"file":name,"reason":"oversized; left untouched"})
            continue
        raw=f.read_bytes()
        target=backup/name
        target.parent.mkdir(parents=True,exist_ok=True)
        target.write_bytes(raw)
        try:
            source=raw.decode("utf-8")
            compile(source,name,"exec")
        except (UnicodeError,SyntaxError):
            blocked.append({"file":name,"reason":"invalid source; local backup only"})
            continue
        if SENSITIVE.search(source):
            blocked.append({"file":name,"reason":"possible private data; local backup only"})
            continue
        candidates[name]=source
        receipts[name]={"sha256":hashlib.sha256(raw).hexdigest(),"bytes":len(raw)}
        print("READY",name)
    inventory=sorted(f.name for f in root.iterdir()
                     if f.is_file() and not f.is_symlink() and f.suffix in {".py",".sh",".mjs",".java"})
    report={"candidates":receipts,"missing":missing,"blocked":blocked,
            "local_source_inventory":inventory}
    (backup/"local-report.json").write_text(json.dumps(report,indent=2)+"\n")
    print("ALLOWLIST:",len(FILES),"READY:",len(candidates),"MISSING:",len(missing),"BLOCKED:",len(blocked))
    print("LOCAL BACKUP:",backup)
    for name in missing:
        print("MISSING",name)
    for item in blocked:
        print("LOCAL ONLY",item["file"],item["reason"])
    if not args.publish:
        print("Review local source before rerunning with --publish. Nothing uploaded.")
        return
    if not candidates:
        raise SystemExit("No eligible files; nothing uploaded.")
    head=api("GET","git/ref/heads/"+BRANCH)["object"]["sha"]
    old_tree=api("GET","git/commits/"+head)["tree"]["sha"]
    entries=api("GET","git/trees/"+old_tree+"?recursive=1")
    if entries.get("truncated"):
        raise SystemExit("Repository tree truncated; refusing possible overwrite.")
    existing={x["path"] for x in entries["tree"]}
    changes=[]
    published={}
    for name,source in candidates.items():
        path=DEST+"/"+name
        if path in existing:
            obj=api("GET","contents/"+path+"?ref="+head)
            digest=hashlib.sha256(base64.b64decode(obj["content"])).hexdigest()
            if digest==receipts[name]["sha256"]:
                print("ALREADY VERIFIED",name)
            else:
                print("EXISTING DIFFERENT VERSION; LOCAL COPY PRESERVED",name)
            continue
        changes.append({"path":path,"mode":"100644","type":"blob","content":source})
        published[name]=receipts[name]
    if not changes:
        print("No new source files to publish.")
        return
    manifest=DEST+"/earlier-manifests/"+str(time.time_ns())+".json"
    changes.append({"path":manifest,"mode":"100644","type":"blob",
                    "content":json.dumps(published,indent=2)+"\n"})
    tree=api("POST","git/trees",{"base_tree":old_tree,"tree":changes})["sha"]
    commit=api("POST","git/commits",{"message":"Recover earlier Bubbles Termux source modules",
               "tree":tree,"parents":[head]})["sha"]
    api("PATCH","git/refs/heads/"+BRANCH,{"sha":commit,"force":False})
    for name,meta in published.items():
        obj=api("GET","contents/"+DEST+"/"+name+"?ref="+commit)
        if hashlib.sha256(base64.b64decode(obj["content"])).hexdigest()!=meta["sha256"]:
            raise SystemExit("Readback mismatch: "+name)
        print("GITHUB VERIFIED",name)
    (backup/"github-commit.txt").write_text(commit+"\n")
    print("PUBLISHED",len(published),"ADDITIONAL SOURCE FILES")
    print("COMMIT",commit)

if __name__=="__main__":
    main()
