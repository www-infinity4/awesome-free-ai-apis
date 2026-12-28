#!/usr/bin/env python3
"""Synthetic scale test for the Brain audit, never opens real Brain files."""
import argparse
import hashlib
import json
import shutil
import sqlite3
import tempfile
import time
from pathlib import Path
from brain_audit import audit

SCHEMA = """
PRAGMA foreign_keys=ON;
CREATE TABLE schema_migrations(version INTEGER PRIMARY KEY);
INSERT INTO schema_migrations VALUES(3);
CREATE TABLE findings(knowledge_id TEXT PRIMARY KEY,content_digest TEXT NOT NULL,latest_revision_seq INTEGER NOT NULL,vector_keywords_json TEXT NOT NULL,summary_snippet TEXT NOT NULL,observation_count INTEGER NOT NULL);
CREATE TABLE knowledge_aliases(legacy_knowledge_id TEXT PRIMARY KEY,knowledge_id TEXT NOT NULL REFERENCES findings);
CREATE TABLE content_revisions(knowledge_id TEXT REFERENCES findings,revision_seq INTEGER,content_digest TEXT,vector_keywords_json TEXT,summary_snippet TEXT,PRIMARY KEY(knowledge_id,revision_seq));
CREATE TABLE finding_registry(finding_id TEXT PRIMARY KEY,knowledge_id TEXT,revision_seq INTEGER,content_digest TEXT,FOREIGN KEY(knowledge_id,revision_seq) REFERENCES content_revisions);
CREATE TABLE source_evidence(evidence_id TEXT PRIMARY KEY,knowledge_id TEXT REFERENCES findings,source_url TEXT,latest_revision_seq INTEGER,observation_count INTEGER,first_seen_at TEXT,last_seen_at TEXT);
CREATE TABLE observations(observation_id TEXT PRIMARY KEY,knowledge_id TEXT REFERENCES findings,evidence_id TEXT REFERENCES source_evidence,finding_id TEXT REFERENCES finding_registry,revision_seq INTEGER,source_url TEXT,content_digest TEXT);
CREATE INDEX obs_k ON observations(knowledge_id);
CREATE INDEX obs_e ON observations(evidence_id);
"""
STAMP="2026-01-01T00:00:00Z"
def digest(s):
    return hashlib.sha256(s.encode()).hexdigest()

def run(n):
    with tempfile.TemporaryDirectory(prefix="brain-scale-") as tmp:
        p=Path(tmp)/"synthetic.db"
        if shutil.disk_usage(tmp).free < max(128*1024**2, n*12000):
            raise RuntimeError("Insufficient conservative disk reserve for requested stage")
        start=time.monotonic()
        db=sqlite3.connect(p)
        try:
            db.executescript(SCHEMA)
            for offset in range(0,n,1000):
                with db:
                    for i in range(offset,min(offset+1000,n)):
                        k=digest("knowledge:"+str(i))
                        d1=digest(k+":revision1")
                        d2=digest(k+":revision2")
                        db.execute("INSERT INTO findings VALUES(?,?,?,?,?,?)",(k,d2,2,'["synthetic"]',"revision2",4))
                        db.execute("INSERT INTO knowledge_aliases VALUES(?,?)",(digest("legacy:"+str(i)),k))
                        db.executemany("INSERT INTO content_revisions VALUES(?,?,?,?,?)",[(k,1,d1,'["synthetic"]',"revision1"),(k,2,d2,'["synthetic"]',"revision2")])
                        for seq,d in ((1,d1),(2,d2)):
                            f=digest(k+":finding:"+str(seq))
                            e=digest(k+":evidence:"+str(seq))
                            u="https://example.invalid/"+str(i)+"/"+str(seq)
                            db.execute("INSERT INTO finding_registry VALUES(?,?,?,?)",(f,k,seq,d))
                            db.execute("INSERT INTO source_evidence VALUES(?,?,?,?,?,?,?)",(e,k,u,seq,2,STAMP,STAMP))
                            db.executemany("INSERT INTO observations VALUES(?,?,?,?,?,?,?)",[(digest(f+":"+str(j)),k,e,f,seq,u,d) for j in range(2)])
                if offset%10000==0 and offset:
                    print("GENERATED",offset,flush=True)
        finally:
            db.close()
        generated=time.monotonic()-start
        start=time.monotonic()
        results=audit(p)
        elapsed=time.monotonic()-start
        passed=all(r["pass"] for r in results)
        print(json.dumps({"knowledge_records":n,"revisions":2*n,"observations":4*n,"evidence_rows":2*n,"database_bytes":p.stat().st_size,"generation_seconds":round(generated,3),"audit_seconds":round(elapsed,3),"checks":results,"pass":passed}),flush=True)
        if not passed:
            raise RuntimeError("Clean synthetic database failed audit")
        db=sqlite3.connect(p)
        try:
            with db:
                db.execute("UPDATE source_evidence SET observation_count=99 WHERE evidence_id=(SELECT MIN(evidence_id) FROM source_evidence)")
                db.execute("UPDATE findings SET latest_revision_seq=99 WHERE knowledge_id=(SELECT MIN(knowledge_id) FROM findings)")
        finally:
            db.close()
        failed={r["check"] for r in audit(p) if not r["pass"]}
        required={"evidence_observation_counts","finding_latest_revision"}
        if not required.issubset(failed):
            raise RuntimeError("Injected corruption escaped detection: "+str(required-failed))
        print("CORRUPTION DETECTION PASS",flush=True)
        print("TEMPORARY DATABASE CLEANUP ON EXIT",flush=True)

if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--records",type=int,default=10000,choices=(100,10000,100000,1000000))
    args=parser.parse_args()
    run(args.records)
