'use strict';
const $=id=>document.getElementById(id);
const allowed=/^(image\/(jpeg|png|webp|gif|avif)|video\/(mp4|webm))$/;
let db,items=[],tab='Photos',shown=[],current,busy=false;
function openDB(){
 return new Promise((resolve,reject)=>{
  const r=indexedDB.open('infinity-photos-v1',1);
  r.onupgradeneeded=()=>r.result.createObjectStore('library',{keyPath:'id'});
  r.onsuccess=()=>resolve(r.result);
  r.onerror=r.onblocked=()=>reject(Error('Storage unavailable'));
 });
}
function store(action,value){
 return new Promise((resolve,reject)=>{
  const tx=db.transaction('library',action==='getAll'?'readonly':'readwrite');
  const s=tx.objectStore('library');
  const r=action==='getAll'?s.getAll():s[action](value);
  tx.oncomplete=()=>resolve(r.result);
  tx.onabort=tx.onerror=()=>reject(Error('Storage unavailable'));
 });
}

async function normalizeMedia(file){
 if(!file.size)return null;
 if(allowed.test(file.type))return file;
 if(file.type&&file.type!=='application/octet-stream')return null;
 const b=new Uint8Array(await file.slice(0,16).arrayBuffer());
 let type='';
 if(b.length>=8&&[137,80,78,71,13,10,26,10].every((v,i)=>b[i]===v))
  type='image/png';
 else if(b.length>=3&&b[0]===255&&b[1]===216&&b[2]===255)
  type='image/jpeg';
 if(!type)return null;
 return new File([file],file.name,{
  type,lastModified:file.lastModified
 });
}

function prepare(row){return {...row,url:URL.createObjectURL(row.file)}}
function record(item){const {url,...row}=item;return row}
function select(list,mode,query){
 const q=query.trim().toLowerCase();
 return list.filter(x=>(mode!=='Favorites'||x.star)&&(mode!=='Videos'||x.file.type.startsWith('video/'))&&
 [x.name,x.album,new Date(x.date).toLocaleDateString(),new Date(x.date).toISOString().slice(0,10),
 new Date(x.date).toLocaleDateString(undefined,{month:'long',year:'numeric'})].join(' ').toLowerCase().includes(q))
 .sort((a,b)=>b.date-a.date);
}
function element(tag,text){const e=document.createElement(tag);if(text!==undefined)e.textContent=text;return e}
function mode(name){
 tab=name;document.querySelectorAll('[data-tab]').forEach(b=>b.setAttribute('aria-pressed',String(b.dataset.tab===name)));render();
}
function render(){
 shown=select(items,tab,$('q').value);
 $('intro').hidden=!!items.length;
 $('results').textContent=items.length?shown.length+' shown · '+items.filter(x=>x.saved).length+' saved here · '+items.filter(x=>!x.saved).length+' temporary':'';
 const root=$('gallery');root.replaceChildren();
 if(!shown.length&&items.length)root.append(element('p','No matches here. Try Photos or clear the search.'));
 const groups=new Map();
 for(const x of shown){
  const key=tab==='Albums'?(x.album||'Unfiled'):new Date(x.date).toLocaleDateString(undefined,{dateStyle:'long'});
  if(!groups.has(key)){
   const grid=element('div');grid.className='grid';groups.set(key,grid);
   root.append(element('h2',key),grid);
  }
  const b=element('button');b.className='tile';b.setAttribute('aria-label','Open '+x.name);
  const video=x.file.type.startsWith('video/');
  const thumb=element(video?'video':'img');
  if(video){thumb.muted=true;thumb.preload='metadata';thumb.playsInline=true}
  else{thumb.loading='lazy';thumb.alt=x.name}
  thumb.onerror=()=>thumb.replaceWith(element('small','Preview unavailable'));
  thumb.src=x.url;
  b.append(thumb,element('span',(x.star?'★ ':'')+(video?'▶ ':'')+x.name));
  b.onclick=()=>show(x);groups.get(key).append(b);
 }
}
function lock(state){
 busy=state;
 for(const id of ['add','start','demo','keep','star','remove','save','prev','next','close'])$(id).disabled=state;
 $('keep').disabled=state||!db;
}
async function add(files,sample=false){
 if(busy)return;
 const saved=!sample&&$('keep').checked;
 lock(true);let added=0,skipped=0,failed=0;
 try{
  for(const original of files){
   let file;
   try{file=await normalizeMedia(original)}
   catch{failed++;continue}
   if(!file){skipped++;continue}
   const row={id:crypto.randomUUID(),name:file.name,date:file.lastModified,file,star:false,album:sample?'Demo':'',saved};
   if(saved){try{await store('add',row)}catch{failed++;continue}}
   items.push(prepare(row));added++;
  }
  $('q').value='';mode('Photos');
  $('status').textContent=added+' added · '+skipped+' unsupported or empty · '+failed+' storage failures. '+(failed?'Check space and retry failed files.':'');
 }finally{lock(false);$('files').value=''}
}
function show(x){
 if(busy||!x)return;
 current=x;$('notice').textContent='';
 $('title').textContent=x.name;$('album').value=x.album;
 $('star').textContent=x.star?'★ Unfavorite':'☆ Favorite';
 $('download').href=x.url;$('download').download=x.name;
 $('info').textContent=(x.saved?'Saved here':'Temporary')+' · Modified '+new Date(x.date).toLocaleString()+' · '+(x.file.size/1048576).toFixed(2)+' MB';
 const media=element(x.file.type.startsWith('video/')?'video':'img');
 media.controls=true;media.alt=x.name;media.playsInline=true;
 media.onerror=()=>{$('notice').textContent='Cannot preview this format. Download the original to open it elsewhere.'};
 media.src=x.url;$('stage').replaceChildren(media);
 if(!$('view').open)$('view').showModal();
}
function move(step){show(shown[(shown.indexOf(current)+step+shown.length)%shown.length])}
async function change(patch){
 if(busy)return;
 const x=current;
 if(!patch&&!confirm('Remove this Infinity copy and its album label? Your source file stays in place.'))return;
 lock(true);
 try{
  if(x.saved)await store(patch?'put':'delete',patch?{...record(x),...patch}:x.id);
  if(patch)Object.assign(x,patch);
  else{items=items.filter(y=>y!==x);$('view').close();URL.revokeObjectURL(x.url)}
  render();
 }catch{$('notice').textContent='No changes saved. Check browser storage.';return}
 finally{lock(false)}
 if(patch){show(x);$('notice').textContent=x.saved?'Saved in this browser.':'Changed for this session.'}
}
$('view').oncancel=e=>{if(busy)e.preventDefault()};
$('view').onclose=()=>{$('stage').replaceChildren();$('download').removeAttribute('href');current=null};
$('close').onclick=()=>$('view').close();
$('star').onclick=()=>change({star:!current.star});
$('remove').onclick=()=>change(null);
$('save').onclick=()=>change({album:$('album').value.trim()});
$('prev').onclick=()=>move(-1);$('next').onclick=()=>move(1);
$('view').onkeydown=e=>{if(e.target!==$('album')&&['ArrowLeft','ArrowRight'].includes(e.key))move(e.key==='ArrowLeft'?-1:1)};
$('add').onclick=$('start').onclick=()=>$('files').click();
$('files').onchange=()=>add(Array.from($('files').files));
$('q').oninput=render;
document.querySelectorAll('[data-tab]').forEach(b=>b.onclick=()=>mode(b.dataset.tab));
$('demo').onclick=()=>{
 const c=element('canvas');c.width=720;c.height=480;
 const ctx=c.getContext('2d');
 ctx.fillStyle='#edd2a9';ctx.fillRect(0,0,720,480);
 ctx.fillStyle='#ff8954';ctx.beginPath();ctx.arc(430,196,101,0,7);ctx.fill();
 for(let i=0;i<4;i++){
  ctx.fillStyle=['#9ecbc0','#579a94','#256e6b','#143f43'][i];
  ctx.beginPath();ctx.moveTo(0,480);
  for(let x=0;x<=720;x++)ctx.lineTo(x,242+i*53+45*Math.sin(x/120+i));
  ctx.lineTo(720,480);ctx.fill();
 }
 c.toBlob(b=>add([new File([b],'Sample sunset.png',{type:'image/png'})],true));
};
window.addEventListener('beforeinstallprompt',e=>{e.preventDefault();$('install').hidden=false;$('install').onclick=()=>{e.prompt();$('install').hidden=true}});
if('serviceWorker' in navigator)navigator.serviceWorker.register('./sw.js').then(()=>navigator.serviceWorker.ready).then(()=>$('offline').textContent='Offline app files ready.').catch(()=>$('offline').textContent='Offline setup unavailable.');
async function init(){
 lock(true);
 try{db=await openDB();items=(await store('getAll')).map(prepare);$('status').textContent=items.length?'Sorted by file modification date.':''}
 catch{db=null;$('status').textContent='Browser storage unavailable. Temporary mode only.'}
 finally{lock(false);render()}
}
init();
