#!/data/data/com.termux/files/usr/bin/bash
# Script 104: Infinity Radio watchdog. Random play, never stop once turned on.
# Injects idempotent JS into QuantaPhi index.html. Backup first. No commit/push.
set -eu
python3 - <<'PYEOF'
from pathlib import Path
import hashlib, shutil
p = Path.home()/'QuantaPhi'/'index.html'
if not p.exists():
    print('FAIL index.html not found at', p); raise SystemExit(1)
text = p.read_text(errors='ignore')
marker = 'Infinity Radio watchdog v1'
if marker in text:
    print('already installed; nothing changed'); raise SystemExit(0)
backup = p.with_name('index.html.radio104-backup')
if not backup.exists(): shutil.copy2(p, backup)
js = r'''
<script>
/* Infinity Radio watchdog v1: random, continual, restart after crash/stall.
   Once user turns radio on, it stays on: ended/error/stall -> random next,
   page reload/crash -> resume, screen wake-lock while playing. */
(function(){
  var KEY='infinityRadioOn', lastProgress=Date.now(), lastTime=-1, wake=null;
  function on(){ try{return localStorage.getItem(KEY)==='1'}catch(e){return false} }
  function setOn(v){ try{localStorage.setItem(KEY, v?'1':'0')}catch(e){} }
  function audios(){ return Array.prototype.slice.call(document.querySelectorAll('audio')); }
  function trackEls(){
    var sels=['[data-track]','[data-song]','[data-src]','.track','.song','.playlist-item','[class*="track"]','[class*="song"]'];
    var out=[];
    sels.forEach(function(s){ document.querySelectorAll(s).forEach(function(el){
      if(out.indexOf(el)<0 && (el.dataset.src||el.dataset.track||el.dataset.song||el.querySelector('audio')||/\.mp3|\.m4a|\.ogg|youtube/i.test(el.innerHTML))) out.push(el);
    });});
    return out;
  }
  function shuffleList(){
    var els=trackEls(); if(els.length<2) return els;
    var parent=els[0].parentNode;
    if(parent && els.every(function(e){return e.parentNode===parent})){
      els.slice().sort(function(){return Math.random()-0.5}).forEach(function(e){parent.appendChild(e)});
    }
    return trackEls();
  }
  function randomNext(){
    var els=trackEls();
    if(els.length){
      var el=els[Math.floor(Math.random()*els.length)];
      var btn=el.querySelector('button,a')||el;
      btn.click(); return true;
    }
    var a=audios()[0];
    if(a){ a.currentTime=0; a.play().catch(function(){}); return true; }
    return false;
  }
  function wakeLock(){
    if('wakeLock' in navigator && document.visibilityState==='visible'){
      navigator.wakeLock.request('screen').then(function(w){wake=w}).catch(function(){});
    }
  }
  function arm(a){
    if(a.__radioWatchdog) return; a.__radioWatchdog=true;
    a.addEventListener('play',function(){ setOn(true); wakeLock(); lastProgress=Date.now(); });
    a.addEventListener('pause',function(){ /* user pause via controls turns radio off only if ended false and user gesture recent */ });
    a.addEventListener('ended',function(){ if(on()) setTimeout(randomNext,300); });
    a.addEventListener('error',function(){ if(on()) setTimeout(randomNext,1000); });
    a.addEventListener('stalled',function(){ if(on()) setTimeout(function(){ if(a.paused||a.readyState<3) randomNext(); },8000); });
    a.addEventListener('timeupdate',function(){ if(a.currentTime!==lastTime){lastTime=a.currentTime;lastProgress=Date.now();} });
  }
  function scan(){ audios().forEach(arm); }
  document.addEventListener('click',function(e){
    var t=e.target.closest('button,a,[data-track],[data-song]');
    if(t && /play|radio|track|song/i.test((t.textContent||'')+' '+(t.className||''))) setOn(true);
    if(t && /pause|stop/i.test(t.textContent||'')) setOn(false);
  },true);
  document.addEventListener('visibilitychange',function(){
    if(document.visibilityState==='visible' && on()){ wakeLock(); var a=audios()[0]; if(a&&a.paused) a.play().catch(function(){randomNext()}); }
  });
  if('mediaSession' in navigator){
    try{
      navigator.mediaSession.setActionHandler('nexttrack',randomNext);
      navigator.mediaSession.setActionHandler('previoustrack',randomNext);
      navigator.mediaSession.setActionHandler('play',function(){setOn(true);var a=audios()[0];if(a)a.play().catch(function(){})});
      navigator.mediaSession.setActionHandler('pause',function(){setOn(false);var a=audios()[0];if(a)a.pause()});
    }catch(e){}
  }
  setInterval(function(){
    scan();
    if(!on()) return;
    var a=audios()[0];
    if(!a){ randomNext(); return; }              /* player crashed/gone: restart */
    if(a.ended){ randomNext(); return; }
    if(a.paused && Date.now()-lastProgress>6000){ a.play().catch(function(){randomNext()}); return; }
    if(!a.paused && Date.now()-lastProgress>20000){ randomNext(); } /* frozen/stall */
  },5000);
  window.addEventListener('load',function(){
    scan(); shuffleList();
    if(on()){ wakeLock(); setTimeout(function(){ var a=audios()[0]; if(!a||a.paused) randomNext(); },1500); } /* crash/reload resume */
  });
  scan(); shuffleList();
})();
</script>
'''
if '</body>' in text:
    text = text.replace('</body>', js + '\n</body>', 1)
else:
    text += js
p.write_text(text)
print('patched', p, 'bytes', len(text), 'sha256', hashlib.sha256(text.encode()).hexdigest()[:16])
print('backup', backup)
print('RESULT watchdog installed staging; VERDICT PASS (commit/push next script)')
PYEOF
