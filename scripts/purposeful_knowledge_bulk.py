#!/usr/bin/env python3
"""Bubbles bulk public research worker, v1. Python stdlib; uses existing intake.py.
Run from ~/BubblesIntake. No external AI, secrets, private queries or paid APIs.
"""
import argparse, hashlib, html, importlib.util, json, re, sqlite3, time, tempfile
from pathlib import Path
from urllib.error import HTTPError
from urllib.parse import quote

HOME=Path.home()
ROOT=HOME/".bubbles-purposeful-intake"
CONTACT="https://quantaphi.org"
PROVIDERS=("wikipedia","europepmc","crossref","stackexchange")
# Public educational topics only. Each line is a separate query.
TOPICS="""logic
relation
integer
binary
parity
hexadecimal
energy
protocol
brain
knowledge
database
indexing
information retrieval
inverted index
character n gram
tokenization
finite automaton
formal language
grammar
syntax
semantics
symbolic artificial intelligence
knowledge representation
knowledge graph
ontology
deductive reasoning
inductive reasoning
abductive reasoning
rule induction
program synthesis
term rewriting
unification
constraint satisfaction
predicate logic
propositional logic
set theory
number theory
arithmetic
addition
multiplication
division
subtraction
binary arithmetic
Boolean algebra
modular arithmetic
prime numbers
factorization
fractions
decimal notation
numeral system
positional notation
place value
algebra
linear algebra
matrix multiplication
geometry
trigonometry
calculus
differential equation
probability
statistics
Bayesian inference
information theory
entropy
graph theory
combinatorics
recursion
dynamic programming
sorting algorithm
search algorithm
hash table
trie
suffix array
B tree
Bloom filter
compression
lossless compression
data structure
abstract data type
computer memory
random access memory
virtual memory
memory address
cache memory
flash memory
solid state drive
SQLite
SQL
database normalization
database index
transaction isolation
write ahead logging
distributed database
data integrity
checksum
hash function
digital signature
public key cryptography
cryptographic protocol
computer architecture
central processing unit
instruction set
machine code
assembly language
compiler
interpreter
operating system
Linux
Android
Termux
Python programming
Java programming
JavaScript
network protocol
internet protocol
HTTP
HTTPS
DNS
TCP
UDP
packet switching
fiber optics
radio frequency
electromagnetic wave
digital modulation
signal processing
Fourier transform
sampling theorem
error correction
computer network
web crawler
web indexing
search engine
web archive
semantic web
natural language processing
language acquisition
morphology
phonetics
linguistics
sentence segmentation
word sense disambiguation
named entity recognition
text summarization
Markov chain
pattern recognition
machine learning
reinforcement learning
neural network
cognitive science
working memory
long term memory
synapse
neuron
neuroplasticity
physics
mechanics
thermodynamics
electromagnetism
electric charge
electric current
voltage
resistance
capacitance
inductance
semiconductor
transistor
integrated circuit
quantum computing
quantum mechanics
quantum information
qubit
quantum gate
quantum entanglement
quantum superposition
quantum error correction
proton
electron
neutron
hydrogen
atomic nucleus
atomic structure
ion
ion transport
protonic memory
ferroelectricity
materials science
crystal lattice
solid state physics
chemistry
chemical bond
periodic table
molecule
electrochemistry
battery
solar cell
renewable energy
robotics
kinematics
robot simulation
control theory
feedback control
sensor
actuator
computer vision
speech recognition
speech synthesis
electronics
microcontroller
embedded system
ESP32
Bluetooth
Wi-Fi
open source software
scientific method
reproducibility
measurement uncertainty
dimensional analysis
units of measurement
scientific notation
peer review
data provenance
citation
digital library
information science
knowledge management
blockchain
distributed ledger
Bitcoin protocol
consensus algorithm
peer to peer network
""".strip().splitlines()

def intake_module():
    path=Path(__file__).resolve().with_name("intake.py")
    spec=importlib.util.spec_from_file_location("bubbles_intake",path)
    if not path.is_file() or spec is None or spec.loader is None:
        raise RuntimeError("Place this script beside intake.py in BubblesIntake")
    m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m)
    return m

def norm(t):
    return " ".join(t.casefold().split())

def terms(t):
    return set(re.findall(r"[a-z0-9]+",norm(t)))

def relevant(topic,title,content):
    wanted=terms(topic)
    return bool(wanted) and wanted<=terms(title+" "+content) and bool(wanted&terms(title))

def queue(db):
    db.executescript("""
    CREATE TABLE IF NOT EXISTS bulk_jobs(topic TEXT NOT NULL, provider TEXT NOT NULL,
       priority INTEGER NOT NULL, state TEXT NOT NULL DEFAULT 'queued',
       attempts INTEGER NOT NULL DEFAULT 0, next_try REAL NOT NULL DEFAULT 0,
       note TEXT NOT NULL DEFAULT '', PRIMARY KEY(topic,provider));
    CREATE TABLE IF NOT EXISTS bulk_metadata(doi TEXT PRIMARY KEY, title TEXT NOT NULL,
       publisher TEXT, year TEXT, url TEXT NOT NULL, retrieved REAL NOT NULL);
    CREATE TABLE IF NOT EXISTS bulk_metadata_topics(doi TEXT, topic TEXT,PRIMARY KEY(doi,topic));
    """)
    db.commit()

def seed(db,vocab):
    # Do not export arbitrary private vocabulary. Only the public list is queued.
    jobs=[]
    for topic in dict.fromkeys(norm(t) for t in TOPICS):
        priority=sum(int(vocab.get(w,0)) for w in terms(topic))
        for provider in PROVIDERS:
            jobs.append((topic,provider,priority))
    with db:
        db.executemany("INSERT OR IGNORE INTO bulk_jobs(topic,provider,priority) VALUES(?,?,?)",jobs)
        db.executemany("UPDATE bulk_jobs SET priority=? WHERE topic=? AND provider=?",[(p,t,s) for t,s,p in jobs])

def fetch(intake,topic,provider,get=None):
    get=get or intake.request
    if provider=="wikipedia":
        r=get("https://en.wikipedia.org/w/api.php",{"action":"query","generator":"search","gsrsearch":topic,
            "gsrnamespace":0,"gsrlimit":3,"prop":"extracts|info|pageprops","exintro":1,"explaintext":1,
            "exlimit":3,"format":"json","formatversion":2},CONTACT)
        for p in r.get("query",{}).get("pages",[]):
            if p.get("pageid") and p.get("extract") and "disambiguation" not in p.get("pageprops",{}):
                yield ("Wikipedia","https://en.wikipedia.org/?curid="+str(p["pageid"]),p.get("title",""),p["extract"],"CC BY-SA; see source history")
    elif provider=="europepmc":
        r=get("https://www.ebi.ac.uk/europepmc/webservices/rest/search",{"query":'TITLE:"'+topic+'" AND OPEN_ACCESS:Y',
            "resultType":"core","format":"json","pageSize":3},CONTACT)
        for p in r.get("resultList",{}).get("result",[]):
            if p.get("id") and p.get("source") and p.get("abstractText"):
                yield ("Europe PMC","https://europepmc.org/article/"+quote(str(p["source"]),safe="")+"/"+quote(str(p["id"]),safe=""),
                    p.get("title",""),intake.plain(p["abstractText"]),"Open access record; see article license")
    elif provider=="crossref":
        r=get("https://api.crossref.org/works",{"query.title":topic,"rows":5,"select":"DOI,title,publisher,published,URL"},CONTACT)
        for p in r.get("message",{}).get("items",[]):
            title=(p.get("title") or [""])[0]
            year=(p.get("published") or {}).get("date-parts",[[None]])[0][0]
            if p.get("DOI") and relevant(topic,title,""):
                yield ("metadata",p["DOI"],title,p.get("publisher",""),str(year or ""))
    elif provider=="stackexchange":
        # Search technical questions with accepted answers. Import the question,
        # clearly labelled as a question, not as established knowledge.
        r=get("https://api.stackexchange.com/2.3/search/advanced",{"site":"stackoverflow","q":topic,
            "accepted":"true","min":2,"sort":"votes","order":"desc","pagesize":3,"filter":"withbody"},CONTACT)
        if r.get("backoff"):
            raise RuntimeError("Provider requested backoff: "+str(r["backoff"]))
        for p in r.get("items",[]):
            if p.get("link") and p.get("body") and p.get("title"):
                owner=(p.get("owner") or {}).get("display_name","unknown")
                yield ("Stack Overflow question",p["link"],html.unescape(p["title"]),
                    "Technical question (not an answer): "+intake.plain(p["body"]),
                    str(p.get("content_license","See source license"))+"; author: "+html.unescape(owner))
    else:
        raise ValueError("Unknown provider")

def store_item(db,intake,topic,item):
    if item[0]=="metadata":
        _,doi,title,publisher,year=item
        with db:
            n=db.execute("INSERT OR IGNORE INTO bulk_metadata VALUES(?,?,?,?,?,?)",
                (doi,title,publisher,year,"https://doi.org/"+doi,time.time())).rowcount
            db.execute("INSERT OR IGNORE INTO bulk_metadata_topics VALUES(?,?)",(doi,topic))
        return n,0
    provider,url,title,content,license_note=item
    if not relevant(topic,title,content):
        return 0,0
    # Existing storage schema and character-group index remain compatible.
    anchor=max(terms(topic)&terms(title+" "+content),key=len)
    added=intake.store(db,anchor,item)
    digest=hashlib.sha256((title[:500]+"\n"+content.strip()[:12000]).encode()).hexdigest()
    with db:
        if db.execute("SELECT 1 FROM documents WHERE digest=?",(digest,)).fetchone():
            db.execute("INSERT OR IGNORE INTO matches VALUES(?,?)",(topic,digest))
            if provider=="Stack Overflow question":
                db.execute("UPDATE documents SET status='technical_question_not_evidence' WHERE digest=?",(digest,))
    return 0,int(added)

def size(path):
    return sum(p.stat().st_size for p in [path,Path(str(path)+"-wal"),Path(str(path)+"-shm")] if p.exists())

def status(db):
    for name in ("documents","matches","tokens","groups_index","bulk_metadata"):
        print(name,db.execute("SELECT count(*) FROM "+name).fetchone()[0])
    print("RESEARCH JOBS:",db.execute("SELECT state,count(*) FROM bulk_jobs GROUP BY state").fetchall())
    print("INTEGRITY:",db.execute("PRAGMA quick_check").fetchone()[0])

def run(db,intake,path,budget,cap,delay):
    requests=0
    for _ in range(budget):
        if size(path)>=cap:
            print("STOP: storage budget reached");break
        job=db.execute("SELECT topic,provider,attempts FROM bulk_jobs WHERE state IN ('queued','retry') AND next_try<=? ORDER BY attempts,priority DESC,topic,provider LIMIT 1",(time.time(),)).fetchone()
        if not job:
            print("No eligible jobs. Retry jobs may be cooling down.");break
        topic,provider,attempts=job
        docs=meta=0;requests+=1
        try:
            for item in fetch(intake,topic,provider):
                if size(path)>=cap:break
                a,b=store_item(db,intake,topic,item);meta+=a;docs+=b
            if size(path)>=cap:
                print("STOP: storage budget reached; job remains resumable");break
            with db:
                db.execute("UPDATE bulk_jobs SET state='done',attempts=attempts+1,note=? WHERE topic=? AND provider=?",
                    (f"new_docs={docs} new_metadata={meta}",topic,provider))
            print(topic,provider,"NEW DOCS",docs,"METADATA",meta,flush=True)
        except (OSError,ValueError,KeyError,TypeError,RuntimeError) as e:
            cooldown=min(86400,300*2**min(attempts,8))
            if isinstance(e,HTTPError) and e.code==429:
                raw=e.headers.get("Retry-After","")
                if raw.isdigit():cooldown=max(cooldown,int(raw))
            with db:
                db.execute("UPDATE bulk_jobs SET state=?,attempts=attempts+1,next_try=?,note=? WHERE topic=? AND provider=?",
                    ("failed" if attempts>=4 else "retry",time.time()+cooldown,str(e)[:200],topic,provider))
                if isinstance(e,HTTPError) and e.code in (429,503) or "backoff" in str(e).lower():
                    db.execute("UPDATE bulk_jobs SET next_try=max(next_try,?) WHERE provider=? AND state IN ('queued','retry')",(time.time()+cooldown,provider))
            print(topic,provider,"RETRY/FAILED",str(e)[:150],flush=True)
        time.sleep(delay)
    print("REQUESTS ATTEMPTED:",requests)
    status(db)

def selftest(intake):
    assert relevant("binary arithmetic","Binary arithmetic","numbers")
    assert not relevant("binary arithmetic","Binary","unrelated")
    assert len(set(TOPICS))>150
    with tempfile.TemporaryDirectory() as d:
        db=intake.connect(Path(d)/"test.db")
        queue(db);seed(db,{"binary":100})
        n=db.execute("SELECT count(*) FROM bulk_jobs").fetchone()[0]
        seed(db,{"binary":100})
        assert db.execute("SELECT count(*) FROM bulk_jobs").fetchone()[0]==n
        assert db.execute("SELECT priority FROM bulk_jobs WHERE topic='binary' LIMIT 1").fetchone()[0]==100
        item=("Wikipedia","https://example.org","Binary arithmetic","Binary arithmetic represents numbers using two distinct digits. "*4,"test")
        assert store_item(db,intake,"binary arithmetic",item)==(0,1)
        assert store_item(db,intake,"binary arithmetic",item)==(0,0)
        assert store_item(db,intake,"unrelated",item)==(0,0)
        assert store_item(db,intake,"binary",("metadata","10.0/test","Binary","test","2020"))==(1,0)
        assert db.execute("SELECT count(*) FROM documents").fetchone()[0]==1
        assert db.execute("SELECT count(*) FROM groups_index").fetchone()[0]>0
        assert db.execute("PRAGMA quick_check").fetchone()[0]=="ok"
        db.close()
    print("PASS: 12 offline checks; no live network")

def main():
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument("mode",choices=["run","status","selftest","topics"])
    ap.add_argument("--requests",type=int,default=100)
    ap.add_argument("--max-mb",type=int,default=250)
    ap.add_argument("--delay",type=float,default=2)
    ap.add_argument("--source",action="append",default=[])
    a=ap.parse_args()
    if not 1<=a.requests<=2000 or not 10<=a.max_mb<=4096 or not 2<=a.delay<=120:
        ap.error("requests 1-2000; max-mb 10-4096; delay 2-120 seconds")
    intake=intake_module()
    if a.mode=="selftest":selftest(intake);return
    if a.mode=="topics":print("\n".join(TOPICS));return
    ROOT.mkdir(mode=0o700,exist_ok=True)
    path=ROOT/"knowledge.db"
    # Advisory lock prevents duplicate concurrent batch workers (Termux/Linux).
    import fcntl
    with (ROOT/"bulk.lock").open("a") as lock:
        try:fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
        except BlockingIOError:ap.error("Another bulk worker is active")
        db=intake.connect(path)
        try:
            queue(db)
            if a.mode=="status":status(db);return
            paths=intake.sources(a.source)
            vocab=intake.read_vocab(paths) if paths else {}
            print("LOCAL SOURCES:",len(paths),"PUBLIC TOPICS:",len(TOPICS))
            seed(db,vocab)
            run(db,intake,path,a.requests,a.max_mb*1024*1024,a.delay)
        finally:db.close()

if __name__=="__main__":main()
