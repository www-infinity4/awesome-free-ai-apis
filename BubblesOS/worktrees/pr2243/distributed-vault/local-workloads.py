#!/usr/bin/env python3
"""Local-only source preparation and cache; no network or execution authority."""
import argparse
import hashlib
from html.parser import HTMLParser
import json
import os
from pathlib import Path
import sqlite3
import stat
import sys
from urllib.parse import urlsplit

MAX_BYTES = 8 * 1024 * 1024
MAX_RECORDS = 5000


class Blocked(RuntimeError):
    pass


def check_private(path, max_bytes=MAX_BYTES):
    info = path.lstat()
    if not stat.S_ISREG(info.st_mode) or info.st_uid != os.getuid() or info.st_mode & 0o077 or max_bytes is not None and info.st_size > max_bytes:
        raise Blocked('bounded_private_input_required')


def read_private(path):
    check_private(path)
    return path.read_bytes()


def root_directory(home):
    root = home
    for name in ('.infinity','start-all','local-work'):
        root = root / name
        root.mkdir(mode=0o700,exist_ok=True)
        info = root.lstat()
        if not stat.S_ISDIR(info.st_mode) or info.st_uid != os.getuid() or info.st_mode & 0o077:
            raise Blocked('private_local_work_directory_required')
    return root


def cache_normalize(path, home=None):
    source = read_private(path)
    data = json.loads(source)
    if not isinstance(data,dict) or data.get('format') != 'infinity-public-source-cache/v1' or data.get('owner') != 'www-infinity4' or data.get('classification') != 'public':
        raise Blocked('public_source_cache_scope_required')
    records = data.get('records')
    if not isinstance(records,list) or len(records) > MAX_RECORDS:
        raise Blocked('bounded_record_array_required')
    prepared = []
    for record in records:
        if not isinstance(record,dict):
            raise Blocked('record_object_required')
        url = record.get('sourceUrl')
        if not isinstance(url,str) or len(url)>4096:
            raise Blocked('source_provenance_required')
        parsed = urlsplit(url)
        if parsed.scheme!='https' or not parsed.netloc or parsed.username or parsed.password or parsed.fragment:
            raise Blocked('https_source_without_credentials_required')
        raw = json.dumps(record,sort_keys=True,separators=(',',':'),ensure_ascii=False)
        record_hash = hashlib.sha256(raw.encode()).hexdigest()
        identity = record.get('id') or record_hash
        if not isinstance(identity,str) or not identity or len(identity)>256:
            raise Blocked('bounded_source_record_identity_required')
        topic = ' '.join(str(record.get('topic','')).split()).casefold()
        prepared.append((identity,record_hash,topic,url,raw))
    root = root_directory(Path(home or Path.home()))
    path = root / 'public-source-cache.sqlite'
    try:
        fd = os.open(path,os.O_RDWR|os.O_CREAT|os.O_EXCL|os.O_NOFOLLOW,0o600)
        os.close(fd)
    except FileExistsError:
        check_private(path,max_bytes=None)
        if path.lstat().st_nlink != 1:
            raise Blocked('separate_source_cache_required')
    db = sqlite3.connect(path)
    try:
        objects = {x[0] for x in db.execute("SELECT name FROM sqlite_master WHERE type='table'")}
        if objects and objects != {'cache_revisions','cache_current'}:
            raise Blocked('separate_source_cache_required')
        db.execute('CREATE TABLE IF NOT EXISTS cache_revisions(id TEXT,sha256 TEXT,topic_norm TEXT,source_url TEXT,data_json TEXT,PRIMARY KEY(id,sha256))')
        db.execute('CREATE TABLE IF NOT EXISTS cache_current(id TEXT PRIMARY KEY,sha256 TEXT NOT NULL)')
        db.execute('CREATE INDEX IF NOT EXISTS cache_topic ON cache_revisions(topic_norm,id)')
        with db:
            for identity,record_hash,topic,url,raw in prepared:
                db.execute('INSERT OR IGNORE INTO cache_revisions VALUES(?,?,?,?,?)',(identity,record_hash,topic,url,raw))
                db.execute('INSERT INTO cache_current VALUES(?,?) ON CONFLICT(id) DO UPDATE SET sha256=excluded.sha256',(identity,record_hash))
        current = db.execute('SELECT COUNT(*) FROM cache_current').fetchone()[0]
        revisions = db.execute('SELECT COUNT(*) FROM cache_revisions').fetchone()[0]
        return {'state':'local_cache_written','recordsInInput':len(prepared),'cachedRecords':current,'retainedRevisions':revisions,
                'inputSha256':hashlib.sha256(source).hexdigest(),'authoritative':False,'sourceVerified':False,'remoteWriteIssued':False}
    finally:
        db.close()


def analytics(path):
    check_private(path,max_bytes=None)
    # SQLite takes its own consistent read transaction, including any existing
    # WAL. immutable=1 would ignore WAL and is deliberately not used.
    db = sqlite3.connect(path.resolve().as_uri()+'?mode=ro',uri=True,timeout=3)
    try:
        db.execute('PRAGMA query_only=ON')
        db.execute('BEGIN')
        names = [row[0] for row in db.execute("SELECT name FROM sqlite_master WHERE type='table' AND name NOT LIKE 'sqlite_%' ORDER BY name LIMIT 101")]
        if len(names)>100:
            raise Blocked('analytics_table_limit_exceeded')
        counts = {name:db.execute('SELECT COUNT(*) FROM "'+name.replace('"','""')+'"').fetchone()[0] for name in names}
        return {'state':'read_only_local_analytics','tableCounts':counts,'sourceModified':False,'remoteWriteIssued':False}
    finally:
        db.close()


def prepare_job(path, repo, issue, home=None):
    if repo not in ('QuantaPhi','Moltnook','Monitor-Phi') or issue<1:
        raise Blocked('existing_owner_ticket_required')
    source = read_private(path)
    body = json.loads(source)
    if not isinstance(body,dict):
        raise Blocked('job_object_required')
    root = root_directory(Path(home or Path.home()))
    # Inputs remain data. This preparation cannot claim a lease, invoke a
    # model, execute shell text or send a prepared job to a remote authority.
    payload = {'format':'infinity-local-prepared-job/v1','owner':'www-infinity4','repository':repo,'issue':issue,
               'request':body,'state':'prepared','inputSha256':hashlib.sha256(source).hexdigest(),
               'lease':None,'authorizedExecution':False,'modelReceipt':None,'remoteWriteIssued':False}
    encoded = (json.dumps(payload,sort_keys=True,ensure_ascii=False)+'\n').encode()
    identity = hashlib.sha256(encoded).hexdigest()
    target = root / ('job-'+identity+'.json')
    if target.exists():
        if read_private(target)!=encoded:
            raise Blocked('prepared_job_changed_preserved')
    else:
        fd = os.open(target,os.O_WRONLY|os.O_CREAT|os.O_EXCL|os.O_NOFOLLOW,0o600)
        with os.fdopen(fd,'wb') as output:
            output.write(encoded)
    return {'state':'prepared','jobSha256':identity,'file':str(target),'authorizedExecution':False,'remoteWriteIssued':False}


class Extractor(HTMLParser):
    def __init__(self):
        super().__init__()
        self.skip = 0
        self.parts = []

    def handle_starttag(self,tag,attrs):
        if tag in ('script','style'):
            self.skip += 1

    def handle_endtag(self,tag):
        if tag in ('script','style') and self.skip:
            self.skip -= 1

    def handle_data(self,data):
        if not self.skip and data.strip():
            self.parts.append(data.strip())


def extract(path, home=None):
    source = read_private(path)
    parser = Extractor()
    parser.feed(source.decode('utf8'))
    root = root_directory(Path(home or Path.home()))
    target = root / ('extract-'+hashlib.sha256(source).hexdigest()+'.txt')
    encoded = ('\n'.join(parser.parts)+'\n').encode()
    if target.exists():
        if read_private(target)!=encoded:
            raise Blocked('extraction_changed_preserved')
    else:
        fd = os.open(target,os.O_WRONLY|os.O_CREAT|os.O_EXCL|os.O_NOFOLLOW,0o600)
        with os.fdopen(fd,'wb') as output:
            output.write(encoded)
    return {'state':'local_text_extracted','file':str(target),'inputSha256':hashlib.sha256(source).hexdigest(),
            'textBytes':len(encoded),'sourceVerified':False,'remoteWriteIssued':False}


def main(argv):
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest='command',required=True)
    for command in ('normalize','analytics','extract'):
        commands.add_parser(command).add_argument('input',type=Path)
    job = commands.add_parser('prepare-job')
    job.add_argument('input',type=Path)
    job.add_argument('repo')
    job.add_argument('issue',type=int)
    args = parser.parse_args(argv)
    os.umask(0o077)
    actions = {'normalize':cache_normalize,'analytics':analytics,'extract':extract}
    result = prepare_job(args.input,args.repo,args.issue) if args.command=='prepare-job' else actions[args.command](args.input)
    print(json.dumps(result,sort_keys=True),flush=True)
    return 0


if __name__ == '__main__':
    try:
        raise SystemExit(main(sys.argv[1:]))
    except Exception:
        print(json.dumps({'state':'blocked','reason':'local_workload_unverified','remoteWriteIssued':False}),flush=True)
        raise SystemExit(1)
