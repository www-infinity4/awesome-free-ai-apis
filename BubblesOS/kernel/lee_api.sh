#!/data/data/com.termux/files/usr/bin/bash
# Script 35: list Cloudflare workers via API. Token stays on phone.
set -u
TOKEN_FILE="$HOME/BubblesOS/.cf-token"
ACCT_FILE="$HOME/BubblesOS/.cf-account"
{
echo "===== LEE API ====="
date
if [ ! -s "$TOKEN_FILE" ] || [ ! -s "$ACCT_FILE" ]; then
  echo "Missing token/account files. Create them (values never leave phone):"
  echo "  printf '%s' 'YOUR_TOKEN' > $TOKEN_FILE; chmod 600 $TOKEN_FILE"
  echo "  printf '%s' 'YOUR_ACCOUNT_ID' > $ACCT_FILE; chmod 600 $ACCT_FILE"
  exit 1
fi
TOKEN=$(cat "$TOKEN_FILE"); ACCT=$(cat "$ACCT_FILE")
echo "-- workers list --"
curl -s -m 30 "https://api.cloudflare.com/client/v4/accounts/$ACCT/workers/scripts" \
  -H "Authorization: Bearer $TOKEN" | python3 -c \
  'import json,sys; d=json.load(sys.stdin); print("success:",d.get("success"));
   [print("-",s.get("id")) for s in d.get("result") or []]'
echo "-- workers.dev subdomain --"
curl -s -m 30 "https://api.cloudflare.com/client/v4/accounts/$ACCT/workers/subdomain" \
  -H "Authorization: Bearer $TOKEN" | python3 -c \
  'import json,sys; d=json.load(sys.stdin); print((d.get("result") or {}).get("subdomain"))'
echo "===== LEE API COMPLETE ====="
} | tee "$HOME/BubblesOS/logs/lee_api.txt"
