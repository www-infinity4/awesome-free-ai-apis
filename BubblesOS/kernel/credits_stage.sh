#!/data/data/com.termux/files/usr/bin/bash
# Script 94: credits staging test. Temp journal, key in memory only.
set -u
{
echo "===== CREDITS STAGE ====="
date
cd "$HOME/BubblesOS/session4-code"
python3 - <<'PYEOF'
import json, os, secrets, tempfile
from pathlib import Path
import credits
key = secrets.token_bytes(32)
op, owner = 'bubbles-staging', 'kris-watson'
with tempfile.TemporaryDirectory() as td:
    path = Path(td) / 'wallet.sqlite'
    credits.setup(path, key, op, owner, 0, ['prior-event-1'])
    def receipt(event, seq, actor, beneficiary, kind, action):
        p = {'event': event, 'seq': seq, 'operation': op,
             'owner': owner, 'actor': actor,
             'beneficiary': beneficiary, 'kind': kind,
             'action': action, 'amount': 1,
             'request': 'req-' + event, 'completed': True}
        return json.dumps({'payload': p,
                           'signature': credits.tag(key, p)}).encode()
    cases = [
        ('GIT owner via other actor',
         receipt('e1', 1, 'other-user', owner, 'GIT', 'github.commit'),
         'accepted'),
        ('GIT to non-owner refused',
         receipt('e2', 2, 'other-user', 'other-user', 'GIT', 'github.commit'),
         'owner_required'),
        ('BIT to actor',
         receipt('e3', 3, 'other-user', 'other-user', 'BIT', 'turn.accepted'),
         'accepted'),
        ('BIT to non-actor refused',
         receipt('e4', 4, 'other-user', owner, 'BIT', 'turn.accepted'),
         'turn_required'),
        ('replay refused',
         receipt('e1', 1, 'other-user', owner, 'GIT', 'github.commit'),
         'event_replay'),
        ('prior baseline refused',
         receipt('prior-event-1', 5, owner, owner, 'GIT', 'github.commit'),
         'event_replay'),
    ]
    ok = 0
    for name, raw, want in cases:
        got = credits.submit(path, key, raw)
        print(name, got, 'OK' if got == want else f'FAIL want {want}')
        ok += got == want
    print(f'RESULT {ok}/{len(cases)}')
    print('VERDICT', 'PASS' if ok == len(cases) else 'FAIL')
PYEOF
echo "===== CREDITS STAGE COMPLETE ====="
} | tee "$HOME/BubblesOS/logs/credits_stage.txt"
