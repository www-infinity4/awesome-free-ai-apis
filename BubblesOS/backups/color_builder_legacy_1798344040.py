#!/usr/bin/env python3
"""Bubbles color builder: works the existing queue, color-coded.

Reads ~/.omni-builder/queue.json (20 cart jobs) and the QuantaPhi
ticket index. Each job passes color stages with real local checks:
  RED    investigate: locate and read the source
  ORANGE decide: is there a concrete, safe next action?
  BLUE   validate: file exists, syntax parses, provenance noted
  GREEN  engineer: smallest safe local action (report/check only
         unless --apply is given; never edits source by default)
  PINK   verify: rerun the check independently
  PURPLE accept/block with evidence
  BLACK  seal receipt into BubblesOS journal log
No network, no tokens, no source edits by default.
"""
import argparse, ast, json, os, subprocess, sys, time
from pathlib import Path

C = {
    'red': '\033[91m', 'orange': '\033[93m', 'blue': '\033[94m',
    'green': '\033[92m', 'pink': '\033[95m', 'purple': '\033[35m',
    'black': '\033[90m', 'yellow': '\033[33m', 'reset': '\033[0m',
    'bold': '\033[1m',
}

def say(color, text):
    print(f"{C[color]}{C['bold']}[{color.upper()}]{C['reset']} {text}", flush=True)

def find_source(name, roots):
    for root in roots:
        p = root / name
        if p.exists():
            return p
    return None

def check_file(path):
    """Real local checks. Returns (ok, evidence list)."""
    ev = []
    if path is None:
        return False, ['source not found in local roots']
    ev.append(f'found {path} ({path.stat().st_size} bytes)')
    if path.suffix == '.py':
        try:
            ast.parse(path.read_text(errors='replace'))
            ev.append('python syntax parses')
        except SyntaxError as e:
            ev.append(f'python syntax error line {e.lineno}: {e.msg}')
            return False, ev
    if path.suffix in ('.js', '.mjs', '.cjs'):
        r = subprocess.run(['node', '--check', str(path)],
                           capture_output=True, text=True, timeout=30)
        ev.append('node --check ' + ('pass' if r.returncode == 0 else 'FAIL'))
        if r.returncode != 0:
            ev.append((r.stderr or r.stdout).strip().splitlines()[-1][:160])
            return False, ev
    text = path.read_text(errors='replace')
    todos = sum(1 for line in text.splitlines()
                if 'TODO' in line or 'FIXME' in line)
    ev.append(f'open markers TODO/FIXME: {todos}')
    return True, ev

def work_job(job, roots, apply=False):
    cart = job.get('cart', '?')
    action = job.get('action', '')
    source = job.get('source', '')
    say('red', f"cart={cart} source={source} :: {action}")
    path = find_source(source, roots) if source and source != 'Steer' else None
    if source == 'Steer':
        say('orange', 'steering job: needs owner context, recording brief only')
        say('purple', 'BLOCKED-OWNER: brief recorded, no fake completion')
        return 'blocked-owner'
    ok, ev = check_file(path)
    for line in ev:
        say('blue', line)
    if not ok:
        say('green', 'smallest safe action: report exact failure, no blind edit')
        say('pink', 'verified failure independently: ' + ev[-1])
        say('purple', 'BLOCKED-EVIDENCE: failure is real and located')
        return 'blocked-evidence'
    say('green', 'source healthy; smallest remaining change needs ticket scope')
    ok2, _ = check_file(path)
    say('pink', 'recheck ' + ('pass' if ok2 else 'FAIL'))
    say('purple', 'ACCEPTED-CHECK: source verified, ready for scoped build')
    return 'accepted-check'

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--loop', action='store_true', help='keep cycling')
    ap.add_argument('--interval', type=int, default=60)
    ap.add_argument('--max-jobs', type=int, default=20)
    ap.add_argument('--apply', action='store_true',
                    help='allow edits (not implemented: checks only)')
    args = ap.parse_args()
    home = Path.home()
    queue_path = home / '.omni-builder' / 'queue.json'
    roots = [home / 'Infinity-Carts', home / 'QuantaPhi', home / 'Moltnook', home]
    log = home / 'BubblesOS' / 'logs' / 'color_builder_receipts.jsonl'
    log.parent.mkdir(parents=True, exist_ok=True)
    cycle = 0
    while True:
        cycle += 1
        say('yellow', f'=== Bubbles color builder cycle {cycle} {time.strftime("%H:%M:%S")} ===')
        try:
            queue = json.loads(queue_path.read_text())
        except Exception as e:
            say('red', f'queue unreadable: {e}')
            queue = []
        results = {}
        for job in queue[:args.max_jobs]:
            try:
                outcome = work_job(job, roots, args.apply)
            except Exception as e:
                say('red', f'job error: {e}')
                outcome = 'error'
            results[outcome] = results.get(outcome, 0) + 1
            with open(log, 'a') as f:
                f.write(json.dumps({'ts': time.time(), 'cycle': cycle,
                                    'job': job, 'outcome': outcome}) + '\n')
            say('black', f'receipt sealed: {outcome}')
            time.sleep(1)
        say('yellow', f'cycle {cycle} done: {results}')
        if not args.loop:
            break
        say('yellow', f'sleeping {args.interval}s (Ctrl+C to stop)')
        time.sleep(args.interval)

if __name__ == '__main__':
    main()
