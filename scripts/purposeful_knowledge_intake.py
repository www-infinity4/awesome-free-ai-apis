#!/usr/bin/env python3
"""Bubbles purposeful public intake; stdlib only. Plan locally; fetch approved terms only."""
import argparse, datetime, hashlib, json, os, re, sqlite3, time
from pathlib import Path
from urllib.parse import urlencode, quote
from urllib.request import Request, build_opener, HTTPRedirectHandler
from html.parser import HTMLParser

STOP = set("about after again also before because being between could does every from have into more other should than that their them then there these they this those through under very what when where which while will with would your".split())
WORD = re.compile(r"[a-z][a-z0-9-]{3,39}\Z")
TOKEN = re.compile(r"[A-Za-z0-9]+(?:[-*][A-Za-z0-9]+)*|[^\w\s]", re.UNICODE)
LIMIT = 512 * 1024

def valid(t):
    return bool(WORD.fullmatch(t)) and t not in STOP

def sources(explicit):
    if explicit:
        return [Path(p).expanduser().resolve(strict=True) for p in explicit]
    home = Path.home()
    found = []
    for root in [home / "omni-index-lab", home / "BubblesOS", home / "QuantaPhi"]:
        if not root.is_dir():
            continue
        for base, dirs, files in os.walk(root, followlinks=False):
            dirs[:] = [d for d in dirs if not d.startswith(".") and d not in {"node_modules", "corpus", "venv", "archive"}]
            if len(Path(base).relative_to(root).parts) >= 5:
                dirs[:] = []
            for name in {"unified_index.db", "awaken_index.db"} & set(files):
                p = Path(base) / name
                if not p.is_symlink():
                    found.append(p.resolve())
    for name in ["unified_index.db", "awaken_index.db"]:
        p = home / name
        if p.is_file() and not p.is_symlink():
            found.append(p.resolve())
    return sorted(set(found))

def read_vocab(paths, approved=None):
    counts = {}
    for p in paths:
        with sqlite3.connect(p.as_uri() + "?mode=ro", uri=True) as db:
            db.execute("PRAGMA query_only=ON")
            tables = {r[0] for r in db.execute("SELECT name FROM sqlite_master WHERE type='table'")}
            for table, col in [("terms", "term"), ("representations", "alphabetic")]:
                if table not in tables:
                    continue
                if approved is None:
                    rows = db.execute(f"SELECT lower({col}),count(*) FROM {table} GROUP BY lower({col}) ORDER BY count(*) DESC LIMIT 500")
                else:
                    marks = ",".join("?" for _ in approved)
                    rows = db.execute(f"SELECT lower({col}),count(*) FROM {table} WHERE lower({col}) IN ({marks}) GROUP BY lower({col})", approved)
                for t, n in rows:
                    if isinstance(t, str) and valid(t):
                        counts[t] = counts.get(t, 0) + n
    return counts

class NoRedirect(HTTPRedirectHandler):
    def redirect_request(self, *args, **kwargs):
        return None

def request(url, params, contact):
    req = Request(url + "?" + urlencode(params), headers={"User-Agent": "BubblesKnowledgeIntake/1.0 (" + contact + ")", "Accept": "application/json"})
    with build_opener(NoRedirect()).open(req, timeout=20) as r:
        data = r.read(LIMIT + 1)
    if len(data) > LIMIT:
        raise ValueError("response exceeds byte limit")
    return json.loads(data)

class Plain(HTMLParser):
    def __init__(self):
        super().__init__()
        self.parts = []
    def handle_data(self, data):
        self.parts.append(data)

def plain(s):
    p = Plain()
    p.feed(s or "")
    return " ".join(" ".join(p.parts).split())

def retrieve(term, contact, get=request):
    w = get("https://en.wikipedia.org/w/api.php", {"action":"query", "generator":"search", "gsrsearch":'"'+term+'"', "gsrnamespace":0, "gsrlimit":3, "prop":"extracts|info", "inprop":"url", "exintro":1, "explaintext":1, "exlimit":3, "format":"json", "formatversion":2}, contact)
    for p in w.get("query", {}).get("pages", []):
        if p.get("pageid") and p.get("extract"):
            yield ("Wikipedia", "https://en.wikipedia.org/?curid="+str(p["pageid"]), p.get("title",""), p["extract"], "CC BY-SA; check article attribution/history")
    time.sleep(1)
    e = get("https://www.ebi.ac.uk/europepmc/webservices/rest/search", {"query":'TITLE:"'+term+'" AND OPEN_ACCESS:Y', "resultType":"core", "format":"json", "pageSize":3}, contact)
    for p in e.get("resultList", {}).get("result", []):
        if p.get("id") and p.get("source") and p.get("abstractText"):
            yield ("Europe PMC", "https://europepmc.org/article/"+quote(str(p["source"]),safe="")+"/"+quote(str(p["id"]),safe=""), p.get("title",""), plain(p["abstractText"]), "Open-access record; check article license")

def grams(word):
    return {word[i:i+n] for n in range(1,min(5,len(word))+1) for i in range(len(word)-n+1)} | {word}

def connect(path):
    db = sqlite3.connect(path)
    db.execute("PRAGMA journal_mode=WAL")
    db.executescript("""
    CREATE TABLE IF NOT EXISTS documents(digest TEXT PRIMARY KEY, provider TEXT, url TEXT, title TEXT, content TEXT, license TEXT, fetched TEXT, status TEXT);
    CREATE TABLE IF NOT EXISTS matches(term TEXT, digest TEXT, PRIMARY KEY(term,digest));
    CREATE TABLE IF NOT EXISTS tokens(digest TEXT, position INTEGER, literal TEXT, PRIMARY KEY(digest,position));
    CREATE TABLE IF NOT EXISTS groups_index(group_text TEXT, digest TEXT, position INTEGER, PRIMARY KEY(group_text,digest,position));
    """)
    return db

def store(db, term, item):
    provider, url, title, content, license_note = item
    content = content.strip()[:12000]
    title = title[:500]
    if len(content) < 80 or not re.search(r"\b"+re.escape(term)+r"\b", title+" "+content, re.I):
        return False
    digest = hashlib.sha256((title+"\n"+content).encode()).hexdigest()
    with db:
        new = db.execute("INSERT OR IGNORE INTO documents VALUES(?,?,?,?,?,?,?,?)", (digest,provider,url,title,content,license_note,datetime.datetime.now(datetime.timezone.utc).isoformat(),"candidate_unverified")).rowcount
        db.execute("INSERT OR IGNORE INTO matches VALUES(?,?)",(term,digest))
        if new:
            for i, token in enumerate(TOKEN.findall(title+"\n"+content)[:2500]):
                db.execute("INSERT INTO tokens VALUES(?,?,?)",(digest,i,token))
                if len(token)<=80:
                    db.executemany("INSERT INTO groups_index VALUES(?,?,?)",[(g,digest,i) for g in grams(token.casefold())])
    return bool(new)

def selftest():
    import tempfile
    with tempfile.TemporaryDirectory() as d:
        p=Path(d)/"unified_index.db"
        with sqlite3.connect(p) as src:
            src.execute("CREATE TABLE terms(term TEXT, number INTEGER)")
            src.executemany("INSERT INTO terms VALUES(?,?)",[("proton",1),("proton",2),("the",3)])
        before=p.read_bytes()
        assert read_vocab([p],["proton","unknown"]) == {"proton":2}
        assert p.read_bytes()==before
        assert grams("like")==set("l i k e li ik ke lik ike like".split())
        db=connect(Path(d)/"intake.db")
        item=("test","https://example.org","Proton","A proton is a particle. "+"A proton has an electric charge. "*4,"test")
        assert store(db,"proton",item)
        assert not store(db,"proton",item)
        assert not store(db,"unrelated",item)
        assert db.execute("SELECT count(*) FROM documents").fetchone()[0]==1
        assert db.execute("SELECT count(*) FROM groups_index WHERE group_text='proton'").fetchone()[0]>=1
        assert db.execute("PRAGMA quick_check").fetchone()[0]=="ok"
        db.close()
    print("PASS: 8 offline checks (no live network test)")

def main():
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument("mode",choices=["plan","fetch","status","selftest"])
    ap.add_argument("--source",action="append",default=[])
    ap.add_argument("--terms",nargs="+",default=[])
    ap.add_argument("--contact",default="")
    args=ap.parse_args()
    if args.mode=="selftest":
        selftest()
        return
    output=Path.home()/".bubbles-purposeful-intake"
    target=output/"knowledge.db"
    if args.mode=="status":
        if not target.exists():
            print("No intake database yet.")
            return
        with sqlite3.connect(target.as_uri()+"?mode=ro",uri=True) as db:
            for name in ["documents","matches","tokens","groups_index"]:
                print(name,db.execute(f"SELECT count(*) FROM {name}").fetchone()[0])
        return
    paths=sources(args.source)
    if not paths:
        ap.error("No local Indexxer database found. Use --source /path/to/unified_index.db")
    print("READ-ONLY SOURCES:",*[str(p) for p in paths],sep="\n")
    if args.mode=="plan":
        vocab=read_vocab(paths)
        print("Local candidates; review before sending any query externally:")
        for term,n in sorted(vocab.items(),key=lambda x:(-x[1],x[0]))[:40]:
            print(term,n)
        return
    terms=sorted(set(t.lower() for t in args.terms))
    if not 1<=len(terms)<=10 or not all(valid(t) for t in terms):
        ap.error("Approve 1-10 non-private, single-word indexed terms with --terms.")
    if not args.contact or len(args.contact)>150 or "\n" in args.contact:
        ap.error("Supply a public project contact URL with --contact.")
    known=read_vocab(paths,terms)
    if set(terms)!=set(known):
        ap.error("Not in local index: "+", ".join(sorted(set(terms)-set(known))))
    if target.resolve() in paths:
        ap.error("Intake output cannot be an input database.")
    output.mkdir(mode=0o700,exist_ok=True)
    db=connect(target)
    errors=0
    try:
        for term in terms:
            try:
                added=sum(store(db,term,item) for item in retrieve(term,args.contact))
                print(term,"NEW CANDIDATES",added)
            except (OSError,ValueError,KeyError,TypeError) as exc:
                print(term,"FETCH FAILED",type(exc).__name__,str(exc)[:150])
                errors+=1
            time.sleep(1)
        print("DATABASE",target,"INTEGRITY",db.execute("PRAGMA quick_check").fetchone()[0])
    finally:
        db.close()
    if errors:
        raise SystemExit(1)

if __name__=="__main__":
    main()
