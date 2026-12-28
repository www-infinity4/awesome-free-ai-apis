#!/usr/bin/env python3
"""Read-only Brain v3 migration audit. No third-party dependencies."""
import argparse
import json
import sqlite3
import sys
import tempfile
from pathlib import Path

def uri(path):
    return Path(path).resolve().as_uri() + "?mode=ro"

def audit(target, source=None):
    if source and Path(source).resolve() == Path(target).resolve():
        raise ValueError("source and target must differ")
    db = sqlite3.connect(uri(target), uri=True)
    findings = []
    def check(name, sql):
        count = db.execute(sql).fetchone()[0]
        findings.append({"check": name, "violations": count, "pass": count == 0})
    def exists(schema, table):
        return bool(db.execute("SELECT 1 FROM "+schema+".sqlite_master WHERE type='table' AND name=?", (table,)).fetchone())
    try:
        if source:
            db.execute("ATTACH DATABASE ? AS legacy", (uri(source),))
        db.execute("PRAGMA query_only=ON")
        db.execute("BEGIN")
        required = ("schema_migrations","findings","knowledge_aliases","finding_registry",
                    "content_revisions","source_evidence","observations")
        missing = [t for t in required if not exists("main",t)]
        if missing:
            return [{"check":"required_tables","pass":False,"missing":missing}]
        check("integrity", "SELECT COUNT(*) FROM pragma_integrity_check WHERE integrity_check <> 'ok'")
        check("foreign_keys", "SELECT COUNT(*) FROM pragma_foreign_key_check")
        check("schema_version", "SELECT CASE WHEN MAX(version)=3 THEN 0 ELSE 1 END FROM schema_migrations")
        check("finding_observation_counts", """
            SELECT COUNT(*) FROM findings f LEFT JOIN
            (SELECT knowledge_id, COUNT(*) n FROM observations GROUP BY knowledge_id) o
            USING(knowledge_id) WHERE f.observation_count<>COALESCE(o.n,0)""")
        check("evidence_observation_counts", """
            SELECT COUNT(*) FROM source_evidence e LEFT JOIN
            (SELECT evidence_id, COUNT(*) n FROM observations GROUP BY evidence_id) o
            USING(evidence_id) WHERE e.observation_count<>COALESCE(o.n,0)""")
        check("finding_latest_revision", """
            SELECT COUNT(*) FROM findings f LEFT JOIN content_revisions r
            ON r.knowledge_id=f.knowledge_id AND r.revision_seq=f.latest_revision_seq
            WHERE r.knowledge_id IS NULL OR r.content_digest<>f.content_digest
            OR r.vector_keywords_json<>f.vector_keywords_json OR r.summary_snippet<>f.summary_snippet""")
        check("registry_revision", """
            SELECT COUNT(*) FROM finding_registry f LEFT JOIN content_revisions r
            ON r.knowledge_id=f.knowledge_id AND r.revision_seq=f.revision_seq
            WHERE r.knowledge_id IS NULL OR r.content_digest<>f.content_digest""")
        check("observation_revision_and_evidence", """
            SELECT COUNT(*) FROM observations o
            LEFT JOIN content_revisions r ON r.knowledge_id=o.knowledge_id AND r.revision_seq=o.revision_seq
            LEFT JOIN source_evidence e ON e.evidence_id=o.evidence_id
            LEFT JOIN finding_registry f ON f.finding_id=o.finding_id
            WHERE r.knowledge_id IS NULL OR r.content_digest<>o.content_digest
              OR e.evidence_id IS NULL OR e.knowledge_id<>o.knowledge_id OR e.source_url<>o.source_url
              OR f.finding_id IS NULL OR f.knowledge_id<>o.knowledge_id
              OR f.content_digest<>o.content_digest OR f.revision_seq<>o.revision_seq""")
        check("duplicate_source_evidence", """
            SELECT COUNT(*) FROM (SELECT knowledge_id,source_url FROM source_evidence
            GROUP BY knowledge_id,source_url HAVING COUNT(*)>1)""")
        check("evidence_revision", """
            SELECT COUNT(*) FROM source_evidence e LEFT JOIN content_revisions r
            ON r.knowledge_id=e.knowledge_id AND r.revision_seq=e.latest_revision_seq
            WHERE r.knowledge_id IS NULL""")
        check("evidence_time_order", """
            SELECT COUNT(*) FROM source_evidence
            WHERE julianday(first_seen_at) IS NULL OR julianday(last_seen_at) IS NULL
               OR julianday(first_seen_at)>julianday(last_seen_at)""")
        if source:
            for table, key in (("findings","knowledge_id"),("finding_registry","finding_id"),("observations","observation_id"),("content_revisions","knowledge_id")):
                if not exists("legacy",table):
                    findings.append({"check":"legacy_table_"+table,"pass":False,"missing":[table]})
                elif table=="findings":
                    check("legacy_identity_coverage", """
                        SELECT COUNT(*) FROM legacy.findings l
                        WHERE NOT EXISTS (SELECT 1 FROM knowledge_aliases a WHERE a.legacy_knowledge_id=l.knowledge_id)
                        AND NOT EXISTS (SELECT 1 FROM main.findings f WHERE f.knowledge_id=l.knowledge_id)""")
                elif table=="content_revisions":
                    # Equal counts are a conservative gate, not proof of historical fidelity.
                    check("legacy_revision_count_floor", """
                        SELECT MAX(0,(SELECT COUNT(*) FROM legacy.content_revisions)
                        -(SELECT COUNT(*) FROM main.content_revisions))""")
                else:
                    check("legacy_"+table+"_ids", f"SELECT COUNT(*) FROM legacy.{table} l WHERE NOT EXISTS (SELECT 1 FROM main.{table} n WHERE n.{key}=l.{key})")
        return findings
    finally:
        db.close()

def selftest():
    with tempfile.TemporaryDirectory(prefix="brain-audit-") as directory:
        p = Path(directory)/"fixture.db"
        with sqlite3.connect(p) as d:
            d.executescript("""
                CREATE TABLE schema_migrations(version INTEGER);
                INSERT INTO schema_migrations VALUES(3);
                CREATE TABLE findings(knowledge_id TEXT, content_digest TEXT,latest_revision_seq INTEGER,vector_keywords_json TEXT,summary_snippet TEXT,observation_count INTEGER);
                CREATE TABLE knowledge_aliases(legacy_knowledge_id TEXT,knowledge_id TEXT);
                CREATE TABLE finding_registry(finding_id TEXT,knowledge_id TEXT,revision_seq INTEGER,content_digest TEXT);
                CREATE TABLE content_revisions(knowledge_id TEXT,revision_seq INTEGER,content_digest TEXT,vector_keywords_json TEXT,summary_snippet TEXT);
                CREATE TABLE source_evidence(evidence_id TEXT,knowledge_id TEXT,source_url TEXT,latest_revision_seq INTEGER,observation_count INTEGER,first_seen_at TEXT,last_seen_at TEXT);
                CREATE TABLE observations(observation_id TEXT,knowledge_id TEXT,evidence_id TEXT,finding_id TEXT,revision_seq INTEGER,source_url TEXT,content_digest TEXT);
                INSERT INTO findings VALUES('k','d',1,'[]','test',1);
                INSERT INTO content_revisions VALUES('k',1,'d','[]','test');
                INSERT INTO finding_registry VALUES('f','k',1,'d');
                INSERT INTO source_evidence VALUES('e','k','https://example.org',1,1,'2026-01-01T00:00:00Z','2026-01-01T00:00:00Z');
                INSERT INTO observations VALUES('o','k','e','f',1,'https://example.org','d');
            """)
        assert all(r["pass"] for r in audit(p)), "valid fixture rejected"
        with sqlite3.connect(p) as d:
            d.execute("UPDATE findings SET observation_count=2")
        assert any(r["check"]=="finding_observation_counts" and not r["pass"] for r in audit(p)), "corruption missed"
        print("SELFTEST PASS: valid fixture and counter corruption")

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--target")
    p.add_argument("--source")
    p.add_argument("--selftest",action="store_true")
    args=p.parse_args()
    if args.selftest:
        selftest()
    if not args.target:
        if args.selftest: return 0
        p.error("--target required unless --selftest")
    try:
        results=audit(args.target,args.source)
        passed=all(r["pass"] for r in results)
        print(json.dumps({"pass":passed,"checks":results,"scope":"read-only structural audit; not proof of lossless migration"},indent=2))
        return 0 if passed else 1
    except (sqlite3.Error,ValueError,OSError) as e:
        print("AUDIT ERROR:",e,file=sys.stderr)
        return 2
if __name__=="__main__":
    sys.exit(main())
