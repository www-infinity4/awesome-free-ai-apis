#!/data/data/com.termux/files/usr/bin/bash
# Script 63: surface real error detail, PR it. No deploy yet.
set -u
Q="$HOME/QuantaPhi"
{
echo "===== ERROR DETAIL FIX ====="
date
cd "$Q"
git checkout -B brain-error-detail origin/main
python3 - <<'PYEOF'
import pathlib
p = pathlib.Path('workers/infinity-brain-clock/worker.js')
s = p.read_text()
s = s.replace(
 "return output(request,{ok:false,error:'owner_ticket_request_failed'},500);",
 "return output(request,{ok:false,error:'owner_ticket_request_failed',detail:String(error?.message||error).slice(0,300)},500);", 1)
s = s.replace(
 "}catch{return output(request,{ok:false,error:'conversation_sync_failed'},500)}",
 "}catch(error){return output(request,{ok:false,error:'conversation_sync_failed',detail:String(error?.message||error).slice(0,300)},500)}", 1)
p.write_text(s)
print('patched', s.count('detail:String'))
PYEOF
node --check workers/infinity-brain-clock/worker.js && echo "syntax OK"
git diff --stat
git add workers/infinity-brain-clock/worker.js
git commit -m "Brain: surface real error detail on ticket/conversation failures"
git push origin brain-error-detail
gh pr create --repo www-infinity4/QuantaPhi --head brain-error-detail \
  --base main --title "Brain: surface real error detail" \
  --body "Catch-all 500s hid root cause of owner_ticket_request_failed. Owner-directed diagnostics."
echo "===== ERROR DETAIL FIX COMPLETE ====="
} | tee "$HOME/BubblesOS/logs/error_detail_fix.txt"
