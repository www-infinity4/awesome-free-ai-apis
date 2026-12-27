#!/usr/bin/env python3
"""Bubbles self-repair loop v1: watch CI, ask adviser, receipt.
RED watch -> ORANGE decide -> BLUE context -> GREEN adviser patch
proposal -> PINK verify (dry-run default) -> PURPLE accept/block
-> BLACK receipt. Adviser: Cloudflare Bubbles assist endpoint
(Lee), 429-aware, retrieval fallback note. No push without --apply
and owner approval recorded.
"""
import argparse, json, time, urllib.request, urllib.error
from pathlib import Path

C = {'red':'\033[91m','orange':'\033[93m','blue':'\033[94m',
     'green':'\033[92m','pink':'\033[95m','purple':'\033[35m',
     'black':'\033[90m','reset':'\033[0m','bold':'\033[1m'}
def say(color, text):
    print(f"{C[color]}{C['bold']}[{color.upper()}]{C['reset']} {text}", flush=True)

REPOS = ['www-infinity4/awesome-free-ai-apis', 'www-infinity4/Moltnook',
         'www-infinity4/QuantaPhi']
ADVISER = 'https://bubbles-tools.marvaseater.workers.dev/v1/assist'

def get_json(url):
    req = urllib.request.Request(url, headers={'Accept':'application/vnd.github+json',
                                                'User-Agent':'bubbles-repair'})
    with urllib.request.urlopen(req, timeout=30) as r:
        return json.loads(r.read())

def watch_failures():
    failures = []
    for repo in REPOS:
        try:
            data = get_json(f'https://api.github.com/repos/{repo}/actions/runs?per_page=10')
        except Exception as e:
            say('red', f'{repo}: watch error {e}')
            continue
        for run in data.get('workflow_runs', []):
            if run.get('conclusion') == 'failure':
                failures.append({'repo': repo, 'workflow': run['name'],
                                 'run': run['run_number'], 'id': run['id'],
                                 'head': run['head_sha'][:12],
                                 'url': run['html_url']})
    return failures

def ask_adviser(failure):
    payload = {'request': (f"CI failure: {failure['workflow']} run "
               f"#{failure['run']} in {failure['repo']} at {failure['head']}. "
               'Suggest the smallest repair and the exact check that proves it. '
               'Do not claim execution or request secrets.'),
               'mcp': False,
               'context': {'application':'QuantaPhi','task':'self-repair',
                           'requireCloudflare': True}}
    req = urllib.request.Request(ADVISER, data=json.dumps(payload).encode(),
        headers={'Content-Type':'application/json','Accept':'application/json'},
        method='POST')
    try:
        with urllib.request.urlopen(req, timeout=90) as r:
            data = json.loads(r.read(1048576))
        return data.get('output') or data.get('answer') or data.get('reply') or ''
    except urllib.error.HTTPError as e:
        return f'adviser HTTP {e.code}' + (' rate-limited, fallback retrieval' if e.code==429 else '')
    except Exception as e:
        return f'adviser unavailable: {e}'

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--loop', action='store_true')
    ap.add_argument('--interval', type=int, default=900)
    ap.add_argument('--max-repairs', type=int, default=3)
    args = ap.parse_args()
    log = Path.home()/'BubblesOS/logs/repair_receipts.jsonl'
    log.parent.mkdir(parents=True, exist_ok=True)
    seen = set()
    while True:
        say('red', 'watching CI for failures...')
        failures = [f for f in watch_failures() if f['id'] not in seen]
        say('red', f'{len(failures)} new failures')
        for failure in failures[:args.max_repairs]:
            seen.add(failure['id'])
            say('orange', f"repair candidate: {failure['repo']} {failure['workflow']} #{failure['run']}")
            say('blue', f"context: head {failure['head']} {failure['url']}")
            say('green', 'asking Lee/Cloudflare adviser for smallest patch...')
            proposal = ask_adviser(failure)
            say('green', 'proposal: ' + proposal[:300].replace('\n',' '))
            say('pink', 'dry-run: patch not applied; verification pending owner approval')
            say('purple', 'BLOCKED-APPROVAL: proposal recorded, no fake fix claimed')
            with open(log,'a') as f:
                f.write(json.dumps({'ts':time.time(),'failure':failure,
                                    'proposal':proposal[:4000],
                                    'outcome':'blocked-approval'})+'\n')
            say('black', 'receipt sealed')
        if not args.loop:
            break
        say('red', f'sleeping {args.interval}s')
        time.sleep(args.interval)

if __name__ == '__main__':
    main()
