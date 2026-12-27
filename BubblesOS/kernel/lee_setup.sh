#!/data/data/com.termux/files/usr/bin/bash
# Script 36: prompt for CF token (hidden), find account + workers.
set -u
{
echo "===== LEE SETUP ====="
date
printf 'Paste Cloudflare API token (hidden): '
read -rs TOKEN; echo
[ -n "$TOKEN" ] || { echo "no token entered"; exit 1; }
printf '%s' "$TOKEN" > "$HOME/BubblesOS/.cf-token"
chmod 600 "$HOME/BubblesOS/.cf-token"
echo "token saved private (0600), never printed"
curl -s -m 30 "https://api.cloudflare.com/client/v4/accounts" \
  -H "Authorization: Bearer $TOKEN" > /tmp/cf_accounts.json
python3 - <<'PYEOF'
import json, pathlib
d = json.load(open('/tmp/cf_accounts.json'))
print('accounts success:', d.get('success'))
for a in d.get('result') or []:
    print('-', a.get('name'), a.get('id'))
    pathlib.Path.home().joinpath('BubblesOS/.cf-account').write_text(a.get('id',''))
if d.get('errors'):
    print('errors:', d['errors'])
PYEOF
chmod 600 "$HOME/BubblesOS/.cf-account" 2>/dev/null
ACCT=$(cat "$HOME/BubblesOS/.cf-account" 2>/dev/null)
echo "-- workers list --"
curl -s -m 30 "https://api.cloudflare.com/client/v4/accounts/$ACCT/workers/scripts" \
  -H "Authorization: Bearer $TOKEN" > /tmp/cf_workers.json
python3 - <<'PYEOF'
import json
d = json.load(open('/tmp/cf_workers.json'))
print('workers success:', d.get('success'))
for s in d.get('result') or []:
    print('-', s.get('id'))
if d.get('errors'):
    print('errors:', d['errors'])
PYEOF
echo "-- workers.dev subdomain --"
curl -s -m 30 "https://api.cloudflare.com/client/v4/accounts/$ACCT/workers/subdomain" \
  -H "Authorization: Bearer $TOKEN" > /tmp/cf_sub.json
python3 - <<'PYEOF'
import json
d = json.load(open('/tmp/cf_sub.json'))
print((d.get('result') or {}).get('subdomain'))
PYEOF
echo "===== LEE SETUP COMPLETE ====="
} | tee "$HOME/BubblesOS/logs/lee_setup.txt"
