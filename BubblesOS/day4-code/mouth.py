"""Offline extractive search. Use a separate Mouth per authorized conversation."""
import argparse, json, math, re, sqlite3, unicodedata
from collections import Counter
from contextlib import closing
from pathlib import Path

STOP=set("a an the what where when who how why is are was were do does did can could please me tell show find about of in on to for my records its it that this and".split())
def terms(text):
    return set(re.findall(r'\w+',unicodedata.normalize('NFKC',text).casefold()))-STOP

def snapshot(path,mapping,user):
    """Read a trusted, offline, consistent staging copy with explicit user filter."""
    if not isinstance(user,str) or not user.strip() or not mapping:
        raise ValueError('explicit user and columns required')
    uri=Path(path).resolve(strict=True).as_uri()+'?mode=ro&immutable=1'
    with closing(sqlite3.connect(uri,uri=True)) as db:
        db.execute('PRAGMA trusted_schema=OFF')
        db.execute('PRAGMA query_only=ON')
        for kind,cols in mapping.items():
            if kind not in ('message','ticket','doc') or len(cols)!=5 or not all(
                    re.fullmatch('[A-Za-z_][A-Za-z0-9_]*',v) for v in cols):
                raise ValueError('bad schema mapping')
            table,key,title,body,owner=cols
            names={r[1] for r in db.execute(f'PRAGMA table_info("{table}")')}
            if not set(cols[1:])<=names:
                raise ValueError('check column names')
            sql=f'SELECT "{key}", "{title}", "{body}" FROM "{table}" WHERE CAST("{owner}" AS TEXT) COLLATE BINARY = ?'
            for ident,label,content in db.execute(sql,(user,)):
                if ident is None: raise ValueError('missing id')
                yield kind,str(ident),label or '',content

def documents(folder):
    directory=Path(folder)
    if not directory.is_dir() or directory.is_symlink(): raise ValueError('bad folder')
    for p in sorted(directory.iterdir()):
        if p.suffix.lower() in ('.md','.txt') and not p.is_symlink() and p.is_file():
            if p.stat().st_size>524288: raise ValueError('split long documents')
            yield 'doc',p.name,p.stem,p.read_text(encoding='utf8')

class Mouth:
    def __init__(self,rows,limit=4*1024*1024):
        self.entries=[]
        self.df=Counter()
        self.reset()
        seen=set()
        for kind,ident,label,body in rows:
            key=kind,ident
            if (kind not in ('doc','ticket','message') or not isinstance(ident,str)
                or not re.fullmatch(r'[\w .@-]{1,150}',ident) or key in seen
                or not isinstance(label,str) or not isinstance(body,str)):
                raise ValueError('invalid or duplicate source')
            seen.add(key)
            limit-=len((ident+label+body).encode())
            if limit<0 or len(seen)>10000: raise ValueError('split the staging corpus')
            title=terms(label)
            for n,m in enumerate(re.finditer(r'\S.*?(?:(?<=[.!?])(?=\s)|(?=\n)|\Z)',body),1):
                quote=m.group().rstrip()
                if len(quote)>2000 or len(self.entries)>=30000:
                    raise ValueError('split long passages or corpus')
                words=terms(quote)
                self.df.update(words|title)
                src=dict(kind=kind,id=ident,start=m.start(),end=m.start()+len(quote),
                         quote=quote,cite=f'[{kind}:{ident}#{n}]')
                self.entries.append((key,title,words,src))

    def reset(self):
        self.previous=None

    def ask(self,question):
        q=terms(question)
        follow=bool(re.search(r'^\s*(and\b|what about\b)|\b(it|its|that one)\b',question,re.I))
        prior=self.previous
        self.reset()
        hits=[]
        if q and (not follow or prior):
            for key,title,words,s in self.entries:
                if follow and key!=prior: continue
                if not q<=words|title or not q&words: continue
                weight=sum(math.log1p(len(self.entries)/self.df[w])*
                           (1.25 if w in words else 1) for w in sorted(q))
                score=weight/(1+len(words)/25)
                hits.append((-score,key,s['start'],s))
        if not hits:
            return dict(answer="That's not in my records.",sources=[])
        hits.sort()
        self.previous=hits[0][1]
        best=[x[3] for x in hits[:3]]
        return dict(answer='\n'.join(s['quote']+' '+s['cite'] for s in best),sources=best)

if __name__=='__main__':
    import itertools, shutil
    cli=argparse.ArgumentParser()
    cli.add_argument('--docs',type=Path)
    cli.add_argument('--db',type=Path)
    cli.add_argument('--mapping',type=Path)
    cli.add_argument('--user')
    args=cli.parse_args()
    if not (args.docs or args.db) or (args.db and not (args.mapping and args.user)):
        cli.error('use --docs and/or --db with --mapping and --user')
    rows=snapshot(args.db,json.loads(args.mapping.read_text()),args.user) if args.db else ()
    engine=Mouth(itertools.chain(rows,documents(args.docs) if args.docs else ()))
    print(len(engine.entries),'passages | %.2f GiB free here'%(shutil.disk_usage('.').free/2**30))
    while True:
        try: q=input('Ask Bubbles > ')
        except EOFError: break
        if q=='/quit': break
        if q=='/reset': engine.reset(); continue
        print(engine.ask(q)['answer'])
