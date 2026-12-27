#!/data/data/com.termux/files/usr/bin/bash
# Script 30: brain up, Bubbles up, verify both, one chat test.
set -u
LB=$(ls -d "$HOME"/.infinity/local-bubbles.* 2>/dev/null | head -1)
{
echo "===== BUBBLES UP ====="
date
echo "-- start brain (fresh-local, port 18791) --"
bash "$HOME/.infinity/mesh93/fresh-local.sh" --fresh-local
echo "-- brain health --"
curl -s -m 3 http://127.0.0.1:18791/health; echo
echo "-- start Local Bubbles (port 8790) --"
if curl -s -m 3 -o /dev/null http://127.0.0.1:8790/; then
  echo "already running"
else
  cd "$LB"
  nohup node launch.mjs > "$HOME/BubblesOS/logs/local_bubbles_server.log" 2>&1 &
  echo "started pid $!"
  sleep 5
fi
tail -5 "$HOME/BubblesOS/logs/local_bubbles_server.log" 2>/dev/null
echo "-- bubbles health --"
curl -s -m 5 -o /dev/null -w 'HTTP %{http_code}\n' http://127.0.0.1:8790/
echo "-- chat test --"
curl -s -m 70 -X POST http://127.0.0.1:8790/chat \
  -H 'Content-Type: application/json' \
  -d '{"prompt":"Hello Bubbles, are you awake?"}'; echo
echo "===== BUBBLES UP COMPLETE ====="
} | tee "$HOME/BubblesOS/logs/bubbles_up.txt"
