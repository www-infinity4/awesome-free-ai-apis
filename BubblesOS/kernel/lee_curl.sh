#!/data/data/com.termux/files/usr/bin/bash
# Script 33: probe Lee/Cloudflare adviser endpoint shapes. READ-ONLY.
set -u
{
echo "===== LEE CURL ====="
date
echo "-- GET root --"
curl -s -m 15 -w '\nHTTP %{http_code}\n' \
  https://bubbles-tools.marvaseater.workers.dev/ | head -20
echo "-- POST assist minimal --"
curl -s -m 60 -w '\nHTTP %{http_code}\n' -X POST \
  https://bubbles-tools.marvaseater.workers.dev/v1/assist \
  -H 'Content-Type: application/json' \
  -H 'Origin: https://quantaphi.org' \
  -H 'Referer: https://quantaphi.org/bubbles' \
  -d '{"request":"Say hello in one sentence.","mcp":true,"context":{"application":"QuantaPhi","task":"terminal-chat","requireCloudflare":true}}' | head -30
echo "===== LEE CURL COMPLETE ====="
} | tee "$HOME/BubblesOS/logs/lee_curl.txt"
