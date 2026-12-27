import test from 'node:test';
import assert from 'node:assert/strict';
import {readFileSync} from 'node:fs';
import vm from 'node:vm';
import {CLASSIC_ROCK_BANDS} from '../classic-rock-official-catalog.mjs';
const read=path=>readFileSync(new URL('../'+path,import.meta.url),'utf8');
test('artist music uses one page-level dock and no per-card iframe or outbound music links',()=>{
 const home=read('index.html'), steve=read('steve-miller-book-of-dreams.js'), rock=read('classic-rock-official-card.mjs');
 assert.match(home,/infinity-artist-music\.js/);
 assert.match(steve,/InfinityArtistMusic/);
 assert.match(steve,/music\.toggle\('steve-miller'\)/);
 assert.match(rock,/InfinityArtistMusic\?\.toggle/);
 assert.doesNotMatch(steve,/target\s*=\s*['_"]_blank|new yt\.Player|smb-player-frame|oracle:card-deactivated/);
 assert.doesNotMatch(rock,/artistLink\.href\s*=|artistLink\.target\s*=|window\.open\(/);
});
test('common player uses YouTube-visible, persistent, accessible controls and explicit play gesture',()=>{
 const js=read('infinity-artist-music.js');
 assert.match(js,/width:220px;height:220px/);
 assert.match(js,/position:fixed/);
 assert.match(js,/new YT\.Player/);
 assert.match(js,/aria-pressed/);
 assert.match(js,/infinity:music-focus/);
 assert.match(js,/visibilitychange/);
 assert.doesNotMatch(js,/display:none[^;]*iframe|\.mp3|\.mp4|youtube-dl|window\.open\(/);
});
test('all six artist selections are mapped to verified official video IDs',()=>{
 const js=read('infinity-artist-music.js');
 for(const id of ['JHa1hiFYbFQ','HUv7pXgZ9NA','cTyFNA6939w','EFOjLc6vjas',
  ...CLASSIC_ROCK_BANDS.flatMap(band=>(band.tracks||[band]).map(track=>track.videoId))])
  assert.ok(js.includes(id),id+' absent');
 assert.doesNotMatch(js,/PL8a8cutYP7foGH0YDM8YtNqGtgL0EAJ7k/);
});
test('radio yields to artist selection and artist yields to radio selection',()=>{
 const js=read('quick-infinity-radio.js');
 assert.match(js,/infinity:music-focus/);
 assert.match(js,/player:\s*'radio'/);
 assert.match(js,/audio\.pause\(\)/);
});

function setup({deferReady=false,withAPI=true}={}){
 const node=tag=>({
  tag,children:[],attributes:{},handlers:{},
  append(...children){this.children.push(...children)},
  appendChild(child){this.children.push(child)},
  setAttribute(name,value){this.attributes[name]=value},
  addEventListener(name,handler){this.handlers[name]=handler}
 });
 const document={
  hidden:false,head:node('head'),body:node('body'),handlers:{},
  createElement:node,addEventListener(name,handler){this.handlers[name]=handler}
 };
 const window={
  location:{origin:'https://quantaphi.org'},handlers:{},
  addEventListener(name,handler){this.handlers[name]=handler},
  dispatchEvent(event){this.handlers[event.type]?.(event)},
  YT:{PlayerState:{PLAYING:1,PAUSED:2,ENDED:0}}
 };
 const events=[],loads=[],players=[];
 class FakePlayer{
  constructor(host,options){
   assert.equal(host,'infinityArtistMediaFrame');
   this.handlers=options.events;
   this.index=0;players.push(this);
   if(!deferReady)Promise.resolve().then(()=>this.handlers.onReady());
  }
  getIframe(){return node('iframe')}
  getPlaylistIndex(){return this.index}
  loadPlaylist(ids,index){this.index=index;loads.push({ids:Array.from(ids),index});this.playVideo()}
  cuePlaylist(ids,index){this.index=index;loads.push({ids:Array.from(ids),index,cued:true})}
  loadVideoById(videoId){loads.push(videoId);this.playVideo()}
  cueVideoById(videoId){loads.push({videoId,cued:true})}
  playVideo(){events.push('play');this.handlers.onStateChange({data:1})}
  pauseVideo(){events.push('pause');this.handlers.onStateChange({data:2})}
  stopVideo(){events.push('stop');this.handlers.onStateChange({data:0})}
 }
 if(withAPI)window.YT.Player=FakePlayer;
 const CustomEvent=function(type,options){this.type=type;this.detail=options.detail};
 vm.runInNewContext(read('infinity-artist-music.js'),{window,document,CustomEvent,console,Promise});
 return {window,document,events,loads,players,FakePlayer,CustomEvent};
}

test('shared player survives carousel switching and pauses for Infinity Radio without redirecting',async()=>{
 const {window,document,events,loads,CustomEvent}=setup();
 assert.equal(document.body.children.length,0,'no media loaded before a user tap');
 window.InfinityArtistMusic.toggle('steve-miller');
 await new Promise(resolve=>setImmediate(resolve));
 assert.deepEqual(loads[0],{ids:['JHa1hiFYbFQ','HUv7pXgZ9NA','cTyFNA6939w','EFOjLc6vjas'],index:0});
 assert.equal(window.InfinityArtistMusic.isPlaying(),true);
 assert.equal(document.body.children.length,1,'one player dock is created');
 assert.equal(document.handlers['oracle:card-deactivated'],undefined,'card switching cannot pause playback');
 window.InfinityArtistMusic.toggle('pink-floyd');
 assert.deepEqual(loads.at(-1),{ids:['K6qj09OHvjw','HrxX9TBj2zY','sZCkb0F51qw'],index:0});
 assert.equal(document.body.children.length,1,'band changes reuse the dock');
 window.InfinityArtistMusic.toggle('pink-floyd');
 assert.equal(window.InfinityArtistMusic.isPlaying(),false,'second tap pauses');
 window.InfinityArtistMusic.toggle('pink-floyd');
 assert.equal(window.InfinityArtistMusic.isPlaying(),true,'third tap resumes');
 window.dispatchEvent(new CustomEvent('infinity:music-focus',{detail:{player:'radio'}}));
 assert.equal(window.InfinityArtistMusic.isPlaying(),false,'Infinity Radio takes audio focus');
 assert.ok(events.includes('pause'));
});

test('verified Steve Miller and Pink Floyd queues support Next without resuming paused music',async()=>{
 const {window,loads}=setup();
 for(const id of ['steve-miller','pink-floyd']){
  window.InfinityArtistMusic.toggle(id);
  await new Promise(resolve=>setImmediate(resolve));
  assert.equal(window.InfinityArtistMusic.next(id),true);
  assert.equal(loads.at(-1).index,1);
  window.InfinityArtistMusic.toggle(id);
  assert.equal(window.InfinityArtistMusic.isPlaying(),false);
  window.InfinityArtistMusic.next(id);
  assert.equal(loads.at(-1).index,2);
  assert.equal(loads.at(-1).cued,true);
  assert.equal(window.InfinityArtistMusic.isPlaying(),false);
 }
});

for(const revoke of ['radio','station','stop','hidden']){
 test(`delayed player readiness cannot restart music after ${revoke}`,async()=>{
  const {window,document,events,players,CustomEvent}=setup({deferReady:true});
  window.InfinityArtistMusic.toggle('steve-miller');
  await new Promise(resolve=>setImmediate(resolve));
  if(revoke==='radio')window.dispatchEvent(new CustomEvent('infinity:music-focus',{detail:{player:'radio'}}));
  else if(revoke==='station')window.dispatchEvent(new CustomEvent('quantaphi:station-selected',{}));
  else if(revoke==='stop')document.body.children[0].children[0].children[3].handlers.click();
  else{document.hidden=true;document.handlers.visibilitychange();}
  players[0].handlers.onReady();
  assert.equal(events.includes('play'),false);
  players[0].handlers.onStateChange({data:1});
  assert.equal(window.InfinityArtistMusic.isPlaying(),false,'late media event yields focus');
 });
}

test('rapid artist changes before API arrival create only one player for the latest selection',async()=>{
 const {window,document,loads,players,FakePlayer}=setup({withAPI:false});
 window.InfinityArtistMusic.toggle('steve-miller');
 window.InfinityArtistMusic.toggle('journey');
 window.YT.Player=FakePlayer;
 window.onYouTubeIframeAPIReady();
 await new Promise(resolve=>setImmediate(resolve));
 assert.equal(players.length,1);
 assert.equal(document.body.children.length,1);
 assert.equal(loads.at(-1),'VcjzHMhBtf0');
});

test('resuming a loading player reacquires artist focus after radio selection',async()=>{
 const {window,players,CustomEvent}=setup({deferReady:true});
 const dispatched=[],dispatch=window.dispatchEvent.bind(window);
 window.dispatchEvent=event=>{dispatched.push(event);dispatch(event)};
 window.InfinityArtistMusic.toggle('steve-miller');
 await new Promise(resolve=>setImmediate(resolve));
 window.dispatchEvent(new CustomEvent('infinity:music-focus',{detail:{player:'radio'}}));
 window.InfinityArtistMusic.toggle('steve-miller');
 assert.equal(dispatched.filter(event=>event.type==='infinity:music-focus'&&event.detail.player==='artists').length,2);
 players[0].handlers.onReady();
 assert.equal(window.InfinityArtistMusic.isPlaying(),true);
});

test('pause/resume preserves position after the provider advances its playlist',async()=>{
 const {window,players,loads}=setup();
 window.InfinityArtistMusic.toggle('pink-floyd');
 await new Promise(resolve=>setImmediate(resolve));
 players[0].index=1;
 players[0].handlers.onStateChange({data:1});
 const count=loads.length;
 window.InfinityArtistMusic.toggle('pink-floyd');
 window.InfinityArtistMusic.toggle('pink-floyd');
 assert.equal(window.InfinityArtistMusic.isPlaying(),true);
 assert.equal(loads.length,count,'resume must play, not reload the advanced recording');
});
