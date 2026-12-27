#!/data/data/com.termux/files/usr/bin/bash
# Script 32: wire retrieval mouth into Local Bubbles chat, restart, test.
set -u
LB=$(ls -d "$HOME"/.infinity/local-bubbles.* 2>/dev/null | head -1)
{
echo "===== MOUTH WIRE ====="
date
cp -n "$LB/launch.mjs" "$LB/launch.mjs.stories-backup" 2>/dev/null || true
python3 - "$LB/launch.mjs" <<'PYEOF'
import pathlib, sys
p = pathlib.Path(sys.argv[1])
t = p.read_text()
t = t.replace("const model = 'stories15M-local';",
              "const model = 'bubbles-retrieval';")
old_start = t.index('  const {stdout} = await run(')
old_end = t.index('  return {', old_start)
new_block = """  const {stdout} = await run(
    'python3',
    [home + '/BubblesOS/brain/bubbles_mouth.py', prompt],
    {timeout: 60000, maxBuffer: 262144}
  );
  const parsed = JSON.parse(stdout);
  let reply = parsed.reply || '';
  if (parsed.sources && parsed.sources.length)
    reply += '\\n\\nSources: ' + parsed.sources.join(', ');
  if (!reply) throw Error('empty_reply');

"""
t = t[:old_start] + new_block + t[old_end:]
t = t.replace("if (Buffer.byteLength(prompt) > 120)",
              "if (Buffer.byteLength(prompt) > 500)")
p.write_text(t)
print('launch.mjs patched: retrieval mouth wired')
PYEOF
echo "-- restart Bubbles server --"
pkill -f 'node launch.mjs' 2>/dev/null; sleep 2
cd "$LB"
nohup node launch.mjs > "$HOME/BubblesOS/logs/local_bubbles_server.log" 2>&1 &
echo "started pid $!"
sleep 5
tail -5 "$HOME/BubblesOS/logs/local_bubbles_server.log"
echo "-- chat test --"
curl -s -m 70 -X POST http://127.0.0.1:8790/chat \
  -H 'Content-Type: application/json' \
  -H 'Origin: http://127.0.0.1:8790' \
  -d '{"prompt":"How does the color builder verify work?"}'; echo
echo "===== MOUTH WIRE COMPLETE ====="
} | tee "$HOME/BubblesOS/logs/mouth_wire.txt"
