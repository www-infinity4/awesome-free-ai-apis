#!/data/data/com.termux/files/usr/bin/bash
# Script 99: Infinity Radio shuffle + continual play patch. Backup first.
set -u
{
echo "===== RADIO FIX ====="
date
python3 - <<'PYEOF'
from pathlib import Path
import hashlib, shutil
roots=[Path.home()/'QuantaPhi', Path.home()/'Omni-Traffic-Recovery']
hits=[]
for root in roots:
    if root.exists():
        for p in root.rglob('*'):
            if p.is_file() and p.suffix in ('.html','.js','.mjs') and '.git' not in p.parts:
                try:
                    if 'g7jey7YKYp0' in p.read_text(errors='ignore'):
                        hits.append(p)
                except Exception: pass
print('radio files found', len(hits))
for h in hits: print(h)
if not hits:
    print('VERDICT FAIL no radio embed found'); raise SystemExit
radio_js = r'''
<script>
/* Infinity Radio: shuffle continual play, resume on return, skip errors */
(function(){
  var TRACKS=[
    {id:'vabnZ9-ex7o',title:'Nirvana - Come As You Are'},
    {id:'1jOk8dk-qaU',title:'The Offspring - Come Out and Play'},
    {id:'NUTGr5t3MoY',title:'Green Day - Basket Case'},
    {id:'i8dh9gDzmz8',title:'Green Day - When I Come Around'},
    {id:'g7jey7YKYp0',title:'Infinity Radio'}
  ];
  var last=-1, player=null, started=false;
  function pick(){ var i; do{i=Math.floor(Math.random()*TRACKS.length)}while(i===last&&TRACKS.length>1); last=i; return TRACKS[i]; }
  function frame(){ return document.querySelector('iframe[src*="youtube.com/embed"]'); }
  function load(track){
    var f=frame(); if(!f) return;
    f.src='https://www.youtube.com/embed/'+track.id+'?autoplay=1&controls=1&playsinline=1&enablejsapi=1&rel=0';
    f.title=track.title;
  }
  window.addEventListener('message',function(e){
    try{ var d=JSON.parse(e.data);
      if(d.event==='onStateChange'&&d.info===0) load(pick());
      if(d.event==='onError') load(pick());
    }catch(_){}
  });
  document.addEventListener('visibilitychange',function(){
    if(!document.hidden&&started){ var f=frame();
      if(f) f.contentWindow.postMessage(JSON.stringify({event:'command',func:'playVideo',args:[]}),'*'); }
  });
  document.addEventListener('click',function once(){
    started=true;
    if('wakeLock' in navigator) navigator.wakeLock.request('screen').catch(function(){});
    document.removeEventListener('click',once);
  });
  load(pick());
})();
</script>
'''
for p in hits:
    text=p.read_text(errors='ignore')
    if 'Infinity Radio: shuffle' in text:
        print('already patched',p); continue
    backup=p.with_suffix(p.suffix+'.radio-backup')
    shutil.copy2(p,backup)
    if '</body>' in text:
        text=text.replace('</body>',radio_js+'</body>',1)
    else:
        text=text+radio_js
    p.write_text(text)
    print('patched',p,'backup',backup.name,
          'sha256',hashlib.sha256(text.encode()).hexdigest()[:16])
print('tracks 5 shuffle no-repeat ended->next error->skip visibility-resume wake-lock-on-tap')
print('VERDICT PASS staging patch; commit/push is next step')
PYEOF
echo "===== RADIO FIX COMPLETE ====="
} | tee "$HOME/BubblesOS/logs/radio_fix.txt"
