"""Loopback-only prototype: no external inference or automated tool execution."""
import argparse
import hmac
import json
import os
import re
import secrets
import stat
import time
import uuid
from collections import deque
from http.server import HTTPServer, BaseHTTPRequestHandler
from pathlib import Path
from urllib.parse import urlsplit, parse_qs
from kernel.journal_v2 import Journal, JournalError, canonical, parse, sha
from kernel.gates import Principal, require

HOST='127.0.0.1'
PORT=8787
MAX_BODY=16384

def owner_key(path):
    path=Path(path)
    path.parent.mkdir(parents=True,exist_ok=True,mode=0o700)
    try:
        fd=os.open(path,os.O_WRONLY|os.O_CREAT|os.O_EXCL,0o600)
    except FileExistsError: pass
    else:
        with os.fdopen(fd,'w') as f:
            f.write(secrets.token_hex(32)); f.flush(); os.fsync(f.fileno())
    fd=os.open(path,os.O_RDONLY|os.O_NOFOLLOW)
    with os.fdopen(fd) as f:
        st=os.fstat(f.fileno())
        if not stat.S_ISREG(st.st_mode) or st.st_mode & 0o077: raise ValueError('unsafe credential file')
        key=f.read(100)
    if not re.fullmatch('[0-9a-f]{64}',key): raise ValueError('invalid credential file')
    return key

def records(j):
    with j.tx() as c:
        rows=j.rows(c); j.verify_rows(rows)
    return [(r['kind'],parse(r['payload_json'])) for r in rows if r['version']==2]

def search(j,q):
    found={}
    for k,p in records(j):
        if k=='memory.note' and isinstance(p,dict) and isinstance(p.get('text'),str) and q.casefold() in p['text'].casefold():
            found[sha(p['text'])]={'hash':sha(p['text']),'text':p['text'],'trust':'owner-entered data'}
    return list(found.values())[-20:]

class Handler(BaseHTTPRequestHandler):
    def setup(self):
        super().setup(); self.connection.settimeout(5)
    def log_message(self,*args): pass
    def reply(self,status,body):
        data=canonical(body).encode(); self.send_response(status)
        self.send_header('Content-Type','application/json'); self.send_header('Content-Length',str(len(data)))
        self.send_header('Cache-Control','no-store'); self.send_header('X-Content-Type-Options','nosniff'); self.send_header('Connection','close'); self.end_headers(); self.wfile.write(data); self.close_connection=True
    def do_GET(self): self.handle_api('GET')
    def do_POST(self): self.handle_api('POST')
    def body(self):
        if self.headers.get('Transfer-Encoding') or len(self.headers.get_all('Content-Length',[]))!=1: raise ValueError('invalid framing')
        if self.headers.get_content_type()!='application/json': raise ValueError('JSON required')
        n=int(self.headers['Content-Length'])
        if not 0<n<=MAX_BODY: raise ValueError('body limit')
        b=self.rfile.read(n)
        if len(b)!=n: raise ValueError('short body')
        obj=parse(b.decode('utf-8'))
        if not isinstance(obj,dict): raise ValueError('object required')
        return obj
    def handle_api(self,method):
        try:
            if self.headers.get('Host') not in {f'{HOST}:{self.server.server_port}',f'localhost:{self.server.server_port}'} or self.headers.get('Origin') is not None:
                return self.reply(403,{'error':'host_or_origin_denied'})
            auth=self.headers.get('Authorization','')
            role='owner' if hmac.compare_digest(auth.encode(),('Bearer '+self.server.key).encode()) else 'guest'
            principal=Principal(role); t=time.monotonic(); q=self.server.limits[role]
            while q and q[0]<=t-60: q.popleft()
            if len(q)>=(60 if role=='owner' else 10): return self.reply(429,{'error':'rate_limit'})
            q.append(t)
            u=urlsplit(self.path); route=(method,u.path); j=self.server.journal
            routes={('GET','/health'):('white','health.read'),('GET','/journal/head'):('pink','journal.head'),('POST','/journal/append'):('green','journal.append'),('GET','/memory/search'):('pink','memory.search'),('POST','/chat'):('green','chat.read'),('GET','/tickets'):('green','ticket.read'),('POST','/tickets'):('green','ticket.create'),('POST','/pairing'):('green','pair.request')}
            if route not in routes: return self.reply(404,{'error':'not_found'})
            require(j,principal,*routes[route])
            if route==('GET','/health'): return self.reply(200,{'status':'ok','mode':'local'})
            if u.path=='/journal/head': return self.reply(200,j.verify())
            if u.path=='/memory/search':
                query=parse_qs(u.query,strict_parsing=True,max_num_fields=1).get('q',[''])[0]
                if not 1<=len(query)<=200: raise ValueError('invalid query')
                return self.reply(200,{'matches':search(j,query)})
            if route==('GET','/tickets'):
                items=[p for k,p in records(j) if k=='ticket.created']
                return self.reply(200,{'tickets':items[-50:]})
            body=self.body()
            if u.path=='/journal/append':
                if set(body)!={'kind','text'} or body['kind'] not in {'memory.note','owner.note'} or not isinstance(body['text'],str) or not 1<=len(body['text'])<=4000: raise ValueError('invalid note')
                r=j.append(body['kind'],{'text':body['text']})
                return self.reply(201,{'seq':r['seq'],'head':r['hash']})
            if u.path=='/chat':
                if set(body)!={'message'} or not isinstance(body['message'],str) or not 1<=len(body['message'])<=200: raise ValueError('invalid message')
                return self.reply(200,{'mode':'retrieval_only','matches':search(j,body['message']),'answer':'Local memory matches only; no model inference.'})
            if u.path=='/tickets':
                if set(body)!={'title'} or not isinstance(body['title'],str) or not 1<=len(body['title'])<=200: raise ValueError('invalid title')
                item={'id':uuid.uuid4().hex,'title':body['title'],'status':'queued'}; j.append('ticket.created',item)
                return self.reply(201,item)
            return self.reply(501,{'error':'pairing_disabled'})
        except PermissionError: self.reply(403,{'error':'denied'})
        except (JournalError, json.JSONDecodeError, UnicodeError, ValueError, TypeError, RecursionError): self.reply(400,{'error':'invalid_request_or_journal'})
        except (BrokenPipeError,ConnectionResetError,TimeoutError): self.close_connection=True
        except Exception: self.reply(503,{'error':'local_service_unavailable'})

def server(db,keyfile,port=PORT):
    j=Journal(db); j.verify(); key=owner_key(keyfile)
    s=HTTPServer((HOST,port),Handler); s.journal=j; s.key=key; s.limits={'owner':deque(),'guest':deque()}; return s

def main():
    os.umask(0o077)
    p=argparse.ArgumentParser(); p.add_argument('--db',default='memory/bubbles.db'); p.add_argument('--keyfile',default='kernel/local-auth'); p.add_argument('--port',type=int,default=PORT); a=p.parse_args()
    with server(a.db,a.keyfile,a.port) as s:
        print(f'Local API listening on {HOST}:{s.server_port}',flush=True); s.serve_forever()
if __name__=='__main__': main()
