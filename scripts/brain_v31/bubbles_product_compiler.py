#!/usr/bin/env python3
"""Bubbles Product Compiler alpha: local intake, catalog, static builds, public reference lookup."""
import argparse
import hashlib
import html
import json
import os
import re
import secrets
import shutil
import sqlite3
import sys
import time
import urllib.parse
import urllib.request
from http.server import BaseHTTPRequestHandler, HTTPServer
from pathlib import Path

ROOT=Path.home()/"bubbles-product-compiler"
MIB=1024*1024
CHUNK=32768
DIRECTIVE=re.compile(r"^\s*(website|business|project|research)\s*:\s*(.{1,240})\s*$",re.I)

def write_json(path,obj):
    path.write_text(json.dumps(obj,ensure_ascii=False,indent=2),encoding="utf-8")

def spool(stream,dst,limit):
    size=0
    h=hashlib.sha256()
    with dst.open("xb") as out:
        while True:
            b=stream.read(CHUNK)
            if not b: break
            size+=len(b)
            if size>limit: raise ValueError("Input exceeds configured disk intake allowance")
            if shutil.disk_usage(dst.parent).free<128*MIB: raise ValueError("Storage reserve reached")
            out.write(b); h.update(b)
    if not size: raise ValueError("Empty input")
    return size,h.hexdigest()

def lookup(term):
    # Only explicit research directives; never submit the full private brief.
    q=urllib.parse.urlencode({"action":"query","list":"search","srsearch":term,"srlimit":3,"format":"json","utf8":1})
    req=urllib.request.Request("https://en.wikipedia.org/w/api.php?"+q,headers={"User-Agent":"BubblesProductCompiler/0.1 (local opt-in reference lookup)"})
    try:
        with urllib.request.urlopen(req,timeout=12) as response:
            data=json.loads(response.read(512*1024))
        return {"query":term,"status":"unverified_search_results","sources":[{"title":x["title"],"url":"https://en.wikipedia.org/?curid="+str(x["pageid"])} for x in data["query"]["search"]]}
    except Exception as e:
        return {"query":term,"status":"lookup_failed","error":type(e).__name__}

def render(title,kind):
    t=html.escape(title)
    k=html.escape(kind)
    return """<!doctype html><html lang="en"><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1"><title>"""+t+"""</title><style>body{font:system-ui,sans-serif;background:#101827;color:#eef4ff;margin:0}main{max-width:760px;margin:auto;padding:48px 24px}h1{font-size:clamp(32px,7vw,60px)}section{border:1px solid #44536a;padding:20px;border-radius:12px;margin-top:20px}a{color:#9cceff}small{color:#bac9dc}</style><main><small>LOCAL PRODUCT PROTOTYPE · """+k+"""</small><h1>"""+t+"""</h1><p>Project workspace and initial product structure.</p><section><h2>Overview</h2><p>Define the audience, purpose and intended outcome.</p></section><section><h2>Build plan</h2><ol><li>Review requirements and evidence.</li><li>Design the product and validate assumptions.</li><li>Implement and test features before release.</li></ol></section><section><h2>Release status</h2><p>Local prototype only. No live service, registration, payments or publishing.</p></section></main></html>"""

def compile_stream(stream,limit,max_products,online=False):
    ROOT.mkdir(mode=0o700,parents=True,exist_ok=True)
    job=ROOT/("job-"+str(time.time_ns())+"-"+secrets.token_hex(3))
    job.mkdir(mode=0o700)
    try:
        size,digest=spool(stream,job/"brief.txt",limit)
        db=sqlite3.connect(job/"catalog.db")
        count=0; research=[]; projects=0; truncated=0; research_deferred=0
        try:
            db.executescript("""
            CREATE VIRTUAL TABLE passages USING fts5(body);
            CREATE TABLE products(id INTEGER PRIMARY KEY,kind TEXT NOT NULL,title TEXT NOT NULL,UNIQUE(kind,title));
            CREATE TABLE directives(id INTEGER PRIMARY KEY,kind TEXT NOT NULL,title TEXT NOT NULL,passage_id INTEGER NOT NULL);
            """)
            # Sized readline prevents arbitrarily long lines from consuming RAM.
            # Every fragment is retained verbatim in brief.txt and indexed in order.
            with (job/"brief.txt").open(encoding="utf-8",errors="strict",newline="") as src:
                continuation=False
                while True:
                    fragment=src.readline(CHUNK)
                    if not fragment: break
                    count+=1
                    db.execute("INSERT INTO passages(rowid,body) VALUES(?,?)",(count,fragment))
                    complete=fragment.endswith(("\n","\r")) or len(fragment)<CHUNK
                    m=DIRECTIVE.fullmatch(fragment.rstrip("\r\n")) if complete and not continuation else None
                    continuation=not complete
                    if m:
                        kind,title=m.group(1).lower(),m.group(2).strip()
                        if title:
                            db.execute("INSERT INTO directives(kind,title,passage_id) VALUES(?,?,?)",(kind,title,count))
                            if kind=="research":
                                if len(research)<5 and title not in research: research.append(title)
                                elif title not in research: research_deferred+=1
                            elif not db.execute("SELECT 1 FROM products WHERE kind=? AND title=?",(kind,title)).fetchone():
                                if projects<max_products:
                                    db.execute("INSERT INTO products(kind,title) VALUES(?,?)",(kind,title)); projects+=1
                                else: truncated+=1
                    if count%256==0:
                        db.commit()
                        if shutil.disk_usage(job).free<128*MIB: raise ValueError("Storage reserve reached while indexing")
            if not projects:
                db.execute("INSERT INTO products(kind,title) VALUES('project','Bubbles product workspace')"); projects=1
            db.commit()
            if db.execute("PRAGMA quick_check").fetchone()[0]!="ok": raise RuntimeError("Catalog integrity check failed")
            products=job/"products"; products.mkdir()
            for pid,kind,title in db.execute("SELECT id,kind,title FROM products ORDER BY id"):
                if shutil.disk_usage(job).free<128*MIB: raise ValueError("Storage reserve reached while building")
                d=products/f"{pid:06d}"; d.mkdir()
                page=render(title,kind)
                (d/"index.html").write_text(page,encoding="utf-8")
                plan={"id":pid,"kind":kind,"title":title,"status":"local_scaffold","requirements_source":"../../brief.txt","research_source":"../../research.json","tasks":["Identify audience and requirements","Review reference evidence","Implement missing functionality","Verify before any release"]}
                if kind=="business": plan["business_validation"]=["Validate customer demand","Estimate costs with evidence","Review legal and licensing needs","No business has been registered"]
                write_json(d/"project.json",plan)
            # Re-read every emitted file before reporting completion.
            for pid,kind,title in db.execute("SELECT id,kind,title FROM products ORDER BY id"):
                d=products/f"{pid:06d}"
                if (d/"index.html").read_text()!=render(title,kind) or json.loads((d/"project.json").read_text())["id"]!=pid: raise RuntimeError("Build readback failed")
        finally:
            db.close()
        results=[lookup(x) if online else {"query":x,"status":"not_sent_offline"} for x in research]
        write_json(job/"research.json",results)
        result={"job":job.name,"path":str(job),"input_bytes":size,"sha256":digest,"indexed_fragments":count,"products_built":projects,"product_directives_deferred":truncated,"research_directives_deferred":research_deferred,"first_preview":"products/000001/index.html","status":"local_scaffolds_verified","limitations":"Rule-based alpha; no general-language implementation, external publishing or production readiness claim."}
        write_json(job/"receipt.json",result)
        return result
    except BaseException:
        # Preserve original input and partial files for diagnosis; no completed receipt.
        (job/"INCOMPLETE").touch()
        raise

class LimitedBody:
    def __init__(self,stream,n): self.stream=stream; self.remaining=n
    def read(self,n):
        if not self.remaining: return b""
        b=self.stream.read(min(n,self.remaining))
        if not b: raise ValueError("Incomplete request body")
        self.remaining-=len(b)
        return b

UI="""<!doctype html><meta charset=utf-8><meta name=viewport content="width=device-width,initial-scale=1"><title>Bubbles Product Compiler</title><style>body{background:#101827;color:#eef4ff;font:16px system-ui;margin:auto;max-width:850px;padding:18px}textarea{width:100%;height:48vh;box-sizing:border-box;background:#192338;color:white;padding:12px;font:16px system-ui}button{padding:14px 24px;margin:12px 0}pre{white-space:pre-wrap;overflow-wrap:anywhere}a{color:#9cceff}</style><h1>Bubbles Product Compiler</h1><p>Paste instructions or a whole document. Enter builds; Shift+Enter adds a line. Use website:, business:, project: or research: on separate lines for explicit outputs.</p><textarea id=t placeholder="Paste project instructions here"></textarea><br><button id=b>Compile locally</button><label><input id=w type=checkbox> Look up explicit research: lines on Wikipedia (sends those terms externally)</label><pre id=o></pre><a id=p hidden>Open first local prototype</a><script>const t=document.querySelector('#t'),b=document.querySelector('#b'),o=document.querySelector('#o'),p=document.querySelector('#p'),w=document.querySelector('#w');async function build(){if(b.disabled||!t.value.trim())return;b.disabled=true;p.hidden=true;o.textContent='Compiling locally...';try{const r=await fetch(location.pathname+'build',{method:'POST',headers:{'Content-Type':'text/plain;charset=utf-8','X-Bubbles-Local':'1','X-Research':w.checked?'1':'0'},body:t.value});const j=await r.json();o.textContent=JSON.stringify(j,null,2);if(r.ok){p.href=location.pathname+'preview/'+j.job+'/000001';p.hidden=false}}catch(e){o.textContent=String(e)}finally{b.disabled=false}}b.onclick=build;t.addEventListener('keydown',e=>{if(e.key==='Enter'&&!e.shiftKey&&!e.isComposing){e.preventDefault();build()}})</script>"""

def serve(limit,max_products,port):
    token=secrets.token_urlsafe(24)
    prefix="/"+token+"/"
    class Handler(BaseHTTPRequestHandler):
        def log_message(self,*args): pass
        def send_data(self,status,data,kind):
            if isinstance(data,str): data=data.encode()
            self.send_response(status); self.send_header("Content-Type",kind); self.send_header("Content-Length",str(len(data)))
            self.send_header("Cache-Control","no-store"); self.send_header("Referrer-Policy","no-referrer"); self.send_header("X-Content-Type-Options","nosniff")
            self.send_header("Content-Security-Policy","default-src 'none'; style-src 'unsafe-inline'; script-src 'unsafe-inline'; connect-src 'self'; frame-ancestors 'none'; base-uri 'none'")
            self.end_headers(); self.wfile.write(data)
        def do_GET(self):
            if self.path==prefix: return self.send_data(200,UI,"text/html; charset=utf-8")
            m=re.fullmatch(re.escape(prefix)+r"preview/(job-\d+-[0-9a-f]{6})/(\d{6})",self.path)
            if m:
                job=ROOT/m[1]; f=job/"products"/m[2]/"index.html"
                if (job/"receipt.json").is_file() and f.is_file(): return self.send_data(200,f.read_bytes(),"text/html; charset=utf-8")
            self.send_data(404,"Not found","text/plain")
        def do_POST(self):
            origin="http://127.0.0.1:"+str(self.server.server_port)
            if self.path!=prefix+"build" or self.headers.get("Origin")!=origin or self.headers.get("X-Bubbles-Local")!="1":
                return self.send_data(403,"Forbidden","text/plain")
            try:
                n=int(self.headers.get("Content-Length","0"))
                if not 0<n<=limit: raise ValueError("Input size outside configured allowance")
                self.connection.settimeout(60)
                result=compile_stream(LimitedBody(self.rfile,n),limit,max_products,self.headers.get("X-Research")=="1")
                self.send_data(200,json.dumps(result),"application/json")
            except Exception as e:
                self.send_data(400,json.dumps({"error":str(e),"status":"not_completed"}),"application/json")
    with HTTPServer(("127.0.0.1",port),Handler) as server:
        print("OPEN ON THIS PHONE: http://127.0.0.1:"+str(server.server_port)+prefix,flush=True)
        server.serve_forever()

def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--max-mib",type=int,default=64)
    parser.add_argument("--max-products",type=int,default=100)
    sub=parser.add_subparsers(dest="cmd",required=True)
    p=sub.add_parser("build"); p.add_argument("file"); p.add_argument("--online",action="store_true")
    p=sub.add_parser("serve"); p.add_argument("--port",type=int,default=8765)
    p=sub.add_parser("search"); p.add_argument("job"); p.add_argument("query")
    a=parser.parse_args()
    if not 1<=a.max_mib<=4096 or not 1<=a.max_products<=50000: parser.error("Invalid resource limits")
    if a.cmd=="serve": serve(a.max_mib*MIB,a.max_products,a.port)
    elif a.cmd=="build":
        if a.file=="-": result=compile_stream(sys.stdin.buffer,a.max_mib*MIB,a.max_products,a.online)
        else:
            with open(a.file,"rb") as f: result=compile_stream(f,a.max_mib*MIB,a.max_products,a.online)
        print(json.dumps(result,indent=2))
    else:
        if not re.fullmatch(r"job-\d+-[0-9a-f]{6}",a.job): parser.error("Use job ID from receipt")
        terms=re.findall(r"\w+",a.query)[:20]
        if not terms: parser.error("Search needs words")
        query=" OR ".join('"'+w+'"' for w in terms)
        path=ROOT/a.job/"catalog.db"
        with sqlite3.connect(path.as_uri()+"?mode=ro",uri=True) as db:
            for row in db.execute("SELECT rowid,snippet(passages,0,'[',']','...',24) FROM passages WHERE passages MATCH ? ORDER BY rank LIMIT 20",(query,)):
                print(json.dumps({"passage":row[0],"excerpt":row[1]},ensure_ascii=False))
if __name__=="__main__":
    main()
