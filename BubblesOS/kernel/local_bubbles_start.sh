#!/data/data/com.termux/files/usr/bin/bash
# Script 27: restart Local Bubbles brain server, verify it answers.
set -u
LB=$(ls -d "$HOME"/.infinity/local-bubbles.* 2>/dev/null | head -1)
{
echo "===== LOCAL BUBBLES START ====="
date
echo "dir: $LB"
ls -la "$HOME/bin/infinity-llama2" "$HOME/.infinity/local-ai/stories15M.bin" 2>/dev/null
echo "-- chat server routes --"
grep -nE "url|pathname|/chat|/health|listen|8790" \
  "$HOME/QuantaPhi/distributed-vault/local-chat-server.mjs" | head -20
if curl -s -m 3 -o /dev/null http://127.0.0.1:8790/; then
  echo "already running"
else
  cd "$LB"
  nohup node launch.mjs > "$HOME/BubblesOS/logs/local_bubbles_server.log" 2>&1 &
  echo "started pid $!"
  sleep 5
fi
tail -10 "$HOME/BubblesOS/logs/local_bubbles_server.log" 2>/dev/null
echo "-- health check --"
curl -s -m 5 -w '\nHTTP %{http_code}\n' http://127.0.0.1:8790/ | head -20
echo "===== LOCAL BUBBLES START COMPLETE ====="
} | tee "$HOME/BubblesOS/logs/local_bubbles_start.txt"
