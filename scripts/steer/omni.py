"""Omni Socket Builder • local Git snapshot to offline task board."""
import argparse
import ast
import fcntl
import hashlib
import html
import json
import os
from pathlib import Path
import re
import socket
import socketserver
import subprocess
import sys
import threading
import time
import steer

ROOT = Path(__file__).resolve().parents[2]
HOME = Path.home()/'.omni-builder'
SOCK = HOME/'control.sock'
DEFAULT = 'Recover my old chats and finish the unfinished layout then verify'
LIMIT = 2_000_000
STAGES = ['Avatar','Complete Me','Pretty','Continuity Doctor']
BUILDER = hashlib.sha256(b''.join((Path(__file__).parent/n).read_bytes()
    for n in ['omni.py','steer.py','weights.json','socket_view.html'])).hexdigest()

def git(*args):
    return subprocess.check_output(['git','-C',str(ROOT),*args],timeout=45)

def encode(obj):
    return json.dumps(obj,ensure_ascii=False,sort_keys=True).encode()

def digest(data):
    return hashlib.sha256(data).hexdigest()

def write(path,data):
    tmp=path.with_suffix(path.suffix+'.tmp')
    with tmp.open('wb') as f:
        f.write(data)
        f.flush()
        os.fsync(f.fileno())
    tmp.replace(path)

def read(path):
    return json.loads(path.read_bytes())

def inspect_file(name,body,terms):
    row={'path':name,'size':len(body),'issues':[],'markers':[],'matches':[]}
    if b'\x00' in body:
        row['check']='binary'
        return row
    try:
        text=body.decode('utf-8-sig')
    except UnicodeError:
        row['check']='non-UTF8'
        return row
    row['check']='text'
    try:
        if name.endswith('.py'):
            ast.parse(text)
            row['check']='python syntax'
        if name.endswith('.json'):
            obj=json.loads(text)
            row['check']='json syntax'
            if name in ('data/models.json','data/providers.json','data/local-tools.json'):
                if not isinstance(obj,list):
                    raise ValueError('Expected a list')
                row['records']=len(obj)
    except (SyntaxError,ValueError,RecursionError) as e:
        row['issues'].append('Review syntax at line '+str(getattr(e,'lineno','unknown')))
    found=set(terms).intersection(steer.tokens(name))
    for i,line in enumerate(text.splitlines(),1):
        if len(row['markers'])<10 and re.search(r'^\s*(?:[-*] \[ \]|(?:(?:#|//)\s*)?(?:TODO|FIXME)\b)',line,re.I):
            row['markers'].append(i)
        if len(row['matches'])<4:
            hits=set(terms).intersection(steer.tokens(line[:1500]))
            if hits:
                found.update(hits)
                row['matches'].append(i)
    row['score']=len(found)+3*len(set(terms).intersection(steer.tokens(name)))
    return row

def index(head,terms):
    items=[]
    for rec in git('ls-tree','-rlz',head).split(b'\0'):
        if not rec: continue
        meta,path=rec.split(b'\t',1)
        mode,kind,sha,size=meta.split()
        name=path.decode('utf8','replace')
        if kind!=b'blob' or mode==b'120000' or int(size)>LIMIT:
            row={'path':name,'check':'skipped','issues':[],'markers':[]}
        else:
            row=inspect_file(name,git('cat-file','blob',sha.decode()),terms)
        row['git']=sha.decode()
        items.append(row)
    return items

def context(head,task,notes):
    terms=set(steer.tokens(task))-set('a an the my and then to for in of on it that this from i me'.split())
    rows=index(head,terms)
    refs=[dict(path=r['path'],lines=r['matches']) for r in sorted(rows,key=lambda r:-r.get('score',0)) if r.get('score')][:15]
    note_lines=[i for i,s in enumerate(notes.splitlines(),1) if terms.intersection(steer.tokens(s[:1500]))][:25]
    return dict(head=head,files=rows,references=refs,notes_supplied=bool(notes),note_lines=note_lines,route=steer.route(task))

def queue(ctx):
    jobs=[]
    for row in ctx['files']:
        for issue in row['issues']:
            jobs.append(dict(cart='doctor',action=issue,source=row['path']))
    for step in ctx['route']['plan']:
        jobs.append(dict(cart=step['cart'],action=step['action'],source='Steer',deliver=step['deliver']))
    for row in ctx['files']:
        for line in row['markers']:
            jobs.append(dict(cart='complete',action='Review possible open item',source=row['path'],line=line))
    return jobs

def board(ctx,jobs):
    esc=html.escape
    rows=ctx['files']
    out=['''<!doctype html><html lang="en"><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<meta http-equiv="Content-Security-Policy" content="default-src 'none'; style-src 'unsafe-inline'; script-src 'unsafe-inline'">
<title>Omni Socket Builder</title>
<style>body{margin:auto;max-width:780px;background:#101923;color:#ebeff5;font:16px/1.55 system-ui;padding:20px;overflow-wrap:anywhere}
h1{line-height:1.1}h2{font-size:19px;color:#9dded4}small{color:#aabbcd}article,details,input{display:block;box-sizing:border-box;background:#192937;color:inherit;border:1px solid #354654;padding:14px;margin:9px 0;border-radius:12px}b{color:#f5c88a}input{width:100%;font-size:16px;position:sticky;top:4px}summary{cursor:pointer}li{margin:9px 0}[hidden]{display:none}</style>
<small>INFINITY / LOCAL BUILD</small><h1>Omni Socket Builder</h1>''']
    lead=ctx['route']['lead']
    out.append(f"<b>{len(rows)} paths · {len(jobs)} proposed items</b><br>Git {ctx['head'][:12]} · Lead {esc(lead or ctx['route']['status'])}")
    out.append(Path(__file__).with_name('socket_view.html').read_text(encoding='utf8'))
    out.append('<h2>Avatar · candidate references</h2>')
    out.append('Notes matched at lines '+str(ctx['note_lines']) if ctx['notes_supplied'] else 'Repository only. No chat notes supplied.')
    out.append('<ul>')
    for ref in ctx['references']:
        out.append('<li>'+esc(ref['path'])+' · '+(str(ref['lines']) if ref['lines'] else 'filename')+'</li>')
    out.append('</ul><h2>Complete Me · review queue</h2><small>Suggestions only. Source markers may be examples.</small>')
    for job in jobs:
        out.append('<article><b>'+esc(job['cart'])+'</b> · '+esc(job['source'])+(' #'+str(job['line']) if 'line' in job else '')+'<br>'+esc(job['action'])+'<br><small>'+esc(job.get('deliver',''))+'</small></article>')
    out.append('<h2>Repository index</h2><input type="search" id="fileFilter" aria-label="Filter files" placeholder="Find a file or check"><div id="files">')
    for r in rows:
        out.append('<details><summary>'+esc(r['path'])+'</summary>'+esc(r['check'])+' · '+esc(str(r.get('records','')))+'<br><small>'+esc(r['git'])+'</small></details>')
    out.append('''</div><script>document.getElementById('fileFilter').oninput=function(){for(const row of document.querySelectorAll('details'))row.hidden=!row.textContent.toLowerCase().includes(this.value.toLowerCase())}</script></html>''')
    return ''.join(out).encode()

def doctor(ctx,jobs,page):
    rows=ctx['files']
    if not rows or len(rows)!=len({r['path'] for r in rows}): raise ValueError('Invalid index')
    if page.count(b'<details>')!=len(rows) or page.count(b'<article>')!=len(jobs):
        raise ValueError('Dashboard row counts differ from inputs')
    if jobs!=queue(ctx) or page!=board(ctx,jobs): raise ValueError('Inconsistent artifacts')
    return dict(head=ctx['head'],files=len(rows),jobs=len(jobs),dashboard_sha256=digest(page),
        issues=[r['path'] for r in rows if r['issues']],
        skipped=[r['path'] for r in rows if r['check'] in ('skipped','non-UTF8','binary')],
        catalog={r['path']:r['records'] for r in rows if 'records' in r})

def build(task,notes,force,status,stop):
    head=git('rev-parse','--verify','HEAD').decode().strip()
    key=digest(encode([BUILDER,head,task,notes]))
    state=HOME/'checkpoint.json'
    data=read(state) if state.exists() and not force else {}
    hashes=data.get('hashes',{}) if data.get('key')==key else {}
    changed=False
    for i,name in enumerate(['context.json','queue.json','index.html','checks.json']):
        if stop.is_set(): return
        out=HOME/name
        if not changed and out.exists() and digest(out.read_bytes())==hashes.get(name):
            raw=out.read_bytes()
        else:
            changed=True
            status.update(phase=STAGES[i],head=head[:12])
            write(HOME/"status.json",encode(status))
            print('Building',STAGES[i],flush=True)
            if i==0: raw=encode(context(head,task,notes))
            if i==1: raw=encode(queue(ctx))
            if i==2: raw=board(ctx,jobs)
            if i==3: raw=encode(doctor(ctx,jobs,page))
            write(out,raw)
            hashes[name]=digest(raw)
            write(state,encode(dict(key=key,hashes={k:v for k,v in hashes.items() if k in ['context.json','queue.json','index.html','checks.json'][:i+1]})))
        if i==0: ctx=json.loads(raw)
        if i==1: jobs=json.loads(raw)
        if i==2: page=raw
    checks=json.loads(raw)
    status.update(phase='ready',head=head[:12],files=checks['files'],jobs=checks['jobs'],
                  syntax_issues=len(checks['issues']),skipped=len(checks['skipped']),report=str(HOME/'index.html'))
    write(HOME/"status.json",encode(status))
    if changed or not status.get("reported"): print(json.dumps(status),flush=True)
    status["reported"]=True

def serve(args):
    stop=threading.Event()
    refresh=threading.Event()
    status={'phase':'starting','pid':os.getpid()}
    class Handler(socketserver.StreamRequestHandler):
        def handle(self):
            self.request.settimeout(2)
            try: cmd=self.rfile.readline(32).strip()
            except TimeoutError: return
            if cmd==b'stop': stop.set(); refresh.set()
            elif cmd==b'rebuild': refresh.set()
            elif cmd!=b'status':
                self.wfile.write(b'Unknown command\n')
                return
            self.wfile.write(encode(dict(status,request=cmd.decode()))+b'\n')
    with (HOME/'run.lock').open('a') as lock:
        try: fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
        except BlockingIOError: raise SystemExit('Omni already running. Use status.')
        SOCK.unlink(missing_ok=True)
        for cmd in ('stop','rebuild'):
            (HOME/cmd).unlink(missing_ok=True)
        server=None
        if not args.files:
            try:
                server=socketserver.UnixStreamServer(str(SOCK),Handler)
            except OSError as e:
                print('Local socket unavailable. Using private file controls.',e,flush=True)
        status['transport']='socket' if server else 'files'
        write(HOME/'status.json',encode(status))
        if server:
            threading.Thread(target=server.serve_forever,daemon=True).start()
        try:
            deadline=time.monotonic()+args.hours*3600
            force=args.force
            while not stop.is_set():
                notes=''
                if args.notes:
                    if not args.notes.is_file() or args.notes.stat().st_size>LIMIT:
                        raise ValueError('Supply a UTF-8 text file up to 2 MB')
                    notes=args.notes.read_text(encoding='utf8')
                build(args.task,notes,force,status,stop)
                remaining=deadline-time.monotonic()
                if remaining<=0 or stop.is_set(): break
                until=min(deadline,time.monotonic()+args.interval)
                while time.monotonic()<until:
                    if (HOME/'stop').exists():
                        stop.set()
                        break
                    if (HOME/'rebuild').exists():
                        (HOME/'rebuild').unlink(missing_ok=True)
                        refresh.set()
                    if refresh.wait(min(2,max(0,until-time.monotonic()))):
                        break
                force=refresh.is_set()
                refresh.clear()
                if time.monotonic()>=deadline: break
            print('Session ended. Checkpoints retained.',flush=True)
        finally:
            if server:
                server.shutdown()
                server.server_close()
            SOCK.unlink(missing_ok=True)

def command(cmd):
    with (HOME/'run.lock').open('a') as lock:
        try:
            fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
        except BlockingIOError:
            pass
        else:
            print('Builder offline.')
            if cmd=='status' and (HOME/'checks.json').is_file():
                print('Last completed checks:',(HOME/'checks.json').read_text())
            return
    if SOCK.exists():
        try:
            with socket.socket(socket.AF_UNIX,socket.SOCK_STREAM) as client:
                client.settimeout(4)
                client.connect(str(SOCK))
                client.sendall(cmd.encode()+b'\n')
                print(client.makefile('rb').readline(4096).decode())
                return
        except OSError:
            pass
    if cmd=='status':
        path=HOME/'status.json'
        print(path.read_text() if path.exists() else 'Starting')
    else:
        (HOME/cmd).touch()
        print('Requested',cmd)

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('command',nargs='?',default='run',choices=['run','status','stop','rebuild','view'])
    p.add_argument('--hours',type=float,default=0)
    p.add_argument('--interval',type=int,default=300)
    p.add_argument('--notes',type=Path)
    p.add_argument('--task',default=DEFAULT)
    p.add_argument('--files',action='store_true',help='Use private files for control')
    p.add_argument('--force',action='store_true')
    args=p.parse_args()
    if not 0<=args.hours<=24 or args.interval<5: p.error('Use 0–24 hours and at least 5 seconds between checks.')
    os.umask(0o077)
    HOME.mkdir(mode=0o700,exist_ok=True)
    if HOME.is_symlink(): p.error('Expected a private directory')
    HOME.chmod(0o700)
    if args.command=='view':
        try:
            path=HOME/'context.json'
            if not path.is_file():
                p.error('Run omni.py once to create the local index.')
            ctx=read(path)
            view=HOME/'socket.html'
            write(view,board(ctx,queue(ctx)))
            print(view)
        except (OSError,ValueError) as e:
            p.error(str(e))
        return
    if args.command=='run':
        try: serve(args)
        except KeyboardInterrupt: print('Paused. Run again to resume.')
        except (OSError,ValueError,subprocess.SubprocessError) as e: p.error(str(e))
        return
    command(args.command)

if __name__=='__main__':
    main()
