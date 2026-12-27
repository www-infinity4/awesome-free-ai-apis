'use strict';
const {test}=require('node:test');
const assert=require('node:assert/strict');
const fs=require('node:fs');
const vm=require('node:vm');

function boot(failingTitles=[], delayed=false, missingFeed=false){
 const nodes=new Map(),store=new Map();
 const tracks=Array.from({length:274},(_,i)=>({title:'Track '+i,url:'https://archive.org/download/verified-collection/track-'+i+'.mp3'}));
 let release;
 const timers=new Map();
 let timerId=0;
 const supplemental=new Promise(r=>release=r);
 const blocked=new Set(failingTitles.map(i=>tracks[i].url));
 class Node {
  constructor(tag){this.tagName=tag;this.children=[];this.handlers={};this.attributes={};this.disabled=false;this.textContent='';this.currentTime=0;this.ended=false;this.paused=true;this._src='';}
  append(...items){this.children.push(...items);for(const item of items)if(item.id)nodes.set(item.id,item);return this}
  appendChild(item){this.append(item);return item}
  insertAdjacentElement(where,item){this.append(item)}
  addEventListener(type,cb){(this.handlers[type]??=[]).push(cb)}
  dispatch(type){for(const cb of this.handlers[type]||[])cb({type})}
  setAttribute(k,v){this.attributes[k]=String(v)}
  getAttribute(k){return this.attributes[k]??null}
  set src(value){this._src=value;this.attributes.src=value}
  get src(){return this._src}
  play(){
   if(blocked.has(this._src))return Promise.reject(Object.assign(new Error('unsupported media'),{name:'NotSupportedError'}));
   this.paused=false;return Promise.resolve();
  }
  pause(){this.paused=true;this.dispatch('pause')}
 }
 const anchor=new Node('div');
 const document={
  head:new Node('head'),hidden:false,
  getElementById:id=>id==='qtraffic'?anchor:nodes.get(id)||null,
  createElement:tag=>new Node(tag)
 };
 const ctx={document,URL,Set,JSON,String,Promise,console:{warn(){}},setInterval(){},
  localStorage:{getItem:k=>store.get(k)||null,setItem:(k,v)=>store.set(k,v)},
  setTimeout(fn){
   const id=++timerId;
   timers.set(id,fn);
   return id;
  },
  clearTimeout(id){timers.delete(id)},
  fetch:async url=>{
   if(missingFeed && url!=='/quick-radio-catalog.json')return {ok:false,status:404};
   if(delayed && url==='/quick-radio-catalog.json'){
    await supplemental;
    return {ok:true,json:async()=>({tracks:[...tracks].reverse()})};
   }
   return {ok:true,json:async()=>({tracks:delayed?tracks.slice(0,2):tracks})};
  }};
 vm.runInNewContext(fs.readFileSync('quick-infinity-radio.js','utf8'),ctx,{filename:'quick-infinity-radio.js'});
 return {nodes,anchor,tracks,release,timers};
}
const flush=async()=>{for(let i=0;i<10;i++)await new Promise(setImmediate)};
test('a rejected media source is skipped without stopping Infinity Radio',async()=>{
 const app=boot([0]);
 await flush();
 const play=app.nodes.get('irQuickPlay');
 assert.equal(play.disabled,false);
 play.dispatch('click');
 await flush();
 const audio=app.anchor.children[0].children.find(x=>x.tagName==='audio');
 assert.equal(audio.src,app.tracks[1].url,'next working song must be attempted');
 assert.equal(play.getAttribute('aria-pressed'),'true','station stays playing after recovery');
});
test('multiple unstable songs are skipped, with no infinite retry loop',async()=>{
 const app=boot([0,1,2]);
 await flush();
 app.nodes.get('irQuickPlay').dispatch('click');
 await flush();
 const audio=app.anchor.children[0].children.find(x=>x.tagName==='audio');
 assert.equal(audio.src,app.tracks[3].url);
 assert.equal(app.nodes.get('irQuickPlay').getAttribute('aria-pressed'),'true');
});


test('paused selection survives supplemental catalog',async()=>{
 const app=boot([],true);
 await flush();
 const play=app.nodes.get('irQuickPlay');
 const audio=app.anchor.children[0].children.find(x=>x.tagName==='audio');
 play.dispatch('click');
 await flush();
 play.dispatch('click');
 app.release();
 await flush();
 play.dispatch('click');
 await flush();
 assert.equal(audio.src,app.tracks[0].url);
 const copy=app.anchor.children[0].children.find(x=>x.className==='ir-quick-copy');
 assert.match(copy.children[1].textContent,/^Track 0 ·/);
});

test('repeated buffering preserves recovery deadline',async()=>{
 const app=boot();
 await flush();
 app.nodes.get('irQuickPlay').dispatch('click');
 await flush();
 const audio=app.anchor.children[0].children.find(x=>x.tagName==='audio');
 audio.dispatch('waiting');
 const first=[...app.timers.keys()][0];
 assert.ok(first);
 audio.dispatch('stalled');
 assert.equal([...app.timers.keys()][0],first);
 const callback=app.timers.get(first);
 app.timers.delete(first);
 callback();
 await flush();
 assert.equal(audio.src,app.tracks[1].url);
});

test('shuffle covers 274 unique tracks and avoids repeating across cycles',async()=>{
 const app=boot();
 await flush();
 const audio=app.anchor.children[0].children.find(x=>x.tagName==='audio');
 app.nodes.get('irQuickShuffle').dispatch('click');
 assert.equal(audio.src,'');
 app.nodes.get('irQuickPlay').dispatch('click');
 const heard=new Set();
 for(let i=0;i<274;i++){
  await flush();
  assert.ok(!heard.has(audio.src));
  heard.add(audio.src);
  const previous=audio.src;
  audio.dispatch('ended');
  assert.notEqual(audio.src,previous);
 }
 assert.equal(heard.size,274);
});

test('snapshot recovers a missing primary feed without autoplay',async()=>{
 const app=boot([],false,true);
 await flush();
 const audio=app.anchor.children[0].children.find(x=>x.tagName==='audio');
 assert.equal(audio.src,'');
 app.nodes.get('irQuickPlay').dispatch('click');
 assert.equal(audio.src,app.tracks[0].url);
});

test('silent connection timeout advances once and pause cancels recovery',async()=>{
 const app=boot();
 await flush();
 const audio=app.anchor.children[0].children.find(x=>x.tagName==='audio');
 audio.play=()=>new Promise(()=>{});
 const play=app.nodes.get('irQuickPlay');
 play.dispatch('click');
 const [id,expire]=[...app.timers.entries()][0];
 app.timers.delete(id);
 expire();
 assert.equal(audio.src,app.tracks[1].url);
 play.dispatch('click');
 assert.equal(app.timers.size,0);
});

test('backup is a complete same-origin catalog of distinct public audio files',()=>{
 const {tracks}=JSON.parse(fs.readFileSync('quick-radio-catalog.json','utf8'));
 assert.equal(tracks.length,274);
 assert.equal(new Set(tracks.map(row=>row.url)).size,274);
 for(const {title,url} of tracks){
  assert.ok(title.trim());
  const file=new URL(url);
  assert.equal(file.protocol,'https:');
  assert.ok(['archive.org','www.orangefreesounds.com','orangefreesounds.com'].includes(file.hostname));
  assert.equal(file.username+file.password+file.search,'');
  assert.match(file.pathname,/\.(mp3|ogg)$/i);
 }
});
