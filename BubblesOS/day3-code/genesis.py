"""Genesis staging. Trusted local adapter only. Y weighting is a Proposal."""
from contextlib import closing
import json
import sqlite3
from mouth import Mouth

BANDS=('reference','tasks','conversation','engineering','research','creative','planning','support')

def user_id(value):
    if not isinstance(value,str) or not value.strip() or value!=value.strip() or len(value)>128:
        raise ValueError('trusted user ID required')
    return value

class Journal:
    def __init__(self,path):
        self.path=path
        with closing(sqlite3.connect(path)) as db:
            db.execute("""CREATE TABLE IF NOT EXISTS octave(
                seq INTEGER PRIMARY KEY AUTOINCREMENT, uid TEXT NOT NULL,
                band TEXT NOT NULL, weight REAL NOT NULL,
                stamp TEXT DEFAULT CURRENT_TIMESTAMP)""")
            db.execute('CREATE INDEX IF NOT EXISTS octave_user ON octave(uid,seq)')

    def correct(self,user,band,weight):
        if band not in BANDS or type(weight) not in (int,float) or not 0.5<=weight<=2:
            raise ValueError('expected a named band and a weight from 0.5 through 2')
        with closing(sqlite3.connect(self.path)) as db, db:
            db.execute('INSERT INTO octave(uid,band,weight) VALUES(?,?,?)',
                       (user_id(user),band,weight))

    def state(self,user):
        weights=dict.fromkeys(BANDS,1.0)
        revision=0
        with closing(sqlite3.connect(self.path)) as db:
            for seq,band,value in db.execute("""SELECT seq,band,weight FROM octave WHERE seq IN
                (SELECT MAX(seq) FROM octave WHERE uid=? GROUP BY band)""",(user_id(user),)):
                revision=max(revision,seq)
                weights[band]=value
        return revision,weights

    def inspect(self,user):
        return self.state(user)[1]

    def export(self,user):
        weights=dict.fromkeys(BANDS,1.0)
        history=[]
        with closing(sqlite3.connect(self.path)) as db:
            for band,value,stamp in db.execute(
                    'SELECT band,weight,stamp FROM octave WHERE uid=? ORDER BY seq',(user_id(user),)):
                weights[band]=value
                history.append(dict(band=band,weight=value,utc=stamp))
        return json.dumps(dict(user=user,weights=weights,history=history),ensure_ascii=False)

    def delete(self,user):
        with closing(sqlite3.connect(self.path)) as db, db:
            db.execute('PRAGMA secure_delete=ON')
            db.execute('DELETE FROM octave WHERE uid=?',(user_id(user),))

class Session:
    def __init__(self,journal,user,rows,tags):
        self._user=user_id(user)
        self._journal=journal
        self._engine=Mouth(row[1:] for row in rows if row[0]==user)
        self._tags={(kind,key):band for (uid,kind,key),band in tags.items() if uid==user}
        if any(b not in BANDS for b in self._tags.values()):
            raise ValueError('unrecognized band')
        self._revision=None

    def ask(self,question):
        revision,weights=self._journal.state(self._user)
        if self._revision!=revision:
            self._engine.reset()
            self._revision=revision
        result=self._engine.ask(question)
        def priority(pair):
            rank,source=pair
            band=self._tags.get((source['kind'],source['id']))
            return weights.get(band,1.0)/(1+0.25*rank)
        ranked=sorted(enumerate(result['sources']),key=priority,reverse=True)
        if ranked:
            sources=[s for _,s in ranked]
            self._engine.previous=(sources[0]['kind'],sources[0]['id'])
            result['sources']=sources
            result['answer']='\n'.join(s['quote']+' '+s['cite'] for s in sources)
        return result

def demo():
    import tempfile, shutil
    from pathlib import Path
    with tempfile.TemporaryDirectory() as folder:
        j=Journal(Path(folder)/'demo.db')
        print('Temporary demo | %.2f GiB free'% (shutil.disk_usage(folder).free/2**30))
        rows=[('A','doc','1','Orchid','Orchid launch is Monday.'),
              ('A','ticket','2','Orchid','Orchid launch is Friday.'),
              ('B','message','3','Orchid','Orchid launch is Sunday.')]
        tags={('A','ticket','2'):'tasks'}
        sessions={u:Session(j,u,rows,tags) for u in ('A','B')}
        print('Demo only | /A /B /inspect /set tasks 2 /export /delete /quit')
        user='A'
        while True:
            try: line=input(user+' > ').strip()
            except EOFError: break
            if line=='/quit': break
            if line in ('/A','/B'): user=line[1:]
            elif line=='/inspect': print(j.inspect(user))
            elif line=='/export': print(j.export(user))
            elif line=='/delete':
                j.delete(user)
                print('Profile removed',j.inspect(user))
            elif line.startswith('/set '):
                try:
                    _,band,value=line.split()
                    j.correct(user,band,float(value))
                    print(j.inspect(user))
                except ValueError: print('Use /set tasks 2 or another valid band and weight')
            else: print(sessions[user].ask(line)['answer'])

if __name__=='__main__':
    demo()
