"""Local client; credentials never appear in argv or output."""
import argparse
import http.client
import json
from pathlib import Path
from urllib.parse import urlencode

def request(method,path,body=None,keyfile=None,port=8787):
    headers={}
    if keyfile is not None: headers['Authorization']='Bearer '+Path(keyfile).read_text().strip()
    if body is not None: headers['Content-Type']='application/json'
    c=http.client.HTTPConnection('127.0.0.1',port,timeout=10)
    try:
        c.request(method,path,body=None if body is None else json.dumps(body),headers=headers)
        r=c.getresponse(); return r.status,json.loads(r.read())
    finally: c.close()

def main():
    p=argparse.ArgumentParser(); p.add_argument('--keyfile',default='kernel/local-auth'); p.add_argument('--guest',action='store_true'); p.add_argument('--port',type=int,default=8787); p.add_argument('method',choices=['GET','POST']); p.add_argument('path'); p.add_argument('body',nargs='?'); a=p.parse_args()
    status,data=request(a.method,a.path,json.loads(a.body) if a.body else None,None if a.guest else a.keyfile,a.port)
    print(status,json.dumps(data,ensure_ascii=True)); raise SystemExit(0 if status<400 else 1)
if __name__=='__main__': main()
