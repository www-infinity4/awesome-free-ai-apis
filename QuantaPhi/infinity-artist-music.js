/* One shared, visible on-page YouTube player for artist buttons.
 * The 220x220 dock stays in the current viewport while shoppers change
 * Oracle cards. YouTube's player, branding and ad controls are not hidden.
 * The site never proxies, extracts or rehosts copyrighted music.
 */
(() => {
 'use strict';
 if (window.InfinityArtistMusic) return;
 const SOURCES = Object.freeze({
  'steve-miller':{name:'Steve Miller',source:'https://www.stevemillerband.com/releases-archive/book-dreams/',tracks:[
   {videoId:'JHa1hiFYbFQ',track:'Jet Airliner'},
   {videoId:'HUv7pXgZ9NA',track:'Winter Time'},
   {videoId:'cTyFNA6939w',track:'Swingtown'},
   {videoId:'EFOjLc6vjas',track:'The Stake'}
  ]},
  'pink-floyd':{name:'Pink Floyd',source:'https://www.youtube.com/@pinkfloyd',tracks:[
   {videoId:'K6qj09OHvjw',track:'Wish You Were Here'},
   {videoId:'HrxX9TBj2zY',track:'Another Brick in the Wall, Part Two'},
   {videoId:'sZCkb0F51qw',track:'Comfortably Numb'}
  ]},
  'reo-speedwagon':{name:'REO Speedwagon',track:'Take It On the Run',videoId:'t7Csc6l4QLs'},
  'cheap-trick':{name:'Cheap Trick',track:'I Want You to Want Me · Live at Budokan',videoId:'-qgpewMCVjs'},
  'journey':{name:'Journey',track:"Don't Stop Believin' (live)",videoId:'VcjzHMhBtf0'},
  'styx':{name:'Styx',track:'Come Sail Away',videoId:'e5MAg_yWsq8'}
 });
 let dock=null,media=null,title=null,status=null,button=null,nextButton=null,source=null;
 let player=null,ready=false,selected=null,playing=false,loading=null,generation=0,trackIndex=0;
 let playbackRequested=false,focusRevoked=false;
 let loadedSelection=null;
 const tracksFor=id=>SOURCES[id]?.tracks||[SOURCES[id]];
 const currentTrack=()=>tracksFor(selected)[trackIndex];
 function loadSelection(cue=false){
  const tracks=tracksFor(selected);
  player.setLoop?.(tracks.length>1);
  if(tracks.length>1)player[cue?'cuePlaylist':'loadPlaylist'](tracks.map(track=>track.videoId),trackIndex);
  else player[cue?'cueVideoById':'loadVideoById'](tracks[0].videoId);
  loadedSelection=selected+':'+trackIndex;
 }
 function broadcast(){
  window.dispatchEvent(new CustomEvent('infinity:artist-state',{
   detail:{id:selected,playing,status:status?.textContent||''}
  }));
 }
 function playingState(next){
  playing=Boolean(next);
  if(button){
   button.textContent=playing?'Ⅱ':'▶';
   button.setAttribute('aria-pressed',String(playing));
   button.setAttribute('aria-label',playing?'Pause selected artist':'Play selected artist');
  }
  broadcast();
 }
 function setStatus(message){if(status)status.textContent=message;broadcast();}
 function takeFocus(){
  window.dispatchEvent(new CustomEvent('infinity:music-focus',{detail:{player:'artists'}}));
  window.dispatchEvent(new CustomEvent('quantaphi:artist-radio-start',{detail:{cardId:'infinityArtistDock'}}));
 }
 function mount(){
  if(dock)return;
  const css=document.createElement('style');
  css.id='infinity-artist-music-style';
  css.textContent=[
   '#infinityArtistDock{position:fixed;right:12px;bottom:12px;z-index:99998;box-sizing:border-box;width:246px;max-width:calc(100vw - 24px);padding:12px;border:1px solid #b4d3d4;border-radius:16px;background:#f8fbfa;color:#20383e;box-shadow:0 7px 28px #102f3550;font:inherit}',
   '#infinityArtistDock[hidden]{display:none}',
   '#infinityArtistDock .iam-head{display:flex;align-items:center;gap:7px;margin-bottom:7px}',
   '#infinityArtistDock .iam-title{flex:1;min-width:0;font-size:14px;font-weight:850;line-height:1.3;overflow-wrap:anywhere}',
   '#infinityArtistDock .iam-play,#infinityArtistDock .iam-stop,#infinityArtistDock .iam-next{width:44px;height:44px;flex:none;border-radius:50%;border:0;cursor:pointer;font-size:21px}',
   '#infinityArtistDock .iam-play{background:#136a76;color:#fff}',
   '#infinityArtistDock .iam-stop{background:#e1e9eb;color:#20404c}',
   '#infinityArtistDock .iam-play:focus-visible,#infinityArtistDock .iam-stop:focus-visible{outline:3px solid #8152ae;outline-offset:2px}',
   '#infinityArtistDock .iam-frame{width:220px;height:220px;max-width:100%;margin:0 auto;background:#132226}',
   '#infinityArtistDock .iam-frame iframe{display:block;width:100%;height:100%;border:0}',
   '#infinityArtistDock .iam-status{display:block;margin-top:7px;font-size:12px;color:#46636a;line-height:1.45}'
  ].join('\n');
  document.head.appendChild(css);
  dock=document.createElement('aside');dock.id='infinityArtistDock';
  dock.setAttribute('aria-label','Artist music stays on QuantaPhi');
  const head=document.createElement('div');head.className='iam-head';
  title=document.createElement('strong');title.className='iam-title';
  title.textContent='Artist music';
  button=document.createElement('button');button.className='iam-play';
  button.type='button';button.textContent='▶';
  button.setAttribute('aria-pressed','false');
  button.setAttribute('aria-label','Play selected artist');
  button.addEventListener('click',()=>{if(selected)toggle(selected);});
  nextButton=document.createElement('button');nextButton.className='iam-next';
  nextButton.type='button';nextButton.textContent='⏭';
  nextButton.setAttribute('aria-label','Next artist track');
  nextButton.addEventListener('click',()=>next(selected));
  const stop=document.createElement('button');stop.className='iam-stop';
  stop.type='button';stop.textContent='×';stop.setAttribute('aria-label','Stop and close music');
  stop.addEventListener('click',()=>{
   ++generation;
   playbackRequested=false;focusRevoked=true;
   try{if(player&&ready)player.stopVideo();}catch(_){}
   selected=null;playingState(false);dock.hidden=true;setStatus('Stopped');
  });
  head.append(title,button,nextButton,stop);
  media=document.createElement('div');media.id='infinityArtistMediaFrame';media.className='iam-frame';
  status=document.createElement('small');status.className='iam-status';
  status.setAttribute('role','status');status.setAttribute('aria-live','polite');
  status.textContent='Preparing playback…';
  source=document.createElement('a');
  source.textContent='Official artist source ↗';source.target='_blank';source.rel='noopener noreferrer';
  dock.append(head,media,status,source);
  document.body.appendChild(dock);
 }
 function loadAPI(){
  if(window.YT && typeof window.YT.Player==='function')return Promise.resolve(window.YT);
  if(loading)return loading;
  loading=new Promise((resolve,reject)=>{
   const previous=window.onYouTubeIframeAPIReady;
   window.onYouTubeIframeAPIReady=()=>{
    if(typeof previous==='function'){try{previous();}catch(error){console.warn(error)}}
    if(window.YT && typeof window.YT.Player==='function')resolve(window.YT);
    else reject(Error('YouTube player API unavailable'));
   };
   const script=document.createElement('script');
   script.src='https://www.youtube.com/iframe_api';script.async=true;
   script.onerror=()=>reject(Error('Unable to load official player'));
   document.head.appendChild(script);
  }).catch(error=>{loading=null;throw error});
  return loading;
 }
 function choose(id,index=0){
  const item=SOURCES[id];
  if(!item)return false;
  mount();dock.hidden=false;
  selected=id;trackIndex=index;
  playbackRequested=true;focusRevoked=false;
  title.textContent=item.name+' · '+currentTrack().track;
  nextButton.disabled=tracksFor(id).length<2;
  source.href=item.source||'https://www.youtube.com/watch?v='+currentTrack().videoId;
  playingState(false);
  setStatus('Connecting to official music…');
  takeFocus();
  const request=++generation;
  if(player && ready){
   try{
    loadSelection();
   }catch(error){setStatus('Playback unavailable here.');console.warn(error)}
   return true;
  }
  if(player)return true;
  void loadAPI().then(YT=>{
   if(!selected||!dock||dock.hidden||request!==generation||!playbackRequested)return;
   const initial=currentTrack();
   player=new YT.Player('infinityArtistMediaFrame',{
    width:'220',height:'220',videoId:initial.videoId,
    playerVars:{playsinline:1,controls:1,origin:window.location.origin},
    events:{
     onReady(){
      ready=true;
      const current=SOURCES[selected];
      if(!current||dock.hidden||!playbackRequested||focusRevoked)return;
      try{
       player.getIframe().setAttribute('allow','autoplay; encrypted-media; picture-in-picture');
       player.getIframe().referrerPolicy='strict-origin-when-cross-origin';
       loadSelection();
      }catch(error){setStatus('Tap the official player to start audio.')}
      setStatus('Use ▶ if your browser blocks sound.');
     },
     onStateChange(event){
      const codes=window.YT?.PlayerState||{};
      if(event.data===codes.PLAYING){
       if(!selected||focusRevoked){try{player.pauseVideo();}catch(_){}return;}
       const index=player.getPlaylistIndex?.();
       if(Number.isInteger(index)&&index>=0&&index<tracksFor(selected).length){
        trackIndex=index;loadedSelection=selected+':'+trackIndex;
       }
       title.textContent=SOURCES[selected].name+' · '+currentTrack().track;
       playingState(true);setStatus('Playing · continue shopping on this page');
      }
      else if(event.data===codes.PAUSED){playingState(false);setStatus('Paused');}
      else if(event.data===codes.ENDED){playingState(false);setStatus('Finished');}
     },
     onError(){playingState(false);setStatus('This recording cannot be played here.');}
    }
   });
  }).catch(()=>{playingState(false);setStatus('Official player unavailable on this device.');});
  return true;
 }
 function toggle(id){
  if(!SOURCES[id])return false;
  if(selected!==id||dock?.hidden)return choose(id);
  if(!player&&!playbackRequested)return choose(id,trackIndex);
  if(!player||!ready){
   focusRevoked=false;
   playbackRequested=!playbackRequested;
   if(playbackRequested)takeFocus();
   setStatus(playbackRequested?'Loading · tap the official player if needed':'Paused');
   return true;
  }
  try{
   if(playing){playbackRequested=false;player.pauseVideo();playingState(false);setStatus('Paused');}
   else{
    playbackRequested=true;focusRevoked=false;
    takeFocus();
    if(loadedSelection!==selected+':'+trackIndex)loadSelection();
    else player.playVideo();
    setStatus('Starting · use player controls if sound is blocked');
   }
  }catch(_){setStatus('Use the player controls to continue.')}
  return true;
 }
 function next(id){
  if(selected!==id||tracksFor(id).length<2)return false;
  trackIndex=(trackIndex+1)%tracksFor(id).length;
  title.textContent=SOURCES[id].name+' · '+currentTrack().track;
  if(player&&ready){
   try{loadSelection(!playing);}catch(_){setStatus('Use the official player controls.');return false;}
  }
  setStatus((playing?'Playing: ':'Ready: ')+currentTrack().track);
  return true;
 }
 function yieldFocus(){
  playbackRequested=false;focusRevoked=true;
  if(player&&ready){try{player.pauseVideo();}catch(_){}}
  playingState(false);setStatus('Paused for another player');
 }
 window.addEventListener('infinity:music-focus',event=>{
  if(event.detail?.player==='radio')yieldFocus();
 });
 window.addEventListener('quantaphi:station-selected',yieldFocus);
 document.addEventListener('visibilitychange',()=>{
  if(document.hidden&&selected)yieldFocus();
 });
 window.InfinityArtistMusic=Object.freeze({toggle,next,selection:()=>selected,isPlaying:()=>playing});
})();
