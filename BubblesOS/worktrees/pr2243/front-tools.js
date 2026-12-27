const pages=[
 ['Shopping Mall','Compare products and review your shopping list.','/shopping-mall/'],
 ['Mine-Sweeper','Review photos, remove metadata and save notes.','/mine-sweeper/'],
 ['Cloud Record','Index recordings and find a moment by date or time.','/cloud-record/'],

 ['View Master','Browse a visual gallery or open local photos from this device.','/view-master.html'],
 ['Avatar AI','Turn a project idea into a prompt or a Complete Me brief.','/avatarai/','avatar-ai.png'],
 ['Story Writer','Draft, revise and organize scenes.','/?card=story-writer#oracleCardDeck','phi-scholastic-reader.webp'],
 ['Image Builder','Create and review artwork.','/?card=image-builder#oracleCardDeck','phi-data-analyst.webp'],
 ['Bubbles','Open chat and find your projects.','/bubbles.html','bubbles-introduction.webp'],
 ['Newsroom','Read articles and check sources.','/newsroom/index.html'],
 ['Learn','Explore science and research guides.','/learn/'],
 ['Directory','Find public contacts and services.','/directory/'],
 ['Video Studio','Work with video projects.','/video-studio.html'],
 ['Housing help','Look up housing resources.','/housing-help.html'],
 ['Quick Card builder','Create a card for a website.','/quick-card-builder.html'],
 ['Homepage','Return to search and the Quick Card viewer.','/']
];
const get=id=>document.getElementById(id);
function tile([title,summary,url]){
 const link=document.createElement('a');
 link.href=url;
 const detail=document.createElement('small');
 detail.textContent=summary;
 link.append(title,detail);
 return link;
}

async function directory(){
 const field=get('find'),list=get('pages');
 function filter(){
  const terms=field.value.toLowerCase().trim().split(/\s+/);
  let visible=0;
  for(const link of list.children){
   link.hidden=!terms.every(term=>(link.textContent+' '+link.pathname).toLowerCase().includes(term));
   if(!link.hidden)visible++;
  }
  get('matches').textContent=visible?visible+' of '+list.children.length+' links':'No matches. Try “photo”, “chat” or “story”.';
 }
 field.addEventListener('input',filter);
 list.replaceChildren(...pages.map(tile));
 filter();
 try{
  const response=await fetch('/sitemap.xml');
  if(!response.ok)throw Error();
  const xml=new DOMParser().parseFromString(await response.text(),'application/xml');
  if(xml.querySelector('parsererror'))throw Error();
  const seen=new Set([...pages.map(p=>p[2]),'/front-sitemap.html']);
  for(const loc of xml.querySelectorAll('loc')){
   const url=new URL(loc.textContent.trim());
   if(url.origin!=='https://quantaphi.org'||url.pathname.startsWith('//')||seen.has(url.pathname))continue;
   seen.add(url.pathname);
   const title=url.pathname.replace(/(?:\/index)?\.html$/,'').split('/').filter(Boolean).join(' · ').replaceAll('-',' ').replace(/\b\w/g,c=>c.toUpperCase());
   list.append(tile([title,url.pathname,url.pathname]));
  }
  filter();
 }catch{get('notice').textContent='The full index is unavailable. Featured links still work.'}
}
function viewer(){
 const featured=pages.filter(p=>p[3]);
 let items=featured,index=0,start;
 const image=get('image'),open=get('open'),files=get('photos');
 function show(i){
  index=(i+items.length)%items.length;
  const [title,summary,url,src]=items[index];
  get('error').hidden=true;
  image.alt=title;
  image.src=src.startsWith('blob:')?src:'/assets/'+(src.endsWith('.png')?'share/pages/':'')+src;
  get('title').textContent=title;
  get('summary').textContent=summary;
  get('counter').textContent=(index+1)+' / '+items.length;
  open.hidden=!url;
  open.href=url||'#';
  open.textContent='Open '+title;
  get('prev').disabled=get('next').disabled=items.length===1;
 }
 image.onerror=()=>{get('error').hidden=false};
 get('prev').onclick=()=>show(index-1);
 get('next').onclick=()=>show(index+1);
 document.addEventListener('keydown',e=>{
  if(e.altKey||e.ctrlKey||e.metaKey||e.target===files)return;
  if(e.key==='ArrowLeft')show(index-1);
  if(e.key==='ArrowRight')show(index+1);
 });
 image.onpointerdown=e=>{start=e;image.setPointerCapture(e.pointerId)};
 image.onpointercancel=()=>{start=null};
 image.onpointerup=e=>{
  if(!start||e.pointerId!==start.pointerId)return;
  const dx=e.clientX-start.clientX,dy=e.clientY-start.clientY;
  if(Math.abs(dx)>Math.max(45,Math.abs(dy)*1.4))show(index+(dx<0?1:-1));
  start=null;
 };
 function clear(){
  if(items!==featured)items.forEach(item=>URL.revokeObjectURL(item[3]));
 }
 files.onchange=()=>{
  const local=[...files.files].filter(f=>/^image\/(jpeg|png|webp|gif|avif)$/i.test(f.type));
  if(!local.length){get('error').hidden=false;return}
  clear();
  items=local.map(f=>[f.name,'Local photo · stays on this device',null,URL.createObjectURL(f)]);
  get('reset').hidden=false;
  show(0);
 };
 get('reset').onclick=()=>{
  clear();files.value='';items=featured;get('reset').hidden=true;show(0);
 };
 show(0);
}
if(get('find'))directory();
if(get('photos'))viewer();
