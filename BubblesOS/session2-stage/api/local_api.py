"""Loopback-only prototype: no external inference or automated tool execution."""
import argparse
import hmac
import json
import os

import time
import uuid
from collections import deque
from http.server import HTTPServer, BaseHTTPRequestHandler

from urllib.parse import urlsplit, parse_qs
from kernel.journal_v2 import Journal, JournalError, canonical, parse
from kernel.gates import Principal, require, commit
from api.health import Health
from api.keys import provision as owner_key, read_key
from api.speech import search, speak

HOST='127.0.0.1'
PORT=8787
MAX_BODY=16384

def records(j):
    with j.tx() as c:
        rows=j.rows(c); j.verify_rows(rows)
    return [(r['kind'],parse(r['payload_json'])) for r in rows if r['version']==2]

class LocalServer(HTTPServer):
    def server_close(self):
        super().server_close()
        if hasattr(self,"journal"): self.journal.close()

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
            health=method=='GET' and urlsplit(self.path).path=='/health'
            if self.headers.get('Host') not in {f'{HOST}:{self.server.server_port}',f'localhost:{self.server.server_port}'} or self.headers.get('Origin') is not None:
                if health: self.server.health.record('denied')
                return self.reply(403,{'error':'host_or_origin_denied'})
            auth=self.headers.get('Authorization','')
            try:
                key=read_key(self.server.keyfile)
            except (ValueError,OSError):
                return self.reply(503,{'error':'credential_unavailable'})
            role='owner' if hmac.compare_digest(auth.encode(),('Bearer '+key).encode()) else 'guest'
            if health and auth and role=='guest':
                self.server.health.record('denied')
                return self.reply(403,{'error':'denied'})
            principal=Principal(role); t=time.monotonic(); q=self.server.limits[role]
            while q and q[0]<=t-60: q.popleft()
            if len(q)>=(60 if role=='owner' else 10):
                if health: self.server.health.record('limited')
                return self.reply(429,{'error':'rate_limit'})
            q.append(t)
            u=urlsplit(self.path); route=(method,u.path); j=self.server.journal
            routes={('GET','/health'):('white','health.read'),('GET','/journal/head'):('pink','journal.head'),('POST','/journal/append'):('green','journal.append'),('GET','/memory/search'):('pink','memory.search'),('POST','/chat'):('green','chat.read'),('GET','/tickets'):('green','ticket.read'),('POST','/tickets'):('green','ticket.create'),('POST','/pairing'):('green','pair.request')}
            if route not in routes: return self.reply(404,{'error':'not_found'})
            mutation=method=='POST' and u.path in ('/journal/append','/tickets')
            if not mutation or role!='owner':
                require(j,principal,*routes[route])
            if health: self.server.health.record('allowed')
            if route==('GET','/health'): return self.reply(200,{'status':'ok','mode':'local'})
            if u.path=='/journal/head': return self.reply(200,j.incremental())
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
                r=commit(j,principal,*routes[route],body['kind'],{'text':body['text']})
                return self.reply(201,{'seq':r['seq'],'head':r['hash']})
            if u.path=='/chat':
                if set(body)!={'message'} or not isinstance(body['message'],str) or not 1<=len(body['message'])<=200: raise ValueError('invalid message')
                return self.reply(200,speak(j,principal,body['message'],self.server.adviser,
                                            approved=self.server.adviser_approved))
            if u.path=='/tickets':
                if set(body)!={'title'} or not isinstance(body['title'],str) or not 1<=len(body['title'])<=200: raise ValueError('invalid title')
                item={'id':uuid.uuid4().hex,'title':body['title'],'status':'queued'}; commit(j,principal,*routes[route],'ticket.created',item)
                return self.reply(201,item)
            return self.reply(501,{'error':'pairing_disabled'})
        except PermissionError: self.reply(403,{'error':'denied'})
        except (JournalError, json.JSONDecodeError, UnicodeError, ValueError, TypeError, RecursionError): self.reply(400,{'error':'invalid_request_or_journal'})
        except (BrokenPipeError,ConnectionResetError,TimeoutError): self.close_connection=True
        except Exception: self.reply(503,{'error':'local_service_unavailable'})

def server(db,keyfile,port=PORT,*,adviser=None,approved=False):
    owner_key(keyfile); j=Journal(db); j.verify()
    s=LocalServer((HOST,port),Handler); s.journal=j; s.keyfile=keyfile; s.health=Health(j); s.adviser=adviser; s.adviser_approved=approved; s.limits={'owner':deque(),'guest':deque()}; return s

def main():
    os.umask(0o077)
    p=argparse.ArgumentParser(); p.add_argument('--db',required=True); p.add_argument('--keyfile',required=True); p.add_argument('--port',type=int,default=PORT); a=p.parse_args()
    with server(a.db,a.keyfile,a.port) as s:
        print(f'Local API listening on {HOST}:{s.server_port}',flush=True); s.serve_forever()
if __name__=='__main__': main()
