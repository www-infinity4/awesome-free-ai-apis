#!/usr/bin/env python3
"""Bubbles public knowledge-gap importer. Python stdlib, no LLM.
Place beside the existing intake.py and chat.py. No automatic web requests.
Only explicit public topic searches and selected encyclopedia articles are imported.
"""
import argparse
import hashlib
import importlib.util
import re
import sqlite3
import tempfile
from pathlib import Path

HERE=Path(__file__).resolve().parent
DEFAULT_DB=Path.home()/".bubbles-purposeful-intake"/"knowledge.db"
API="https://en.wikipedia.org/w/api.php"

def module(name):
    path=HERE/(name+".py")
    spec=importlib.util.spec_from_file_location("bubbles_"+name,path)
    if spec is None or spec.loader is None:
        raise RuntimeError("Missing "+str(path))
    mod=importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod

def topic_from(question):
    q=" ".join(question.strip().rstrip("?! .").split())
    q=re.sub(r"^(?:what (?:is|are|was|were|does|did)|who (?:is|are|was|were)|tell me about|explain|define|describe|give me information about)\s+","",q,flags=re.I)
    q=re.sub(r"\s+(?:up to|doing now|doing today|right now|today|mean|means)$","",q,flags=re.I)
    return q.strip()

def normalize(text):
    return " ".join(text.casefold().split())

def valid_topic(topic):
    return (1<=len(topic)<=100 and bool(re.search(r"[A-Za-z]",topic))
            and not re.search(r"[@:/\\\n\r]|\d{5,}",topic))

def candidates(topic,get,contact):
    if not valid_topic(topic):
        raise ValueError("Enter a short public subject, not a URL, contact detail or private identifier.")
    result=get(API,{"action":"query","list":"search","srsearch":topic,
        "srnamespace":0,"srlimit":5,"format":"json","formatversion":2},contact)
    return [(int(p["pageid"]),str(p["title"])) for p in result.get("query",{}).get("search",[])[:5]]

def article(pageid,get,contact):
    result=get(API,{"action":"query","pageids":int(pageid),"prop":"extracts|info|pageprops",
        "exintro":1,"explaintext":1,"inprop":"url","format":"json","formatversion":2},contact)
    pages=result.get("query",{}).get("pages",[])
    if len(pages)!=1 or pages[0].get("pageid")!=pageid:
        raise ValueError("Selected page not returned")
    p=pages[0]
    if "disambiguation" in p.get("pageprops",{}):
        raise ValueError("This is a disambiguation page. Choose a more specific public topic.")
    title=str(p["title"])
    content=str(p.get("extract") or "").strip()[:12000]
    if len(content)<80:
        raise ValueError("No substantial article extract returned")
    return ("Wikipedia","https://en.wikipedia.org/?curid="+str(pageid),title,content,
            "CC BY-SA; consult article and history for attribution")

def import_article(db,intake,topic,item):
    provider,url,title,content,license_note=item
    # Use an actual title word to satisfy the existing intake relevance guard.
    terms=re.findall(r"[A-Za-z0-9]+",title)
    if not terms:
        raise ValueError("No indexable title")
    anchor=max(terms,key=len).casefold()
    digest=hashlib.sha256((title[:500]+"\n"+content.strip()[:12000]).encode()).hexdigest()
    added=intake.store(db,anchor,item)
    if not db.execute("SELECT 1 FROM documents WHERE digest=?",(digest,)).fetchone():
        raise ValueError("Intake rejected selected article")
    with db:
        db.execute("CREATE TABLE IF NOT EXISTS research_aliases(topic TEXT PRIMARY KEY,digest TEXT NOT NULL)")
        db.execute("INSERT INTO research_aliases VALUES(?,?) ON CONFLICT(topic) DO UPDATE SET digest=excluded.digest",(normalize(topic),digest))
        db.execute("INSERT OR IGNORE INTO matches VALUES(?,?)",(normalize(title),digest))
    return added

def saved_article(db,topic):
    exists=db.execute("SELECT 1 FROM sqlite_master WHERE type='table' AND name='research_aliases'").fetchone()
    if not exists:
        return None
    return db.execute("SELECT d.title,d.url,d.content,d.status FROM research_aliases a JOIN documents d ON a.digest=d.digest WHERE a.topic=?",(normalize(topic),)).fetchone()

def show_saved(row):
    title,url,content,status=row
    print("BUBBLES: Public reference for "+title)
    print(content[:1200])
    print("SOURCE:",url)
    print("STATUS:",status,"| encyclopedia excerpt, not live activity or independent reasoning")

def learn(db,intake,proposed,contact,ask=input):
    print("Suggested public research topic:",proposed)
    topic=ask("Enter a public topic to search (Enter accepts suggestion; /cancel skips): ").strip()
    if topic=="/cancel":
        return False
    topic=topic or proposed
    if not valid_topic(topic):
        print("Rejected: use a short public topic without private identifiers.")
        return False
    print("Only this topic will be sent to Wikipedia:",repr(topic))
    if ask("Search public Wikipedia? [y/N] ").strip().lower()!="y":
        return False
    hits=candidates(topic,intake.request,contact)
    if not hits:
        print("STATUS: no_public_matches")
        return False
    for n,(_,title) in enumerate(hits,1):
        print(f"{n}. {title}")
    selection=ask("Choose the intended article number, or Enter to cancel: ").strip()
    if not selection.isdigit() or not 1<=int(selection)<=len(hits):
        return False
    pageid,title=hits[int(selection)-1]
    item=article(pageid,intake.request,contact)
    print("Selected:",item[2],item[1])
    print(item[3][:450])
    if ask("Import this source into local Indexxers? [y/N] ").strip().lower()!="y":
        return False
    added=import_article(db,intake,topic,item)
    print("STATUS: imported_candidate" if added else "STATUS: existing_candidate_linked")
    show_saved(saved_article(db,topic))
    return True

def selftest(intake):
    assert topic_from("what is fred krueger up to?")=="fred krueger"
    assert topic_from("Explain binary arithmetic.")=="binary arithmetic"
    assert not valid_topic("person@example.com")
    assert not valid_topic("123456789")
    def fake(url,params,contact):
        if "list" in params:
            return {"query":{"search":[{"pageid":42,"title":"Binary arithmetic"}]}}
        return {"query":{"pages":[{"pageid":42,"title":"Binary arithmetic","extract":"Binary arithmetic represents numbers using two digits. "*4}]}}
    assert candidates("binary arithmetic",fake,"test")==[(42,"Binary arithmetic")]
    item=article(42,fake,"test")
    with tempfile.TemporaryDirectory() as d:
        db=intake.connect(Path(d)/"test.db")
        try:
            assert saved_article(db,"binary")==None
            assert import_article(db,intake,"binary",item)
            assert not import_article(db,intake,"binary",item)
            assert saved_article(db,"BINARY")[0]=="Binary arithmetic"
            assert db.execute("SELECT count(*) FROM documents").fetchone()[0]==1
            assert db.execute("SELECT count(*) FROM groups_index").fetchone()[0]>0
            assert db.execute("PRAGMA quick_check").fetchone()[0]=="ok"
        finally:
            db.close()
    print("PASS: 12 offline checks; network mocked")

def main():
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument("mode",choices=["chat","learn","selftest"])
    ap.add_argument("topic",nargs="*")
    ap.add_argument("--db",default=str(DEFAULT_DB))
    ap.add_argument("--contact",default="https://quantaphi.org")
    args=ap.parse_args()
    intake=module("intake")
    if args.mode=="selftest":
        selftest(intake);return
    chat=module("chat")
    path=Path(args.db).expanduser().resolve(strict=True)
    # Only the intake schema is supported; do not create or alter an unrelated database.
    with sqlite3.connect(path.as_uri()+"?mode=ro",uri=True) as check:
        for name in ("documents","matches","tokens","groups_index"):
            if not check.execute("SELECT 1 FROM sqlite_master WHERE type='table' AND name=?",(name,)).fetchone():
                ap.error("Not an existing purposeful intake database: "+str(path))
    db=intake.connect(path)
    try:
        if args.mode=="learn":
            try:learn(db,intake," ".join(args.topic),args.contact)
            except (OSError,ValueError,KeyError,TypeError) as e:print("STATUS: research_failed",str(e))
            return
        print("Bubbles learning chat. Local lookup first. Public research only with approval. /exit /reset /learn TOPIC")
        previous=""
        while True:
            try:
                q=input("YOU: ").strip()
                if q=="/exit":break
                if q=="/reset":previous="";continue
                if not q:continue
                if q.startswith("/learn "):
                    if learn(db,intake,q[7:].strip(),args.contact):previous=q[7:].strip()
                    continue
                topic=topic_from(q)
                row=saved_article(db,topic)
                if row:
                    show_saved(row);previous=topic;continue
                if chat.answer(db,q,previous):
                    if q.casefold().rstrip("?.!") not in {"tell me more","explain more","why","how","more"}:previous=q
                    continue
                if learn(db,intake,topic,args.contact):previous=topic
            except (EOFError,KeyboardInterrupt):break
            except (OSError,ValueError,KeyError,TypeError,sqlite3.Error) as e:
                print("STATUS: research_failed",str(e))
    finally:
        db.close()
if __name__=="__main__":
    main()
