import {BRAND_PRODUCT_CARDS,validBrandProduct} from '/brand-product-cards.mjs';
import {WALMART_PRODUCTS} from '/walmart-card.mjs';
const $=id=>document.getElementById(id);
// December 18 checks: unavailable photo, retired SKU, and unconfirmed listing.
const unavailable=new Set(['pepe-brooke','levis-501-dark','carhartt-dearborn-black']);
const products=[...BRAND_PRODUCT_CARDS.filter(p=>validBrandProduct(p)&&!unavailable.has(p.id)),
 ...WALMART_PRODUCTS.map(p=>({...p,title:p.name,brand:'Walmart',region:'US'}))];
const icon=url=>'https://www.google.com/s2/favicons?sz=128&domain='+encodeURIComponent(new URL(url).hostname);
for(const [name,url] of [['Carhartt','https://www.carhartt.com/'],['Shop LC','https://www.shoplc.com/'],['Maurices','https://www.maurices.com/'],['RadioShack','https://www.radioshack.com/'],["Spencer’s",'https://www.spencersonline.com/']]){
 const a=document.createElement('a'),img=new Image();
 a.href=url;a.target='_blank';a.rel='noopener noreferrer';
 img.alt='';img.src=icon(url);img.onerror=()=>img.remove();
 a.append(img,name+' ↗');$('more').append(a);
}
const key='qp:mall:list:v1';
let saved=[];
try{
 const ids=JSON.parse(localStorage.getItem(key)||'[]');
 if(Array.isArray(ids))saved=products.filter(p=>ids.includes(p.id));
}catch{}
function review(){
 $('count').textContent='Review list ('+saved.length+')';
 $('list').replaceChildren();
 if(!saved.length)$('list').textContent='Your shopping list is empty.';
 for(const p of saved){
  const row=document.createElement('div'),link=document.createElement('a'),remove=document.createElement('button');
  row.className='row';
  link.href=p.url;link.target='_blank';link.rel='noopener noreferrer';
  link.textContent=p.brand+' · '+p.title+' ↗';
  remove.textContent='Remove';remove.onclick=()=>toggle(p);
  row.append(link,remove);$('list').append(row);
 }
}
function toggle(p){
 saved=saved.includes(p)?saved.filter(x=>x!==p):[...saved,p];
 try{localStorage.setItem(key,JSON.stringify(saved.map(x=>x.id)))}
 catch{$('storage').textContent='This list is available only until you leave the page.'}
 review();show(index);
}
let items=[],index=0;
function show(i){
 $('product').hidden=!items.length;
 if(!items.length){$('status').textContent='No products found. Try another store or search.';return}
 index=(i+items.length)%items.length;
 const p=items[index];
 $('status').textContent=(index+1)+' of '+items.length+' items';
 $('name').textContent=p.title;
 $('brand').textContent=p.brand+' · '+p.region;
 $('description').textContent=p.description;
 $('merchant').href=p.url;
 $('add').textContent=saved.includes(p)?'Remove from list':'Add to list';
 $('add').onclick=()=>toggle(p);
 $('logo').hidden=false;
 $('logo').src=icon(p.url);
 $('photo').hidden=false;$('unavailable').hidden=true;
 $('photo').alt=p.title;$('photo').src=p.image;
 $('prev').disabled=$('next').disabled=items.length<2;
}
$('logo').onerror=()=>{$('logo').hidden=true};
$('photo').onerror=()=>{$('unavailable').hidden=false;$('photo').hidden=true};
function filter(){
 const term=$('query').value.trim().toLowerCase();
 items=products.filter(p=>(!$('store').value||p.brand===$('store').value)&&
  [p.brand,p.title,p.description,p.category].join(' ').toLowerCase().includes(term));
 show(0);
}
for(const brand of new Set(products.map(p=>p.brand)))$('store').add(new Option(brand,brand));
$('query').oninput=$('store').onchange=filter;
$('prev').onclick=()=>show(index-1);
$('next').onclick=()=>show(index+1);
let start;
$('photo').onpointerdown=e=>{start=e;e.target.setPointerCapture(e.pointerId)};
$('photo').onpointercancel=()=>{start=null};
$('photo').onpointerup=e=>{
 if(!start||e.pointerId!==start.pointerId)return;
 const delta=e.clientX-start.clientX;
 if(Math.abs(delta)>Math.max(50,Math.abs(e.clientY-start.clientY)*1.5))show(index+(delta<0?1:-1));
 start=null;
};
review();filter();
