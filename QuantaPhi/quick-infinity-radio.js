/* QuantaPhi quick radio: a one-tap, on-page sampler of Infinity Radio's
   existing public-domain-composition piano playlist. The full station owns
   Music Quant attribution and the broader rotating catalog. Nothing plays
   until a person presses Play. */
(() => {
  'use strict';
  const anchor = document.getElementById('qtraffic');
  if (!anchor || document.getElementById('infinityRadioQuick')) return;
  // One shared catalog for QuantaPhi, Oracle Octaves, and the full station.
  const CATALOG_URL = '/infinity-radio/oracle-track-feed.json?v=20261102-full-catalog1';
  const CACHE_KEY = 'infinityRadio:quickFullCatalog:v1';
  // Same-origin copy of the verified 274-track feed (see ticket 1915).
  const STABLE_CATALOG='/quick-radio-catalog.json';
  const allowedHosts = new Set(['archive.org','www.archive.org','orangefreesounds.com','www.orangefreesounds.com']);
  let tracks = [];
  function validTrack(track) {
    if (!track || typeof track.title!=='string' || !track.title.trim() || typeof track.url!=='string') return false;
    try {
      const url = new URL(track.url);
      return url.protocol==='https:' && allowedHosts.has(url.hostname) &&
        !url.username && !url.password && /\.(mp3|ogg)$/i.test(url.pathname);
    } catch (_) { return false; }
  }
  function mergeTracks(incoming,old) {
    const result=[],seen=new Set();
    for(const track of [...incoming,...old]) {
      if(!validTrack(track)||seen.has(track.url))continue;
      seen.add(track.url); result.push({title:track.title.slice(0,180),url:track.url});
    }
    return result;
  }
  const style = document.createElement('style');
  style.textContent = `
    #infinityRadioQuick{box-sizing:border-box;display:flex;flex-wrap:wrap;gap:10px;align-items:center;margin:9px 0 12px;padding:10px 12px;
      border:1px solid #9fcecc;border-radius:16px;background:linear-gradient(115deg,#e8faf7,#fff);color:#163e4b;
      box-shadow:0 4px 15px #184e4d12}
    #irQuickPlay{flex:none;width:48px;height:48px;min-height:48px;border:0;border-radius:50%;padding:0;
      display:grid;place-items:center;background:#136a76;color:#fff;font-size:22px;cursor:pointer}
    #irQuickShuffle[aria-pressed="true"]{background:#136a76;color:white}
    #irQuickShuffle,#irQuickNext{flex:none;min-width:44px;min-height:44px;border:1px solid #b5d6d7;border-radius:10px;background:#fff;color:#155164;font-size:18px;cursor:pointer}\n    #irQuickPlay:disabled,#irQuickNext:disabled{opacity:.5;cursor:default}\n    #irQuickPlay:focus-visible,#irQuickNext:focus-visible,#irQuickStation:focus-visible{outline:3px solid #9c5dd6;outline-offset:3px}
    #infinityRadioQuick .ir-quick-copy{flex:1 1 auto;min-width:0}
    #infinityRadioQuick .ir-quick-title{display:block;font-weight:900;font-size:14px;line-height:1.3}
    #infinityRadioQuick .ir-quick-status{display:block;max-width:100%;color:#43646a;font-size:11px;line-height:1.3;overflow-wrap:anywhere}
    #infinityRadioQuick .ir-quick-search{display:flex;gap:8px;flex:1 0 100%;min-width:0;margin:2px 0 0}
    #irQuickQuery{flex:1 1 auto;min-width:0;min-height:44px;border:1px solid #b5d6d7;border-radius:11px;background:#fff;color:#163e4b;font-size:15px;padding:9px 11px}
    #irQuickSearchButton{flex:none;min-height:44px;border:0;border-radius:11px;padding:8px 12px;background:#136a76;color:#fff;font-size:14px;font-weight:800;cursor:pointer}
    #irQuickQuery:focus-visible,#irQuickSearchButton:focus-visible{outline:3px solid #9c5dd6;outline-offset:3px}
    #irQuickStation{flex:none;display:inline-flex;align-items:center;justify-content:center;min-height:44px;padding:5px 10px;
      border:1px solid #b5d6d7;border-radius:11px;color:#155164;background:#fff;font-size:12px;font-weight:850;text-decoration:none}
    @media(max-width:360px){#infinityRadioQuick{flex-wrap:wrap}#irQuickStation{margin-left:58px}}
  `;
  document.head.appendChild(style);
  const bar = document.createElement('aside');
  bar.id = 'infinityRadioQuick';
  bar.setAttribute('aria-label','Infinity Radio quick player');
  const play = document.createElement('button');
  play.id = 'irQuickPlay';
  play.type = 'button';
  play.disabled = true;
  play.textContent = '▶';
  play.setAttribute('aria-label','Play Infinity Radio');
  play.setAttribute('aria-pressed','false');
  const copy = document.createElement('div');
  copy.className = 'ir-quick-copy';
  const title = document.createElement('strong');
  title.className = 'ir-quick-title';
  title.textContent = '∞ Infinity Radio';
  const status = document.createElement('span');
  status.className = 'ir-quick-status';
  status.setAttribute('role','status');
  status.textContent = 'Loading complete song collection…';
  copy.append(title,status);
  const open = document.createElement('a');
  open.id = 'irQuickStation';
  open.href = '/infinity-radio/';
  open.target = '_blank';
  open.rel = 'noopener';
  open.textContent = 'Full station ↗';
  const next = document.createElement('button');
  next.id='irQuickNext';next.type='button';next.textContent='⏭';
  next.setAttribute('aria-label','Next Infinity Radio song');next.disabled=true;
  const searchForm=document.createElement('form');
  searchForm.id='irQuickSearch';
  searchForm.className='ir-quick-search';
  searchForm.setAttribute('role','search');
  searchForm.setAttribute('aria-label','Search and listen inside Infinity Radio');
  const searchInput=document.createElement('input');
  searchInput.id='irQuickQuery';
  searchInput.type='search';
  searchInput.autocomplete='off';
  searchInput.maxLength=120;
  searchInput.placeholder='Song or artist in Infinity Radio';
  searchInput.setAttribute('aria-label','Song or artist');
  const searchButton=document.createElement('button');
  searchButton.id='irQuickSearchButton';
  searchButton.type='submit';
  searchButton.textContent='Search & Listen';
  searchForm.append(searchInput,searchButton);
  const shuffle=document.createElement('button');
  shuffle.id='irQuickShuffle';shuffle.type='button';shuffle.textContent='Shuffle';
  shuffle.setAttribute('aria-pressed','false');
  let shuffled=false;
  const heard=new Set();
  shuffle.addEventListener('click',()=>{
    shuffled=!shuffled;
    shuffle.setAttribute('aria-pressed',String(shuffled));
    heard.clear();
    if(!playbackRequested)status.textContent=songCount();
  });
  bar.append(play,next,copy,open,searchForm,shuffle);
  anchor.insertAdjacentElement('afterend',bar);
  // Attach source-backed local radio cards beside the existing Infinity Radio.
  // The browser loads one small module rather than adding seven player iframes.
  const liveRadioScript = document.createElement('script');
  liveRadioScript.src = '/iowa-live-radio-cards.js?v=20261105-states-db1';
  liveRadioScript.defer = true;
  document.head.appendChild(liveRadioScript);


  const audio = document.createElement('audio');
  audio.preload = 'none';
  audio.setAttribute('playsinline','');
  audio.hidden = true;
  bar.appendChild(audio);
  let trackIndex = 0;
  let failures = 0;
  let generation = 0;
  let playbackRequested = false;
  let newArrivalWaiting = false;
  // Playback failures are source-specific; a broken recording must not end the station.
  const unavailableSources = new Set();
  let skippedSinceSuccess = 0;
  const songCount = () => tracks.length+' songs · '+(shuffled?'shuffle':'newest first');
  function applyCatalog(incoming,origin) {
    const before = new Set(tracks.map(track=>track.url));
    const selected=tracks[trackIndex]?.url;
    const merged=mergeTracks(incoming,tracks);
    if(!merged.length)return;
    const added=merged.filter(track=>!before.has(track.url)).length;
    tracks=merged;
    if((playbackRequested||audio.getAttribute('src'))&&selected){
      trackIndex=Math.max(0,tracks.findIndex(track=>track.url===selected));
      if(added)newArrivalWaiting=true;
    }else if(added){trackIndex=0;}
    play.disabled=false;next.disabled=false;
    if(!playbackRequested)status.textContent=(origin==='cache'?'Saved collection':'Ready')+' · '+songCount();
    emitRadioState();
    try{localStorage.setItem(CACHE_KEY,JSON.stringify(tracks));}catch(_){}
  }
  async function snapshot(){
    const response=await fetch(STABLE_CATALOG,{cache:'no-store'});
    if(!response.ok)return [];
    const {tracks:rows}=await response.json();
    return Array.isArray(rows)&&rows.length>=274?mergeTracks(rows,[]):[];
  }
  async function refreshCatalog() {
    try{
      const response=await fetch(CATALOG_URL,{cache:'no-store'});
      if(!response.ok)throw Error('catalog_http_'+response.status);
      const json=await response.json();
      if(!Array.isArray(json.tracks))throw Error('missing_catalog_tracks');
      let valid=mergeTracks(json.tracks,[]);
      if(!valid.length)throw Error('empty_catalog');
      applyCatalog(valid,'live');
      if(valid.length<274){
        // A verified additive snapshot fills the gap while GitHub's moving
        // main branch and the edge JSON cache are still propagating.
        try{
          valid=mergeTracks(await snapshot(),valid);
        }catch(error){console.warn('Quick radio snapshot unavailable',error)}
      }
      applyCatalog(valid,'live');
    }catch(error){
      if(!tracks.length){
        try{applyCatalog(await snapshot(),'live')}
        catch(snapshotError){console.warn('Quick radio snapshot unavailable',snapshotError)}
      }
      if(!tracks.length)status.textContent='Song catalog unavailable · open Full station';
      console.warn('Infinity Radio catalog not loaded',error);
    }
  }
  try{const saved=JSON.parse(localStorage.getItem(CACHE_KEY)||'[]');
    if(Array.isArray(saved))applyCatalog(saved,'cache');}catch(_){}
  void refreshCatalog();
  setInterval(()=>{if(!document.hidden)void refreshCatalog()},60*60*1000);
  function setPlaying(playing) {
    play.textContent = playing ? 'Ⅱ' : '▶';
    play.setAttribute('aria-label',playing?'Pause Infinity Radio':'Play Infinity Radio');
    play.setAttribute('aria-pressed',String(playing));
    emitRadioState();
  }
  function setTrack() {
    clearStall();
    audio.src = tracks[trackIndex].url;
    status.textContent = tracks[trackIndex].title+' · '+songCount();
  }
  function start() {
    if (!playbackRequested) return;
    // Do not compete with the artist music dock when radio takes focus.
    if (typeof window !== 'undefined' && typeof CustomEvent === 'function' && typeof window.dispatchEvent === 'function')
      window.dispatchEvent(new CustomEvent('infinity:music-focus',{detail:{player:'radio'}}));
    if (!audio.getAttribute('src')) setTrack();
    const current = ++generation;
    status.textContent = 'Connecting · ' + tracks[trackIndex].title+' · '+songCount();
    const request = audio.play();
    // A connection can hang before the browser raises a buffering event.
    recoverStall();
    if (request && typeof request.then === 'function') request.then(() => {
      if (current !== generation) return;
      clearStall();
      failures = 0;
      setPlaying(true);
      status.textContent = tracks[trackIndex].title+' · '+songCount()+
        (skippedSinceSuccess?' · Skipped '+skippedSinceSuccess+' unavailable source(s)':'');
      skippedSinceSuccess=0;
    }).catch(error => {
      if (current !== generation || !playbackRequested) return;
      clearStall();
      // Android blocks unattended starts: respect that policy rather than
      // racing through songs without a fresh user tap.
      if (error?.name === 'NotAllowedError' || error?.name === 'SecurityError') {
        playbackRequested = false;
        setPlaying(false);
        status.textContent = 'Tap Play again to allow audio on this device.';
        return;
      }
      unavailableSources.add(tracks[trackIndex].url);
      skippedSinceSuccess++;
      console.warn('Infinity Radio skipped unavailable song',tracks[trackIndex].title,error?.name||'play rejected');
      advance('unavailable');
    });
  }
  function chooseNext(){
    const current=tracks[trackIndex].url;
    if(shuffled){
      heard.add(current);
      const other=tracks.filter(t=>t.url!==current&&!unavailableSources.has(t.url));
      let choices=other.filter(t=>!heard.has(t.url));
      if(!choices.length){
        heard.clear();
        choices=other;
      }
      if(choices.length)return tracks.indexOf(choices[Math.floor(Math.random()*choices.length)]);
      return trackIndex;
    }
    const startIndex=trackIndex;
    let index=startIndex;
    do {
      index=newArrivalWaiting?0:(index+1)%tracks.length;
      newArrivalWaiting=false;
    } while(unavailableSources.has(tracks[index].url)&&index!==startIndex);
    return index;
  }
  function advance(reason='ended') {
    // A completed song is healthy; only actual failures count toward the retry limit.
    if (!playbackRequested || !tracks.length) return;
    if (reason === 'ended') failures=0;
    else if (++failures >= Math.min(5,tracks.length)) {
      playbackRequested = false; audio.pause(); ++generation; setPlaying(false);
      status.textContent = 'Several audio sources could not play. Tap Play to retry.';
      return;
    }
    trackIndex=chooseNext();
    if (unavailableSources.has(tracks[trackIndex].url)) {
      playbackRequested=false;audio.pause();++generation;setPlaying(false);
      status.textContent='No playable songs remain in this session. Tap Play to retry.';
      return;
    }
    setTrack();
    start();
  }
  searchForm.addEventListener('submit',event=>{
    event.preventDefault();
    const term=searchInput.value.trim().toLowerCase();
    if(term.length<2){status.textContent='Enter at least two letters to search Infinity Radio.';return;}
    const found=tracks.findIndex(track=>track.title.toLowerCase().includes(term));
    if(found<0){
      status.textContent='Not found in the verified radio collection. Try a different song or artist.';
      return; // Never redirect to YouTube or play an unrelated recording.
    }
    // One actual audio player: switch its source only after an explicit gesture.
    ++generation;
    if(playbackRequested)audio.pause();
    trackIndex=found;
    newArrivalWaiting=false;
    failures=0;
    playbackRequested=true;
    setTrack();
    start();
  });
  next.addEventListener('click',()=>{
    if(!tracks.length)return;
    ++generation;
    trackIndex=chooseNext();
    setTrack();
    if(playbackRequested)start();
  });
  // Shared transport: both music Quick Cards control THIS existing Infinity
  // Radio audio element, never a new iframe or a second audio element.
  function getRadioState() {
    return {
      ready: tracks.length > 0,
      playing: playbackRequested && !audio.paused,
      requested: playbackRequested,
      title: tracks[trackIndex]?.title || '',
      status: status.textContent || ''
    };
  }
  function emitRadioState() {
    if (typeof window === 'undefined' || typeof CustomEvent !== 'function' || typeof window.dispatchEvent !== 'function') return;
    window.dispatchEvent(new CustomEvent('quantaphi:infinity-radio-state', {detail:getRadioState()}));
  }
  function toggleRadio() {
    if (playbackRequested) {
      playbackRequested = false;
      ++generation;
      audio.pause();
      setPlaying(false);
      status.textContent = 'Paused · ' + (tracks[trackIndex]?.title || 'Infinity Radio');
    } else if (tracks.length) {
      playbackRequested = true;
      failures = 0;
      if (typeof window !== 'undefined' && typeof CustomEvent === 'function' && typeof window.dispatchEvent === 'function')
        window.dispatchEvent(new CustomEvent('quantaphi:infinity-radio-play'));
      unavailableSources.clear();
      skippedSinceSuccess = 0;
      start();
    } else {
      status.textContent = 'Infinity Radio is loading its song collection.';
    }
    emitRadioState();
    return getRadioState();
  }
  if (typeof window !== 'undefined') {
    window.InfinityRadioQuick = Object.freeze({toggle: toggleRadio, getState: getRadioState});
    emitRadioState();
  }

  // INFINITY_STALL_RECOVERY_V1
  let stallTimer=null;

  function clearStall(){
    clearTimeout(stallTimer);
    stallTimer=null;
  }

  function recoverStall(){
    if(stallTimer!==null)return;
    if(!playbackRequested || !tracks.length)return;
    const current=generation;
    const position=audio.currentTime;

    stallTimer=setTimeout(()=>{
      stallTimer=null;

      if(!playbackRequested ||
         current!==generation ||
         audio.ended ||
         audio.currentTime>position)return;

      console.warn('Infinity Radio: stalled source',trackIndex);

      unavailableSources.add(tracks[trackIndex].url);
      skippedSinceSuccess++;
      advance('unavailable');
    },15000);
  }

  audio.addEventListener('waiting',recoverStall);
  audio.addEventListener('stalled',recoverStall);
  audio.addEventListener('playing',clearStall);
  audio.addEventListener('ended',clearStall);
  audio.addEventListener('error',clearStall);
  audio.addEventListener('pause',clearStall);

  play.addEventListener('click', toggleRadio);
  audio.addEventListener('ended',()=>advance('ended'));
  audio.addEventListener('error',() => {
    if (!playbackRequested || !audio.getAttribute('src') || audio.ended) return;
    unavailableSources.add(tracks[trackIndex].url);
    skippedSinceSuccess++;
    console.warn('Infinity Radio skipped failed media source',tracks[trackIndex].title);
    advance('unavailable');
  });
  audio.addEventListener('pause',() => { if (audio.paused) setPlaying(false); });
  audio.addEventListener('playing',() => {
    if (!playbackRequested) { audio.pause(); setPlaying(false); return; }
    setPlaying(true);
  });
  if (typeof window !== 'undefined' && typeof window.addEventListener === 'function')
  window.addEventListener('infinity:music-focus', event => {
    if (event.detail?.player !== 'artists' || !playbackRequested) return;
    playbackRequested = false; ++generation; audio.pause(); setPlaying(false);
    status.textContent = 'Paused for artist music';
  });
  if (typeof window !== 'undefined' && typeof window.addEventListener === 'function')
  window.addEventListener('quantaphi:station-selected', () => {
    if (!playbackRequested) return;
    playbackRequested=false; ++generation; audio.pause(); setPlaying(false);
    status.textContent='Paused for another live radio station.';
  });
  // Artist Quick Cards play provider-owned media. Never mix Infinity's catalog
  // beneath a visible Steve Miller or Pink Floyd YouTube player.
  if (typeof window !== 'undefined' && typeof window.addEventListener === 'function')
  window.addEventListener('quantaphi:artist-radio-start', () => {
    if (!playbackRequested) return;
    playbackRequested=false; ++generation; audio.pause(); setPlaying(false);
    status.textContent='Paused for artist music player.';
    emitRadioState();
  });
})();
