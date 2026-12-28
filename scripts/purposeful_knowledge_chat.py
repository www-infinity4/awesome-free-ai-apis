#!/usr/bin/env python3
"""Read-only evidence conversation over the purposeful intake database.
No network, LLM, calculator, database writes, or generated factual claims.
"""
import argparse
import re
import sqlite3
import tempfile
from pathlib import Path

STOP=set("a an the and or of in to for from with is are was were be been being what which who how why when where can could would should do does did tell me about explain please define you your it its this that these those more".split())
WORD=re.compile(r"[^\W_]+(?:[-'][^\W_]+)*",re.UNICODE)
SENTENCE=re.compile(r"(?<=[.!?])\s+|\n+")

def words(text):
    return {w.casefold() for w in WORD.findall(text) if w.casefold() not in STOP}

def open_db(path):
    db=sqlite3.connect(Path(path).expanduser().resolve(strict=True).as_uri()+"?mode=ro",uri=True)
    db.execute("PRAGMA query_only=ON")
    return db

def lookup(db, query, previous="", limit=3):
    # Do not silently treat an unrelated question as the prior topic.
    if query.strip().casefold().rstrip("?.!") in {"tell me more","explain more","why","how","more"}:
        query=previous
    q=words(query)
    if not q or len(q)>30:
        return []
    ranked=[]
    for digest,title,url,content,status in db.execute("SELECT digest,title,url,content,status FROM documents"):
        title_words=words(title)
        for s in SENTENCE.split(content):
            s=s.strip()
            if not 45<=len(s)<=900:
                continue
            sw=words(s)
            hit=q&sw
            # Require all substantive terms in the sentence, not just somewhere in the document.
            if hit!=q:
                continue
            # Prefer relevant titles and reasonably focused sentences.
            score=4*len(hit)+2*len(q&title_words)+len(hit)/max(1,len(sw))
            ranked.append((score,digest,s,title,url,status))
    ranked.sort(key=lambda x:(-x[0],x[1],x[2]))
    out=[]; seen=set(); used=set()
    for score,digest,s,title,url,status in ranked:
        normalized=" ".join(s.casefold().split())
        if normalized in seen or digest in used:
            continue
        seen.add(normalized);used.add(digest)
        out.append((s,title,url,status))
        if len(out)>=limit:
            break
    return out

def answer(db,query,previous=""):
    hits=lookup(db,query,previous)
    if not hits:
        print("BUBBLES: I do not have a source sentence matching all the important words in that question.")
        print("STATUS: knowledge_gap")
        return False
    for n,(sentence,title,url,status) in enumerate(hits,1):
        print(f"BUBBLES [{n}]: {sentence}")
        print(f"SOURCE [{n}]: {title} | {url} | {status}")
    print("STATUS: source_excerpt_unverified; EVIDENCE:",len(hits))
    return True

def selftest():
    with tempfile.TemporaryDirectory() as d:
        path=Path(d)/"fixture.db"
        with sqlite3.connect(path) as db:
            db.execute("CREATE TABLE documents(digest TEXT,title TEXT,url TEXT,content TEXT,status TEXT)")
            db.executemany("INSERT INTO documents VALUES(?,?,?,?,?)",[
                ("a","Binary","https://example.org/a","Binary arithmetic represents numbers using two distinct digits.", "candidate_unverified"),
                ("b","Energy","https://example.org/b","Energy is a physical quantity that can be transferred between systems.", "candidate_unverified")])
        before=path.read_bytes()
        with open_db(path) as db:
            assert lookup(db,"What is binary?")
            assert lookup(db,"Explain binary arithmetic")
            assert not lookup(db,"binary energy")
            assert not lookup(db,"unrelated unicorn")
            assert lookup(db,"Tell me more","binary")
            assert not lookup(db,"8 times 6")
            assert db.execute("PRAGMA query_only").fetchone()[0]==1
        assert before==path.read_bytes()
    print("PASS: 8 offline checks")

def main():
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument("mode",choices=["chat","ask","selftest"])
    ap.add_argument("question",nargs="*")
    ap.add_argument("--db",default=str(Path.home()/".bubbles-purposeful-intake"/"knowledge.db"))
    a=ap.parse_args()
    if a.mode=="selftest":
        selftest();return
    with open_db(a.db) as db:
        if a.mode=="ask":
            answer(db," ".join(a.question));return
        previous=""
        print("Bubbles: local evidence retrieval only. /exit or /reset.")
        while True:
            try:q=input("YOU: ").strip()
            except (EOFError,KeyboardInterrupt):break
            if q=="/exit":break
            if q=="/reset":previous="";continue
            if not q:continue
            if answer(db,q,previous) and q.casefold().rstrip("?.!") not in {"tell me more","explain more","why","how","more"}:
                previous=q
if __name__=="__main__":
    main()
