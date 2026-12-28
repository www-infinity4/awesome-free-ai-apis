#!/usr/bin/env python3
"""Bubbles bulk public research worker, v2 (parallel retrieval). Python stdlib; uses existing intake.py.
Run from ~/BubblesIntake. No external AI, secrets, private queries or paid APIs.
"""
import argparse, hashlib, html, importlib.util, json, re, sqlite3, time, tempfile
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor, wait, FIRST_COMPLETED
from functools import lru_cache
from datetime import datetime, timezone
from email.utils import parsedate_to_datetime
from urllib.error import HTTPError
from urllib.parse import quote, urlsplit
from urllib.request import Request, build_opener
from urllib.robotparser import RobotFileParser
from html.parser import HTMLParser

HOME=Path.home()
ROOT=HOME/".bubbles-purposeful-intake"
CONTACT="https://quantaphi.org"
PROVIDERS=("wikipedia","europepmc","crossref","stackexchange")
OFFICIAL={
 "data structure":("Python data structures","https://docs.python.org/3/tutorial/datastructures.html"),
 "python programming":("Python programming tutorial","https://docs.python.org/3/tutorial/index.html"),
 "sqlite":("Python SQLite database documentation","https://docs.python.org/3/library/sqlite3.html"),
 "recursion":("Python recursion limits","https://docs.python.org/3/library/sys.html"),
 "hash function":("Python hash function documentation","https://docs.python.org/3/library/hashlib.html"),
 "compression":("Python compression documentation","https://docs.python.org/3/library/zlib.html"),
 "statistics":("Python statistics documentation","https://docs.python.org/3/library/statistics.html"),
 "formal language":("Python formal language grammar","https://docs.python.org/3/reference/grammar.html"),
 "syntax":("Python lexical syntax","https://docs.python.org/3/reference/lexical_analysis.html"),
 "internet protocol":("Internet protocol RFC 791","https://www.rfc-editor.org/rfc/rfc791.txt"),
 "http":("HTTP semantics RFC 9110","https://www.rfc-editor.org/rfc/rfc9110.txt"),
 "tcp":("TCP specification RFC 9293","https://www.rfc-editor.org/rfc/rfc9293.txt"),
 "udp":("UDP specification RFC 768","https://www.rfc-editor.org/rfc/rfc768.txt"),
 "dns":("DNS concepts RFC 1034","https://www.rfc-editor.org/rfc/rfc1034.txt"),
}
class Paragraphs(HTMLParser):
    def __init__(self):
        super().__init__();self.depth=0;self.buf=[];self.paras=[]
    def handle_starttag(self,tag,attrs):
        if tag=="p":self.depth+=1
    def handle_endtag(self,tag):
        if tag=="p" and self.depth:
            self.depth-=1
            if not self.depth:self.paras.append(" ".join("".join(self.buf).split()));self.buf=[]
    def handle_data(self,data):
        if self.depth:self.buf.append(data)

def official_fetch(intake,topic):
    title,url=OFFICIAL[topic]
    agent="BubblesKnowledgeIntake"
    opener=build_opener(intake.NoRedirect())
    def read(u,limit):
        with opener.open(Request(u,headers={"User-Agent":agent+"/1.0 ("+CONTACT+")"}),timeout=20) as r:
            raw=r.read(limit+1)
        if len(raw)>limit:raise ValueError("Official resource exceeds size limit")
        return raw.decode("utf-8",errors="replace")
    p=urlsplit(url)
    robots=RobotFileParser()
    robots_url=p.scheme+"://"+p.netloc+"/robots.txt"
    try:robots.parse(read(robots_url,128*1024).splitlines())
    except HTTPError as e:
        if e.code!=404:raise
        robots.parse(["User-agent: *","Disallow:"])
    if not robots.can_fetch(agent,url):raise ValueError("robots.txt disallows resource")
    delay=max(2,robots.crawl_delay(agent) or 0)
    if delay>120:raise ValueError("Source crawl delay exceeds batch limit")
    time.sleep(delay)
    body=read(url,2*1024*1024)
    if url.endswith(".txt"):
        paras=re.split(r"\n\s*\n",body)
    else:
        parser=Paragraphs();parser.feed(body);paras=parser.paras
    wanted=terms(topic)
    # Limited excerpts, not full web pages. Retain the link and source.
    relevant_paras=[" ".join(t.split()) for t in paras if wanted & terms(t)]
    excerpt=" ".join(relevant_paras)[:350]
    if len(excerpt)>=80:
        yield ("Official documentation",url,title,excerpt,"Limited excerpt; source terms and license apply")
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
        for provider in PROVIDERS+(("official",) if topic in OFFICIAL else ()):
            jobs.append((topic,provider,priority))
    with db:
        db.executemany("INSERT OR IGNORE INTO bulk_jobs(topic,provider,priority) VALUES(?,?,?)",jobs)
        db.executemany("UPDATE bulk_jobs SET priority=? WHERE topic=? AND provider=?",[(p,t,s) for t,s,p in jobs])

def fetch(intake,topic,provider,get=None):
    get=get or intake.request
    if provider=="official":
        yield from official_fetch(intake,topic)
    elif provider=="wikipedia":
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
        r=get("https://api.stackexchange.com/2.3/search/advanced",{"site":"stackoverflow","q":topic,
            "accepted":"true","min":2,"sort":"votes","order":"desc","pagesize":3},CONTACT)
        if r.get("backoff"):
            raise RuntimeError("Provider requested backoff: "+str(r["backoff"]))
        questions={int(p["accepted_answer_id"]):p for p in r.get("items",[]) if p.get("accepted_answer_id") and p.get("title")}
        if not questions:return
        time.sleep(2)
        ids=";".join(str(i) for i in questions)
        answers=get("https://api.stackexchange.com/2.3/answers/"+ids,{"site":"stackoverflow","filter":"withbody"},CONTACT)
        if answers.get("backoff"):raise RuntimeError("Provider requested backoff: "+str(answers["backoff"]))
        for a in answers.get("items",[]):
            aid=a.get("answer_id")
            if aid in questions and a.get("body") and a.get("score",0)>=0:
                owner=(a.get("owner") or {}).get("display_name","unknown")
                yield ("Stack Overflow accepted answer","https://stackoverflow.com/a/"+str(aid),
                    html.unescape(questions[aid]["title"]),intake.plain(a["body"]),
                    str(a.get("content_license","See source license"))+"; author: "+html.unescape(owner))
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
    added=fast_store(db,anchor,item)
    digest=hashlib.sha256((title[:500]+"\n"+content.strip()[:12000]).encode()).hexdigest()
    with db:
        if db.execute("SELECT 1 FROM documents WHERE digest=?",(digest,)).fetchone():
            db.execute("INSERT OR IGNORE INTO matches VALUES(?,?)",(topic,digest))
            if provider=="Stack Overflow accepted answer":
                db.execute("UPDATE documents SET status='community_answer_unverified' WHERE digest=?",(digest,))
    return 0,int(added)

def size(path):
    return sum(p.stat().st_size for p in [path,Path(str(path)+"-wal"),Path(str(path)+"-shm")] if p.exists())

def status(db):
    for name in ("documents","matches","tokens","groups_index","bulk_metadata"):
        print(name,db.execute("SELECT count(*) FROM "+name).fetchone()[0])
    print("RESEARCH JOBS:",db.execute("SELECT state,count(*) FROM bulk_jobs GROUP BY state").fetchall())
    print("INTEGRITY:",db.execute("PRAGMA quick_check").fetchone()[0])

@lru_cache(maxsize=2048)
def cached_groups(word):
    return tuple(sorted({word[i:i+n] for n in range(1,min(5,len(word))+1)
        for i in range(len(word)-n+1)} | {word}))

def fast_store(db,term,item):
    provider,url,title,content,license_note=item
    content=content.strip()[:12000]
    title=title[:500]
    if len(content)<80 or not re.search(r"\b"+re.escape(term)+r"\b",title+" "+content,re.I):
        return False
    digest=hashlib.sha256((title+"\n"+content).encode()).hexdigest()
    # One atomic transaction per document, batched index rows.
    with db:
        new=db.execute("INSERT OR IGNORE INTO documents VALUES(?,?,?,?,?,?,?,?)",
            (digest,provider,url,title,content,license_note,datetime.now(timezone.utc).isoformat(),"candidate_unverified")).rowcount
        db.execute("INSERT OR IGNORE INTO matches VALUES(?,?)",(term,digest))
        if new:
            tokens=re.findall(r"[A-Za-z0-9]+(?:[-*][A-Za-z0-9]+)*|[^\w\s]",title+"\n"+content,re.UNICODE)[:2500]
            db.executemany("INSERT INTO tokens VALUES(?,?,?)",
                ((digest,i,t) for i,t in enumerate(tokens)))
            rows=[]
            for i,t in enumerate(tokens):
                if len(t)<=80:
                    rows.extend((g,digest,i) for g in cached_groups(t.casefold()))
                if len(rows)>=8192:
                    db.executemany("INSERT INTO groups_index VALUES(?,?,?)",rows)
                    rows.clear()
            if rows:db.executemany("INSERT INTO groups_index VALUES(?,?,?)",rows)
    return bool(new)

def retry_job(db,topic,provider,attempts,e):
    cooldown=min(86400,300*2**min(attempts,8))
    text=str(e)
    if isinstance(e,HTTPError):
        raw=e.headers.get("Retry-After","")
        try:
            seconds=int(raw) if raw.isdigit() else (parsedate_to_datetime(raw)-datetime.now(timezone.utc)).total_seconds()
            cooldown=max(cooldown,seconds)
        except (ValueError,TypeError,OverflowError):pass
    if "backoff" in text.lower():
        m=re.search(r"backoff:\s*(\d+)",text,re.I)
        if m:cooldown=max(cooldown,int(m.group(1)))
    until=time.time()+cooldown
    with db:
        db.execute("UPDATE bulk_jobs SET state=?,attempts=attempts+1,next_try=?,note=? WHERE topic=? AND provider=?",
            ("failed" if attempts>=4 else "retry",until,text[:200],topic,provider))
        if (isinstance(e,HTTPError) and e.code in (429,503)) or "backoff" in text.lower():
            db.execute("UPDATE bulk_jobs SET next_try=max(next_try,?) WHERE provider=? AND state IN ('queued','retry')",(until,provider))

def run(db,intake,path,budget,cap,delay,fetcher=None):
    # At most one outstanding job per source. Only main thread touches SQLite.
    # API backoff and a minimum interval per source remain enforced.
    fetcher=fetcher or fetch
    providers=PROVIDERS+("official",)
    busy={}; ready={p:0.0 for p in providers}
    submitted=finished=0
    started=time.monotonic(); last_report=started
    pool=ThreadPoolExecutor(max_workers=len(providers))
    try:
        while True:
            full=size(path)>=cap
            now=time.monotonic()
            if not full and submitted<budget:
                for provider in providers:
                    if submitted>=budget:break
                    if provider in {v[1] for v in busy.values()} or now<ready[provider]:continue
                    job=db.execute("SELECT topic,provider,attempts FROM bulk_jobs WHERE provider=? AND state IN ('queued','retry') AND next_try<=? ORDER BY attempts,priority DESC,topic LIMIT 1",
                        (provider,time.time())).fetchone()
                    if not job:continue
                    topic,provider,attempts=job
                    future=pool.submit(lambda t,p:list(fetcher(intake,t,p)),topic,provider)
                    busy[future]=job;submitted+=1
                    print("FETCH",submitted,topic,provider,flush=True)
            if not busy:
                if full or submitted>=budget:break
                if not db.execute("SELECT 1 FROM bulk_jobs WHERE state IN ('queued','retry') AND next_try<=? LIMIT 1",(time.time(),)).fetchone():break
                time.sleep(0.2);continue
            done,_=wait(tuple(busy),timeout=0.5,return_when=FIRST_COMPLETED)
            for future in done:
                topic,provider,attempts=busy.pop(future)
                ready[provider]=time.monotonic()+delay
                docs=meta=0
                try:
                    items=future.result()
                    if size(path)>=cap:continue
                    interrupted=False
                    for item in items:
                        if size(path)>=cap:interrupted=True;break
                        a,b=store_item(db,intake,topic,item);meta+=a;docs+=b
                    if not interrupted:
                        with db:
                            db.execute("UPDATE bulk_jobs SET state='done',attempts=attempts+1,note=? WHERE topic=? AND provider=?",
                                (f"new_docs={docs} new_metadata={meta}",topic,provider))
                    finished+=1
                    print("INDEX",finished,topic,provider,"NEW DOCS",docs,"METADATA",meta,flush=True)
                except (OSError,ValueError,KeyError,TypeError,RuntimeError) as e:
                    retry_job(db,topic,provider,attempts,e)
                    finished+=1
                    print("RETRY/FAILED",topic,provider,str(e)[:150],flush=True)
            now=time.monotonic()
            if now-last_report>=10:
                print("PROGRESS",finished,"finished",len(busy),"fetching",round(now-started,1),"seconds",flush=True)
                last_report=now
        if size(path)>=cap:print("STOP: storage target reached; unfinished jobs preserved")
    except KeyboardInterrupt:
        print("\nSTOP: committed documents retained; unfinished jobs resumable",flush=True)
    finally:
        pool.shutdown(wait=True,cancel_futures=True)
    print("SOURCE JOBS STARTED:",submitted,"FINISHED:",finished,"SECONDS:",round(time.monotonic()-started,2))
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
    # Compare the new batched index against the original implementation.
    with tempfile.TemporaryDirectory() as d:
        a=intake.connect(Path(d)/"old.db")
        b=intake.connect(Path(d)/"new.db")
        item=("Wikipedia","https://example.org","Binary arithmetic","Binary arithmetic uses digits 0 and 1, symbols + and * and a*b. "*4,"test")
        assert intake.store(a,"binary",item)==fast_store(b,"binary",item)
        for table in ("tokens","groups_index","matches"):
            assert set(a.execute("SELECT * FROM "+table))==set(b.execute("SELECT * FROM "+table))
        a.close();b.close()
    print("PASS: original offline checks plus 4 batched-index equivalence checks; no live network")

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
