#!/data/data/com.termux/files/usr/bin/bash
# Script 26: read local Bubbles brain + terminal launcher. READ-ONLY.
set -u
LB=$(ls -d "$HOME"/.infinity/local-bubbles.* 2>/dev/null | head -1)
{
echo "===== LOCAL BUBBLES READ ====="
date
echo "dir: $LB"
wc -l "$LB/launch.mjs" "$LB/connector.mjs" "$HOME/bubbles-terminal/bubbles.py" 2>/dev/null
echo "-- bin/bubbles --"
cat "$HOME/bin/bubbles"
echo "-- bubbles-terminal/bubbles.py --"
cat "$HOME/bubbles-terminal/bubbles.py"
echo "-- launch.mjs head 60 --"
head -60 "$LB/launch.mjs"
echo "-- server.log tail --"
tail -20 "$LB/server.log" 2>/dev/null
echo "-- port 8790 listening? --"
curl -s -m 3 -o /dev/null -w '%{http_code}\n' http://127.0.0.1:8790/ || echo "not responding"
echo "===== LOCAL BUBBLES READ COMPLETE ====="
} | tee "$HOME/BubblesOS/logs/local_bubbles_read.txt"
