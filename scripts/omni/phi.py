#!/usr/bin/env python3
"""Omni for QuantaPhi. Reads main, deployed assets and optional owner Continuity."""
import argparse
from collections import Counter, deque
from concurrent.futures import ThreadPoolExecutor
import getpass
import hashlib
import http.client
import json
import os
import re
import select
import shutil
import subprocess
import sys
import termios
import textwrap
import time
import tty
import unicodedata

REPO = 'www-infinity4/QuantaPhi'
BRAIN = 'infinity-brain-clock.marvaseater.workers.dev'
SITE = 'quantaphi.org'
ASSETS = ('avatar-ai-card.mjs', 'avatar-ai-core.mjs', 'bubbles-complete-me.mjs',
          'bubbles.html', 'bubbles-ai.js', 'avatar-ai-card.css', 'bubbles-complete-me.css')
URLS = {'o': '/continuity/owner/', 'v': '/source-quick-card.html?card=avatar-ai',
        'b': '/bubbles.html'}
SHA = re.compile('[0-9a-f]{40}')
COLORS = {'orange':215, 'blue':81, 'pink':212, 'purple':141, 'green':84,
          'yellow':221, 'red':203, 'dim':247, 'white':255}


class Locked(Exception):
    pass


class Limited(Exception):
    pass


def clean(value):
    return ' '.join(''.join(c if c.isprintable() else ' ' for c in str(value)).split())


def clip(value, width):
    out = []
    for c in clean(value):
        width -= 2 if unicodedata.east_asian_width(c) in 'WF' else 1
        if width < 0:
            break
        out.append(c)
    return ''.join(out)


def gh(path):
    res = subprocess.run(['gh', 'api', 'repos/'+REPO+'/'+path], timeout=15,
                         stdout=subprocess.PIPE, stderr=subprocess.PIPE,
                         env={**os.environ, 'GH_PROMPT_DISABLED':'1'})
    if res.returncode:
        if b'rate limit' in res.stderr.lower() or b'429' in res.stderr:
            raise Limited()
        raise OSError('GitHub')
    return json.loads(res.stdout)


def head():
    data = gh('commits?sha=main&per_page=6')
    return [(r['sha'], clean(r['commit']['message'].split('\n')[0])) for r in data]


def source(sha):
    if not SHA.fullmatch(sha):
        raise ValueError()
    result = gh('git/trees/'+sha+'?recursive=1')
    if result.get('truncated') or not result['tree']:
        raise ValueError()
    return sha, {r['path']: r['sha'] for r in result['tree'] if r['type']=='blob'}


def runs():
    data = gh('actions/runs?branch=main&per_page=30')
    return [(r['name'], r['run_number'], r['head_sha'], r['conclusion'] or r['status'])
            for r in data['workflow_runs']]


def blob(raw):
    return hashlib.sha1(b'blob '+str(len(raw)).encode()+b'\0'+raw).hexdigest()


def live(name, previous):
    # Read only fixed public URLs. Never send Brain or GitHub credentials.
    if name not in ASSETS:
        raise ValueError()
    conn = http.client.HTTPSConnection(SITE, timeout=10)
    try:
        headers = {'Cache-Control':'no-cache', 'Accept-Encoding':'identity'}
        if previous and previous[1]:
            headers['If-None-Match'] = previous[1]
        conn.request('GET', '/'+name, headers=headers)
        response = conn.getresponse()
        if response.status == 304 and previous:
            return previous
        if response.status == 429:
            raise Limited()
        if response.status != 200:
            raise OSError()
        raw = response.read(2_000_001)
        if not raw or len(raw)>2_000_000:
            raise ValueError()
        return blob(raw), response.getheader('ETag')
    finally:
        conn.close()


def project(data):
    if not (data.get('ok') is True and data.get('service') == 'Continuity'
            and data.get('ownerScoped') is True and data.get('readOnly') is True
            and isinstance(data.get('tickets'), list) and type(data.get('hasMore')) is bool):
        raise ValueError()
    rows = []
    for ticket in data['tickets'][:100]:
        for job in ticket['jobs']:
            if job.get('repository', ticket.get('repository')) != REPO:
                continue
            sha = job.get('commitSha') or ''
            rows.append(dict(ticket=ticket['ticketId'], job=job.get('jobId') or 'ticket',
                             title=ticket.get('title') or '', status=job.get('status','unknown'),
                             phase=job.get('phase',''), step=job.get('latestRunnerStep') or '',
                             instructions=job.get('instructions') or ticket.get('request') or '',
                             acceptance=job.get('acceptance') or [], next=job.get('next') or '',
                             blocker=job.get('blocker') or '', sha=sha if SHA.fullmatch(sha) else ''))
    return rows, data['hasMore']


def display_state(row):
    if row.get('phase') == 'stale_working':
        return 'stale'
    return row['status']


def job_priority(row):
    return {'working': 0, 'ready': 1, 'queued': 2, 'stale': 4}.get(display_state(row), 3)


def pair(code):
    # Redeem only with the official Brain. This is a device pairing, not a
    # browser session import. Never put codes in argv, logs or the filesystem.
    if not re.fullmatch('[0-9a-f]{64}',code):
        raise Locked()
    conn=http.client.HTTPSConnection(BRAIN,timeout=12)
    try:
        conn.request('POST','/owner/pair/redeem',body=json.dumps({'code':code}),
                     headers={'Content-Type':'application/json','Cache-Control':'no-store'})
        response=conn.getresponse()
        if response.status!=200:
            raise Locked()
        data=json.loads(response.read(8192))
        if data.get('ok') is not True or not re.fullmatch('rd_[0-9a-f]{64}',data.get('token','')):
            raise Locked()
        return data['token']
    finally:
        conn.close()


def queue(token):
    conn = http.client.HTTPSConnection(BRAIN,timeout=12)
    try:
        conn.request('POST','/work/continuity',body=b'{"limit":100}',
                     headers={'Authorization':'Bearer '+token,'Content-Type':'application/json',
                              'Cache-Control':'no-store'})
        res = conn.getresponse()
        if res.status in (401,403,404):
            raise Locked()
        if res.status == 429:
            raise Limited()
        if res.status != 200:
            raise OSError()
        return project(json.loads(res.read(8_000_000)))
    finally:
        conn.close()


def delta(old, new):
    if old is None:
        return []
    return [('+ ' if p not in old else '- ' if p not in new else '~ ')+p
            for p in sorted(old.keys() | new.keys()) if old.get(p)!=new.get(p)]


class Board:
    def __init__(self, interval=5, token=None):
        self.interval, self.token = interval, token
        self.todo = dict(head=0, runs=0, tree=0)
        self.todo.update(dict.fromkeys(ASSETS,0))
        if token:
            self.todo['brain'] = 0
        self.pending, self.errors, self.last = {}, {}, {}
        self.commits, self.jobs, self.actions, self.diff = [], [], [], []
        self.rev, self.files, self.site = '', None, {}
        self.events = deque(maxlen=120)
        self.more, self.view, self.offset = False, 't' if token else 's', 0
        self.auth = 'connecting' if token else 'locked / o opens owner page'
        self.issues = {}
        self.todo.update(dict.fromkeys((1923,1927,1921),0))
        self.seen = {}

    def event(self, color, msg):
        self.events.appendleft((color,time.strftime('%H:%M:%S ')+msg))

    def matches(self, path):
        return (self.files is not None and path in self.site and path not in self.errors
                and self.site[path][0]==self.files.get(path))

    def accept(self, key, data, now):
        wait = 30
        if key == 'head':
            if not data:
                raise ValueError()
            if not self.commits or self.commits[0][0]!=data[0][0]:
                self.event('blue',data[0][0][:8]+' '+data[0][1])
                if 'runs' not in self.errors:
                    self.todo['runs'] = 0
            self.commits = data
            wait = self.interval
        elif key == 'tree':
            sha, files = data
            self.diff = delta(self.files, files)
            if self.files is not None:
                self.event('blue',str(len(self.diff))+' source changes')
            for path in ASSETS:
                if self.files is not None and self.files.get(path)!=files.get(path) and path not in self.errors:
                    self.todo[path]=0
            self.files, self.rev = files, sha
            wait = 0
        elif key == 'runs':
            prior = {(n,i):s for n,i,_,s in self.actions}
            for n,i,sha,status in reversed(data):
                if prior and prior.get((n,i))!=status:
                    self.event('green' if status=='success' else 'yellow',
                               f'{n} #{i} {status} {sha[:7]}')
            self.actions = data
            wait = self.interval if any(r[-1] in ('in_progress','queued','waiting') for r in data) else 15
        elif isinstance(key,int):
            state = data['state']
            if key in self.issues and self.issues[key][0]!=state:
                self.event('blue',f'GitHub #{key} {state}')
            self.issues[key] = (state, clean(data['title']))
            wait=180
        elif key == 'brain':
            rows, self.more = data
            states = {(r['ticket'],r['job']):(r['status'],r['phase'],r['step'],r['sha']) for r in rows}
            if self.last.get('brain') is not None:
                changed = sum(self.seen.get(k)!=v for k,v in states.items())
                if changed:
                    self.event('purple',f'{changed} Brain job updates')
            self.jobs, self.seen, self.auth = rows, states, 'verified'
            wait = 15
        else:
            if key in self.site and data[0]!=self.site[key][0]:
                self.event('pink','LIVE bytes changed '+key)
            self.site[key] = data
            wait = 45 if self.matches(key) else 20
        self.errors.pop(key,None)
        self.last[key] = now
        self.todo[key] = now+wait

    def tick(self, pool, now, once=False):
        for key, job in list(self.pending.items()):
            if not job.done():
                continue
            del self.pending[key]
            try:
                self.accept(key,job.result(),now)
            except Exception as exc:
                if key=='brain':
                    self.jobs, self.seen, self.more = [], {}, False
                    self.auth = 'unavailable'
                    self.events = deque((e for e in self.events if e[0]!='purple'),maxlen=120)
                    if isinstance(exc,Locked):
                        self.token = None
                        self.auth = 'locked / verify in Bubbles'
                        del self.todo[key]
                        continue
                self.errors[key] = 'rate limit' if isinstance(exc,Limited) else 'unavailable'
                self.todo[key] = now + (300 if isinstance(exc,Limited) else 30)
        for key, due in self.todo.items():
            if due>now or key in self.pending or (once and (key in self.last or key in self.errors)):
                continue
            if key=='tree':
                if not self.commits or self.commits[0][0]==self.rev:
                    continue
                job = pool.submit(source,self.commits[0][0])
            elif isinstance(key,int):
                job = pool.submit(gh,'issues/'+str(key))
            elif key=='brain':
                job = pool.submit(queue,self.token)
            elif key in ASSETS:
                job = pool.submit(live,key,self.site.get(key))
            else:
                job = pool.submit(head if key=='head' else runs)
            self.pending[key]=job

    def brain_label(self):
        if self.auth!='verified':
            return self.auth
        c = Counter(display_state(r) for r in self.jobs)
        return f"{len(self.jobs)} jobs  {c['queued']+c['ready']} ready/queued  {c['working']} working  {c['stale']} stale  {c['blocked']} held" + ('  partial' if self.more else '')

    def detail(self,width):
        out=[]
        def add(color,value):
            safe=re.sub(r'(?i)bearer +[^ ]+|(?:rb|rd|sq)_[A-Za-z0-9_-]{24,}|\b[0-9a-f]{64}\b',
                        '[hidden]',clean(value))
            out.extend((color,line) for line in textwrap.wrap(safe,max(12,width-2)))
        if self.view=='s':
            add('orange','LIVE / public bytes vs '+(self.rev[:8] or 'main'))
            for p in ASSETS:
                result = ('error' if p in self.errors else '...' if p not in self.site or self.files is None
                          else 'match' if self.matches(p) else 'diff')
                add('green' if result=='match' else 'yellow',f'{result}  {p}')
            add('dim','Diff can mean caching or a transformed response.')
            add('orange','EVENTS / this session')
            if not self.diff and self.commits:
                add('blue',self.commits[0][1])
            out.extend(self.events)
        elif self.view in ('t','a'):
            avatar = self.view=='a'
            add('orange','AVATAR / Complete Me' if avatar else 'BRAIN / QuantaPhi jobs')
            if avatar:
                add('orange','GITHUB / project directions, separate from Brain')
                for num in (1923,1927,1921):
                    state,title = self.issues.get(num,('loading',''))
                    add('blue',f"#{num} {'unavailable' if num in self.errors else state} {title}")
                add('blue','v opens Avatar. Enter a focus, copy the brief, then review it in Bubbles.')
                add('dim','A printed brief is a draft until a ticket is saved.')
            if self.auth!='verified':
                add('yellow','Private directions unavailable. Press o for signed Continuity or restart with --pair.')
            else:
                add('dim','Up to 100 tickets · QuantaPhi · working and ready first')
                found=0
                for r in sorted(self.jobs, key=job_priority):
                    if avatar and not re.search(r'avatar|complete me|#192[137]\b',
                                                r['title']+' '+r['instructions'],re.I):
                        continue
                    found+=1
                    add('purple',r['ticket']+' / '+r['job']+' / '+display_state(r))
                    add('white',r['title'])
                    for label,field in [('Phase','phase'),('Step','step'),('Hold','blocker'),('Next','next')]:
                        if r[field]:
                            add('yellow',label+' · '+r[field])
                    if r['sha']:
                        proof = 'matches indexed revision' if r['sha']==self.rev else 'recorded commit'
                        add('blue',r['sha'][:10]+' '+proof)
                        if r['sha']==self.rev:
                            add('green',f'{sum(map(self.matches,ASSETS))}/{len(ASSETS)} site assets match this revision')
                    if r['instructions']:
                        add('white','Direction · '+r['instructions'])
                    for rule in r['acceptance']:
                        add('dim','Test · '+rule)
                if not found:
                    add('dim','No matching jobs in this snapshot.')
        elif self.view=='d':
            add('orange','SOURCE / latest observed change')
            if not self.diff:
                add('dim','No change measured since starting.')
            for line in self.diff:
                add('blue',line)
            for sha,title in self.commits:
                add('dim',sha[:8]+' '+title)
        elif self.view=='r':
            add('orange','RUNS / most recent 30')
            for n,i,sha,status in self.actions:
                add('green' if status=='success' else 'yellow',f'{sha[:8]} {n} #{i} {status}')
        elif self.view=='e':
            add('orange','EVENTS / this session')
            out.extend(self.events)
        return out

    def screen(self,now,width,height):
        top=[('orange',time.strftime('S0 / QUANTAPHI   %H:%M:%S'))]
        if self.commits:
            top.append(('blue',f"main {self.commits[0][0][:8]}  {int(now-self.last['head'])}s ago  {len(self.files or {})} files"))
        for target,label in [('Bubbles builder','Bubbles'),('pages build and deployment','Pages'),('Infinity brain repository writer and cloud browser','Writer CI')]:
            r = next((r for r in self.actions if r[0]==target),None)
            if r:
                top.append(('green' if r[3]=='success' else 'yellow',f'{label} #{r[1]} {r[3]} {r[2][:8]}'))
            elif target=='Bubbles builder':
                top.append(('dim','Builder outside latest 30 runs or loading'))
        top.append(('purple','Brain  '+self.brain_label()))
        if self.auth=='verified':
            top.append(('dim',f"Owner feed {int(now-self.last['brain'])}s ago • QuantaPhi only"))
        for k in ('head','tree','runs','brain'):
            if k in self.errors:
                top.append(('red',k+' '+self.errors[k]+' · cached or missing'))
        detail = self.detail(width)
        size = max(1,height-len(top)-3)
        self.offset = min(max(0,self.offset),max(0,len(detail)-size))
        return top+detail[self.offset:self.offset+size]+[
            ('orange','s site  t tickets  a Avatar  d diff  r runs'),
            ('dim','j/k scroll  o owner v card b chat x lock q quit')]


def main():
    parser=argparse.ArgumentParser()
    parser.add_argument('--pair',action='store_true',help='pair with the configured Brain owner using a one-time code')
    parser.add_argument('--interval',type=int,default=5)
    parser.add_argument('--once',action='store_true')
    args=parser.parse_args()
    interactive=sys.stdin.isatty() and sys.stdout.isatty() and not args.once
    token=None
    if args.pair:
        if not interactive:
            sys.exit('Pairing requires an interactive terminal.')
        print('Owner device pairing • use only on your own trusted phone.')
        print('In verified Bubbles, request "pairing code". Never send the code in chat.')
        print('This grants an owner device session. Omni only reads Continuity.')
        print('Kept in memory until exit. Enter without a code for public mode.')
        try:
            import warnings
            with warnings.catch_warnings():
                warnings.simplefilter('error',getpass.GetPassWarning)
                code=getpass.getpass('One-time pairing code (hidden): ').strip()
            if code:
                token=pair(code)
            del code
        except (EOFError,KeyboardInterrupt):
            sys.exit('Cancelled.')
        except Exception:
            sys.exit('Pairing not confirmed. Check the connection and use a fresh Bubbles pairing code.')
    ui=Board(max(3,args.interval),token)
    del token
    pool=ThreadPoolExecutor(max_workers=6)
    if interactive:
        saved=termios.tcgetattr(sys.stdin)
    try:
        if interactive:
            tty.setcbreak(sys.stdin.fileno())
            print('\033[?1049h\033[?25l',end='',flush=True)
        while True:
            now=time.monotonic()
            ui.tick(pool,now,not interactive)
            if not interactive:
                if not ui.pending:
                    for _,msg in ui.screen(now,80,45):
                        print(clip(msg,79))
                    return int(bool(ui.errors))
                time.sleep(.1)
                continue
            w,h=shutil.get_terminal_size()
            lines=[f'\033[38;5;{COLORS[c]}m{clip(msg,w-1)}\033[0m\033[K' for c,msg in ui.screen(now,w,h)]
            print('\033[H'+'\r\n'.join(lines)+'\033[J',end='',flush=True)
            if select.select([sys.stdin],[],[],.35)[0]:
                key=os.read(sys.stdin.fileno(),1).decode('ascii',errors='ignore')
                if key in ('q','Q'):
                    break
                if key=='x':
                    ui.token=None
                    ui.jobs,ui.seen,ui.more=[],{},False
                    ui.auth='locked locally'
                    ui.todo.pop('brain',None)
                    ui.pending.pop('brain',None)
                    ui.errors.pop('brain',None)
                    ui.events.clear()
                    ui.view,ui.offset='s',0
                elif key and key in 'stader':
                    ui.view,ui.offset=key,0
                elif key in ('j','k'):
                    ui.offset+=1 if key=='j' else -1
                elif key in URLS:
                    if shutil.which('termux-open-url'):
                        subprocess.Popen(['termux-open-url','https://'+SITE+URLS[key]],
                                         stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL)
                    else:
                        ui.event('yellow','https://'+SITE+URLS[key])
    except KeyboardInterrupt:
        pass
    finally:
        if interactive:
            termios.tcsetattr(sys.stdin,termios.TCSADRAIN,saved)
            print('\033[0m\033[?25h\033[?1049l',end='',flush=True)
        pool.shutdown(wait=False,cancel_futures=True)


if __name__=='__main__':
    sys.exit(main())
