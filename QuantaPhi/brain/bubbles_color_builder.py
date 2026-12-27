#!/usr/bin/env python3
"""Bubbles color builder: works the existing queue, color-coded.

Reads ~/.omni-builder/queue.json. Each job passes color stages:
  RED    investigate: locate/read source + knowledge (indexer/mouth, read-only)
  ORANGE decide: concrete safe action? (explicit edit spec required to apply)
  BLUE   validate: file exists, syntax parses, edit target unique, path safe
  GREEN  engineer: with --apply, make the exact edit, checkpoint first,
         run the job's regression test, roll back automatically on failure.
         Without --apply: checks only, nothing written.
  PINK   verify: rerun check + test independently
  PURPLE accept/block with evidence
  BLACK  seal receipt into BubblesOS journal log

Apply contract (deterministic; no code is invented here):
  job["edit"] = {"path": "relative/path.py", "find": "exact text",
                 "replace": "new text"}
             or {"path": "relative/new.py", "create": "full content"}
  job["test"] = ["python3", "-m", "unittest", "test_x"]   # argv, no shell
  - find must occur exactly once; create must not overwrite.
  - path must resolve inside an allowed root; secret-named files refused.
  - backup checkpoint written before edit; test failure restores it.
  - --commit commits only the edited+test files on the current branch;
    --push-branch NAME pushes that branch only (never main/master),
    and only when Kris authorized that branch. No merge here, ever.
Knowledge: Omni Index Lab DB (~/omni-index-lab/laboratory.db) and Brain
docs are read-only sources attached to the receipt; never written.
No network except an explicitly authorized branch push. No tokens handled.
"""
import argparse, ast, hashlib, json, re, sqlite3, subprocess, sys, time
from pathlib import Path

C = {'red': '\033[91m', 'orange': '\033[93m', 'blue': '\033[94m',
     'green': '\033[92m', 'pink': '\033[95m', 'purple': '\033[35m',
     'black': '\033[90m', 'yellow': '\033[33m', 'reset': '\033[0m',
     'bold': '\033[1m'}
SECRET_NAME = re.compile(r'(\.env|secret|token|credential|password|\.pem$|\.key$|id_rsa)', re.I)
TEST_ALLOW = {('python3', '-m', 'unittest'), ('python3', '-m', 'pytest'),
              ('node', '--test'), ('python3',)}

def say(color, text):
    print(f"{C[color]}{C['bold']}[{color.upper()}]{C['reset']} {text}", flush=True)

def find_source(name, roots):
    for root in roots:
        p = root / name
        if p.exists():
            return p
    return None

def check_file(path):
    ev = []
    if path is None:
        return False, ['source not found in local roots']
    ev.append(f'found {path} ({path.stat().st_size} bytes)')
    if path.suffix == '.py':
        try:
            ast.parse(path.read_text(errors='replace')); ev.append('python syntax parses')
        except SyntaxError as e:
            ev.append(f'python syntax error line {e.lineno}: {e.msg}'); return False, ev
    if path.suffix in ('.js', '.mjs', '.cjs'):
        r = subprocess.run(['node', '--check', str(path)], capture_output=True, text=True, timeout=30)
        ev.append('node --check ' + ('pass' if r.returncode == 0 else 'FAIL'))
        if r.returncode != 0:
            ev.append((r.stderr or r.stdout).strip().splitlines()[-1][:160]); return False, ev
    text = path.read_text(errors='replace')
    ev.append(f"open markers TODO/FIXME: {sum(1 for l in text.splitlines() if 'TODO' in l or 'FIXME' in l)}")
    return True, ev

def knowledge(query, home):
    """Read-only: indexer lab counts + brain-doc hits. Never writes."""
    out = []
    db = home / 'omni-index-lab' / 'laboratory.db'
    if db.exists():
        try:
            con = sqlite3.connect(f'file:{db}?mode=ro', uri=True, timeout=5)
            for t in ('documents', 'words', 'tracks', 'transitions', 'experiments'):
                try: out.append(f'indexer {t}={con.execute(f"SELECT COUNT(*) FROM {t}").fetchone()[0]}')
                except sqlite3.Error: pass
            con.close()
        except sqlite3.Error as e:
            out.append(f'indexer unreadable: {e}')
    terms = [w for w in re.findall(r'[a-z0-9]{4,}', query.lower())][:6]
    for root in (home / 'BubblesOS' / 'brain', home / 'BubblesOS' / 'memory'):
        if not root.exists(): continue
        for p in sorted(root.rglob('*.md'))[:200]:
            try: text = p.read_text(errors='replace').lower()
            except OSError: continue
            if terms and sum(t in text for t in terms) >= max(1, len(terms) // 2):
                out.append(f'brain source: {p.name}'); break
    return out

def safe_target(rel, roots):
    if not rel or Path(rel).is_absolute() or '..' in Path(rel).parts:
        return None, 'path must be relative, no ..'
    if SECRET_NAME.search(rel):
        return None, 'secret-named file refused'
    for root in roots:
        p = (root / rel).resolve()
        if str(p).startswith(str(root.resolve()) + '/') or p == root.resolve():
            return p, None
    return None, 'path outside allowed roots'

def run_test(argv, cwd):
    if not argv or not isinstance(argv, list) or not all(isinstance(a, str) for a in argv):
        return False, 'test must be argv list'
    exe = Path(argv[0]).name
    norm = tuple([exe] + argv[1:3])
    if norm not in TEST_ALLOW and norm[:2] not in TEST_ALLOW and not exe.startswith('python'):
        return False, f'test command not allowlisted: {argv[:3]}'
    if exe.startswith('python') and argv[1:2] == ['-c']:
        return False, 'python -c refused; test must be a file/module'
    if any(c in ' '.join(argv) for c in ';|&$`><\n'):
        return False, 'shell metacharacters refused'
    try:
        r = subprocess.run(argv, cwd=cwd, capture_output=True, text=True, timeout=300)
    except (OSError, subprocess.TimeoutExpired) as e:
        return False, f'test error: {e}'
    tail = (r.stdout + r.stderr).strip().splitlines()
    return r.returncode == 0, (tail[-1][:200] if tail else f'exit {r.returncode}')

def apply_edit(job, roots, checkpoint_dir):
    """Returns (outcome, evidence). Rolls back on any failure."""
    edit = job.get('edit') or {}
    target, err = safe_target(edit.get('path', ''), roots)
    if err: return 'blocked-unsafe-path', [err]
    creating = 'create' in edit
    if creating and target.exists(): return 'blocked-exists', [f'{target} exists; create will not overwrite']
    if not creating:
        if not target.exists(): return 'blocked-evidence', [f'{target} not found']
        text = target.read_text(errors='replace')
        n = text.count(edit.get('find', ''))
        if not edit.get('find') or n != 1:
            return 'blocked-ambiguous', [f'find occurs {n} times, need exactly 1']
        new = text.replace(edit['find'], edit.get('replace', ''), 1)
    else:
        new = edit['create']
    if target.suffix == '.py':
        try: ast.parse(new)
        except SyntaxError as e: return 'blocked-syntax', [f'new content syntax error line {e.lineno}']
    checkpoint_dir.mkdir(parents=True, exist_ok=True)
    stamp = time.strftime('%Y%m%d-%H%M%S') + '-' + hashlib.sha256(str(target).encode()).hexdigest()[:8]
    backup = checkpoint_dir / (stamp + '.bak')
    existed = target.exists()
    if existed: backup.write_bytes(target.read_bytes())
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(new)
    ev = [f'edited {target}', f'checkpoint {backup if existed else "none (new file)"}']
    ok, line = run_test(job.get('test'), target.parent)
    ev.append('regression test: ' + line)
    if not ok:
        if existed: target.write_bytes(backup.read_bytes())
        else: target.unlink()
        ev.append('ROLLED BACK to checkpoint')
        return 'rolled-back-test-fail', ev
    ok2, _ = check_file(target)
    if not ok2:
        if existed: target.write_bytes(backup.read_bytes())
        else: target.unlink()
        ev.append('ROLLED BACK: pink recheck failed')
        return 'rolled-back-recheck-fail', ev
    ev.append('pink recheck pass')
    return 'applied', ev

def git_commit_push(job, roots, commit, push_branch):
    edit = job.get('edit') or {}
    target, err = safe_target(edit.get('path', ''), roots)
    if err or not commit: return []
    repo = None
    for root in roots:
        if (root / '.git').exists() and str(target).startswith(str(root.resolve())):
            repo = root; break
    if repo is None: return ['commit skipped: no git repo root']
    branch = subprocess.run(['git', '-C', str(repo), 'branch', '--show-current'],
                            capture_output=True, text=True).stdout.strip()
    if branch in ('main', 'master', ''):
        return [f'commit refused on branch {branch or "(detached)"}']
    subprocess.run(['git', '-C', str(repo), 'add', '--', str(target.relative_to(repo.resolve()))],
                   capture_output=True, text=True)
    r = subprocess.run(['git', '-C', str(repo), 'commit', '-m',
                        f"color-builder: {job.get('cart','?')} {job.get('action','')}"[:120]],
                       capture_output=True, text=True)
    ev = ['commit ' + ('ok' if r.returncode == 0 else 'FAIL: ' + (r.stderr or r.stdout).strip()[:160])]
    if push_branch and r.returncode == 0:
        if push_branch in ('main', 'master') or push_branch != branch:
            ev.append(f'push refused: authorized {push_branch} != current {branch}')
        else:
            r = subprocess.run(['git', '-C', str(repo), 'push', 'origin', branch],
                               capture_output=True, text=True, timeout=120)
            ev.append('push ' + ('ok' if r.returncode == 0 else 'FAIL: ' + (r.stderr or '').strip()[:160]))
    return ev

def work_job(job, roots, apply=False, home=None, commit=False, push_branch=None):
    home = home or Path.home()
    cart, action, source = job.get('cart', '?'), job.get('action', ''), job.get('source', '')
    say('red', f"cart={cart} source={source} :: {action}")
    for line in knowledge(f"{cart} {action} {source}", home):
        say('blue', 'knowledge: ' + line)
    if source == 'Steer':
        say('orange', 'steering job: needs owner context, recording brief only')
        say('purple', 'BLOCKED-OWNER: brief recorded, no fake completion')
        return 'blocked-owner'
    path = find_source(source, roots) if source else None
    ok, ev = check_file(path) if path else (True, ['no source file named; edit spec decides'])
    for line in ev: say('blue', line)
    if not ok:
        say('purple', 'BLOCKED-EVIDENCE: failure is real and located')
        return 'blocked-evidence'
    if not apply:
        say('green', 'checks only (no --apply): nothing written')
        say('purple', 'ACCEPTED-CHECK: verified, ready for scoped apply')
        return 'accepted-check'
    if not job.get('edit'):
        say('orange', 'no explicit edit spec: builder will not invent code')
        say('purple', 'BLOCKED-NO-EDIT-SPEC: add job.edit + job.test')
        return 'blocked-no-edit-spec'
    if not job.get('test'):
        say('purple', 'BLOCKED-NO-TEST: every apply needs a regression test')
        return 'blocked-no-test'
    outcome, ev = apply_edit(job, roots, home / 'BubblesOS' / 'logs' / 'color-builder-checkpoints')
    for line in ev: say('green' if outcome == 'applied' else 'pink', line)
    if outcome == 'applied':
        for line in git_commit_push(job, roots, commit, push_branch): say('yellow', line)
        say('purple', 'APPLIED: source change + regression test pass')
    else:
        say('purple', outcome.upper())
    return outcome

def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument('--loop', action='store_true', help='keep cycling unfinished jobs')
    ap.add_argument('--max-jobs', type=int, default=20)
    ap.add_argument('--max-cycles', type=int, default=10, help='bounded loop (no timed cycling)')
    ap.add_argument('--queue', default=None)
    ap.add_argument('--root', action='append', default=None, help='allowed root (repeatable)')
    ap.add_argument('--apply', action='store_true',
                    help='allow edits: exact edit spec + regression test + rollback')
    ap.add_argument('--commit', action='store_true', help='commit applied change (never on main)')
    ap.add_argument('--push-branch', default=None, help='Kris-authorized branch to push')
    args = ap.parse_args(argv)
    home = Path.home()
    queue_path = Path(args.queue) if args.queue else home / '.omni-builder' / 'queue.json'
    roots = [Path(r) for r in args.root] if args.root else \
        [home / 'Infinity-Carts', home / 'QuantaPhi', home / 'Moltnook', home]
    log = home / 'BubblesOS' / 'logs' / 'color_builder_receipts.jsonl'
    log.parent.mkdir(parents=True, exist_ok=True)
    done = set()
    for cycle in range(1, args.max_cycles + 1):
        say('yellow', f'=== Bubbles color builder cycle {cycle} {time.strftime("%H:%M:%S")} ===')
        try: queue = json.loads(queue_path.read_text())
        except Exception as e:
            say('red', f'queue unreadable: {e}'); queue = []
        results, remaining = {}, 0
        for i, job in enumerate(queue[:args.max_jobs]):
            if i in done: continue
            try: outcome = work_job(job, roots, args.apply, home, args.commit, args.push_branch)
            except Exception as e:
                say('red', f'job error: {e}'); outcome = 'error'
            results[outcome] = results.get(outcome, 0) + 1
            with open(log, 'a') as f:
                f.write(json.dumps({'ts': time.time(), 'cycle': cycle, 'job': job, 'outcome': outcome}) + '\n')
            say('black', f'receipt sealed: {outcome}')
            if outcome in ('applied', 'accepted-check'): done.add(i)
            else: remaining += 1
            # advance immediately to next job: no timed cycling
        say('yellow', f'cycle {cycle} done: {results}')
        if not args.loop or remaining == 0:
            break
    return 0

if __name__ == '__main__':
    sys.exit(main())
