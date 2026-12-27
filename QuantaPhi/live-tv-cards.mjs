import {liveNewsEmbed,KYOU,kyouReferralUrl} from './live-tv-state.mjs?v=20261102-player1';

// One visible screen per card. Only FOX's approved YouTube embed is a real
// in-card player; KYOU does not currently publish an approved player URL.
const node=(tag,cls,content)=>{const n=document.createElement(tag);if(cls)n.className=cls;if(content!==undefined)n.textContent=content;return n};
const heading=(root,kicker,name)=>{const h=node('header','ltv-head');h.append(node('span','ltv-kicker',kicker),node('h2','',name));root.append(h)};
function stationEvent(name,destination){
 const detail={partner:'kyou',card_id:'fox-live-game',...(destination?{link_id:destination}:{})};
 if(typeof window.gtag==='function')window.gtag('event',name,detail);
 window.dispatchEvent(new CustomEvent('quantaphi:partner-referral',{detail:{event:name,...detail}}));
}
function guideLinks(root,channel,website,guide){
 const nav=node('nav','ltv-links');
 for(const [label,href] of [['TV Guide',guide],['Watch at official website',website]]){
  const a=node('a','',label);a.href=href;
  if(href.startsWith('https://')){a.target='_blank';a.rel='noopener noreferrer'}
  nav.append(a);
 }
 root.append(nav);
}
function posterImage(url,alt,klass=''){
 const img=node('img','ltv-poster-image '+klass);img.src=url;img.alt=alt;
 img.width=1280;img.height=720;img.loading='eager';img.decoding='async';
 img.addEventListener('error',()=>img.classList.add('ltv-poster-image-failed'),{once:true});
 return img;
}
function posterAction(tag,label,art,cta){
 const screen=node(tag,'ltv-poster');screen.setAttribute('aria-label',label);
 screen.append(posterImage(art,'',cta==='KYOU'?'ltv-station-image':''),node('span','ltv-poster-play','▶'),node('strong','ltv-poster-label',cta));
 return screen;
}
export function mountLiveGame(root){
 if(!root||root.dataset.liveTvReady)return;
 root.dataset.liveTvReady='true';root.classList.add('ltv-card');root.dataset.station='kyou';
 heading(root,'IOWA · FOX 15.1',KYOU.name);
 const screen=posterAction('a','Watch KYOU newscasts using the official KYOU player',KYOU.logo,'Watch KYOU news');
 screen.href=kyouReferralUrl('live');screen.target='_blank';screen.rel='noopener';
 screen.referrerPolicy='strict-origin-when-cross-origin';screen.dataset.stationDestination='live';
 screen.addEventListener('click',()=>stationEvent('partner_referral_click','live'));
 root.addEventListener('oracle:activate',()=>stationEvent('partner_card_open'));
 root.append(screen,node('p','ltv-program','KYOU · Official FOX 15.1 schedule and news stream'),
  node('p','ltv-summary','Check the KYOU TV Guide for the exact program airing. The station news stream does not establish that FOX 15.1 broadcast programming is available online.'));
 guideLinks(root,'kyou',kyouReferralUrl('live'),kyouReferralUrl('schedule'));
 root.append(node('p','ltv-note','The broadcaster controls the schedule and stream. No whole external website is embedded.'));
 return {root};
}
export function mountLiveNews(root){
 if(!root||root.dataset.liveTvReady)return;
 root.dataset.liveTvReady='true';root.classList.add('ltv-card');
 heading(root,'LIVE TV · NEWS','LiveNOW from FOX');
 const screen=node('div','ltv-screen ltv-screen-source');
 const fallback=node('div','ltv-source-first');
 const identity=node('p','ltv-source-label','OFFICIAL LIVE NEWS SOURCE');
 const title=node('h3','','LiveNOW from FOX');
 const help=node('p','','The live program is controlled by FOX. An embedded video may be blocked, unavailable or require opening the publisher site.');
 const watch=node('a','ltv-source-watch','Watch at LiveNOW from FOX');
 watch.href='https://www.livenowfox.com/live';watch.target='_blank';watch.rel='noopener noreferrer';
 fallback.append(identity,title,help,watch);screen.append(fallback);
 const controls=node('div','ltv-video-controls');
 const tryPlayer=node('button','ltv-try-player','Try in-card video');tryPlayer.type='button';
 const returnSource=node('button','ltv-try-player ltv-return-source','Video unavailable? Show source');returnSource.type='button';returnSource.hidden=true;
 controls.append(tryPlayer,returnSource);
 const status=node('p','ltv-playback','The publisher’s live channel is available above. Video playback inside QuantaPhi has not been verified.');
 status.setAttribute('role','status');
 root.append(screen,controls,node('p','ltv-program','LiveNOW from FOX · News coverage'),
  node('p','ltv-summary','Live headlines change throughout the day. No current segment title is verified here.'));
 guideLinks(root,'livenow','https://www.livenowfox.com/live','/infinity-tv/guide.html#livenow');
 root.append(status);
 let selected=false,visible=false,frame=null,requested=false;
 function sourceState(message){
  if(frame){frame.src='about:blank';frame.remove();frame=null}
  requested=false;fallback.hidden=false;screen.classList.add('ltv-screen-source');
  tryPlayer.hidden=false;returnSource.hidden=true;
  status.textContent=message;
 }
 function stop(){
  sourceState('The publisher channel remains available. The in-card player is paused off screen.');
 }
 function sync(){
  if(!selected||!visible||document.hidden){if(frame||requested)stop();return}
  if(!requested||frame)return;
  document.dispatchEvent(new CustomEvent('quantaphi:tv-playback-request',{detail:{owner:root.id}}));
  const player=node('iframe','ltv-frame');frame=player;
  player.title='LiveNOW from FOX YouTube embedded player';
  player.allow='autoplay; encrypted-media; picture-in-picture; fullscreen';player.allowFullscreen=true;
  player.referrerPolicy='strict-origin-when-cross-origin';player.loading='eager';
  player.addEventListener('error',()=>{
   if(frame===player)sourceState('The embedded player could not load. Watch on the original LiveNOW channel instead.');
  },{once:true});
  player.addEventListener('load',()=>{
   if(frame===player)status.textContent='Player frame loaded. This does not confirm video playback; FOX and YouTube control availability. If the picture is unavailable, choose Show source.';
  },{once:true});
  try{
   player.src=liveNewsEmbed(location.origin);
   fallback.hidden=true;screen.classList.remove('ltv-screen-source');
   tryPlayer.hidden=true;returnSource.hidden=false;
   screen.append(player);
   status.textContent='Requesting the publisher’s embedded player. Playback is not confirmed.';
  }catch{
   sourceState('The embedded player could not be prepared. Use the original channel above.');
  }
 }
 tryPlayer.addEventListener('click',()=>{
  observer.takeRecords();visible=true;requested=true;selected=true;sync();
  if(!frame&&requested)status.textContent='The player will load when this card is visible.';
 });
 returnSource.addEventListener('click',()=>sourceState('Publisher playback was selected. Watch at LiveNOW from FOX above.'));
 const reportedError=event=>{
  if(!frame||event.source!==frame.contentWindow||
     !['https://www.youtube.com','https://www.youtube-nocookie.com'].includes(event.origin))return;
  let payload;try{payload=typeof event.data==='string'?JSON.parse(event.data):event.data}catch{return}
  if(payload?.event==='onError')sourceState('The video provider reported a playback error. Use the original LiveNOW channel above.');
 };
 window.addEventListener('message',reportedError);
 root.addEventListener('oracle:activate',()=>{selected=true;sync()});
 document.addEventListener('oracle:card-deactivated',event=>{if(event.detail?.id===root.id){selected=false;stop()}});
 document.addEventListener('quantaphi:tv-playback-request',event=>{if(event.detail?.owner!==root.id){selected=false;stop()}});
 const observer=new IntersectionObserver(items=>{
  visible=items.some(item=>item.isIntersecting&&item.intersectionRatio>=0.2);
  if(document.body.classList.contains('oracle-shelf-open'))selected=visible;
  sync();
 },{threshold:[0,0.2]});observer.observe(root);
 document.addEventListener('visibilitychange',sync);
 window.addEventListener('pagehide',()=>{
  selected=false;stop();observer.disconnect();
  document.removeEventListener('visibilitychange',sync);
  window.removeEventListener('message',reportedError);
 },{once:true});
 return {root,stop};
}
if(typeof document!=='undefined'){
 const ready=()=>{mountLiveGame(document.getElementById('liveFoxGameCard'));mountLiveNews(document.getElementById('liveFoxNewsCard'))};
 if(document.readyState==='loading')document.addEventListener('DOMContentLoaded',ready,{once:true});else ready();
}
