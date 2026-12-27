import {mountCardActions} from './quanta-card-actions.mjs?v=20261203-collector-main1';
import {getCollectorSpotlights,validCollectorFeature} from './collector-spotlights.mjs';
import {mountRotatingSpotlights} from './quick-card-spotlights.mjs?v=20261101-freshest1';
// Real source searches, not invented inventory, account data or offers.
const provider=(id,name,category,official,query,topics,color,extra={})=>({id,name,category,official,query,topics,color,...extra});
export const PREMIUM_CARDS=Object.freeze([
 provider('vamworld','VAMWorld','Coin varieties','https://vamworld.com/','Morgan dollar',['Scarface VAM-1B4','Hot Lips VAM-4','Spitting Eagle VAM-3'],'#514536'),
 provider('pcgs','PCGS CoinFacts','Coins','https://www.pcgs.com/coinfacts','Morgan dollar',['Morgan dollars','Photograde','Certification verification'],'#243b56'),
 provider('ngc','NGC Coin Explorer','Coins','https://www.ngccoin.com/coin-explorer/','Morgan dollar',['Morgan dollars','Coin census','Variety attribution'],'#333f6c'),
 provider('heritage','Heritage Auctions','Auctions','https://coins.ha.com/','Morgan dollar auction',['Carson City Morgan','Early silver dollars','Gold coins'],'#42332c'),
 provider('topps','Topps','Trading cards','https://www.topps.com/','baseball cards',['2026 Chrome Baseball','Nolan McLean RC','Konnor Griffin autograph'],'#a72532'),
 provider('beckett','Beckett','Trading cards','https://www.beckett.com/','baseball card grading',['2026 Topps #1 Aaron Judge','BGS graded examples','Beckett price guide'],'#1b4255'),
 provider('christies',"Christie’s",'Auctions','https://www.christies.com/','photographs auction',['Photography','Jewellery','Music memorabilia'],'#712f38'),
 provider('morrison-hotel-gallery','Morrison Hotel Gallery','Music photography','https://morrisonhotelgallery.com/','Pink Floyd',['Pink Floyd','The Rolling Stones','Jazz photography'],'#292727'),
 provider('rolling-stone','Rolling Stone','Music','https://www.rollingstone.com/','music',['Pink Floyd','Tool','Music news'],'#a62831'),
 provider('coinworld','Coin World','Coin news','https://www.coinworld.com/','coin news',['Latest coin news','Morgan dollars','Auction news'],'#334a58'),
 provider('coinage','COINage','Coin news','https://www.coinagemag.com/','silver dollars',['Silver dollars','Coin collecting','Rare coins'],'#716044'),
 provider('shoplc-premium','Shop LC · Premium','Shopping','https://www.shoplc.com/collections/chairmans-collection','platinum diamond jewelry',['Platinum','Diamond rings','Tanzanite'],'#3e304a'),
 provider('sonic','SONIC','Restaurants','https://pages-a.sonicdrivein.com/deals/','deals',['Deals','Rewards','Menu'],'#a12c39'),
 provider('burger-king','Burger King','Restaurants','https://www.bk.com/','offers',['Royal Perks','Offers','Menu'],'#843b23'),
 provider('mcdonalds','McDonald’s','Restaurants','https://www.mcdonalds.com/us/en-us/deals.html','deals',['App deals','Rewards','Menu'],'#9b2429'),
 // Local dining: individually addressable cards, official restaurants only. No inferred prices or availability.
 provider("denver-sams-no3","Sam’s No. 3 · Downtown",'Restaurants',"https://samsno3.com/","green chili breakfast burrito",["Green chili","Kitchen Sink Burrito","Breakfast"],'#3c5357',{dining:{"district":"Downtown Denver","address":"1500 Curtis St, Denver, CO 80202","highlight":"Old-school diner with an extensive menu, breakfast burritos, and Colorado green chile.","menu":"https://samsno3.com/","booking":null}}),
 provider("denver-work-and-class","Work & Class · RiNo",'Restaurants',"https://www.workandclassdenver.com/","slow roasted meats empanadas",["Dinner menu","Shareable meats","Empanadas"],'#3c5357',{dining:{"district":"RiNo","address":"2500 Larimer St, Denver, CO 80205","highlight":"Lively Latin-American and Southern-inspired food designed to share. RiNo location accepts reservations.","menu":"https://www.workandclassdenver.com/locations","booking":{"label":"Check reservations","url":"https://www.workandclassdenver.com/"}}}),
 provider("denver-major-tom","Major Tom · RiNo",'Restaurants',"https://majortomdenver.com/","seasonal dinner champagne small plates",["Dinner","Champagne","Seasonal menu"],'#3c5357',{dining:{"district":"RiNo","address":"2845 Larimer St, Denver, CO 80205","highlight":"Intimate seasonal cooking, grower Champagne and cocktails from the team behind Beckon.","menu":"https://majortomdenver.com/","booking":{"label":"Check reservations","url":"https://majortomdenver.com/"}}}),
 provider("denver-steubens","Steuben’s Uptown",'Restaurants',"https://steubens.com/","fried chicken comfort food",["Fried chicken","Brunch","Desserts"],'#3c5357',{dining:{"district":"Uptown","address":"523 E 17th Ave, Denver, CO 80203","highlight":"Regional American comfort classics and a retro neighborhood dining room.","menu":"https://steubens.com/denver-uptown-steubens-food-menu","booking":{"label":"Check reservations","url":"https://steubens.com/"}}}),
 provider("denver-hampton-social","The Hampton Social · Denver",'Restaurants',"https://www.thehamptonsocial.com/denver","seafood lobster roll coastal brunch",["Brunch","Seafood","Coastal menu"],'#3c5357',{dining:{"district":"Lower Highland","address":"2501 16th St, Denver, CO 80211","highlight":"Coastal-inspired dining, seafood and lively brunches in a bright, social setting.","menu":"https://www.thehamptonsocial.com/denver","booking":{"label":"Check reservations","url":"https://www.thehamptonsocial.com/denver"}}}),
 provider("denver-rhein-haus","Rhein Haus · Denver",'Restaurants',"https://www.rheinhausdenver.com/","giant pretzel house sausages",["Pretzels","Bocce","Dinner menu"],'#3c5357',{dining:{"district":"Downtown / Market Street","address":"1415 Market St, Denver, CO 80202","highlight":"Bavarian-inspired beer hall with house-made sausages, pretzels and indoor bocce.","menu":"https://www.rheinhausdenver.com/menus","booking":{"label":"Check reservations","url":"https://www.rheinhausdenver.com/contact"}}}),
 provider("denver-atomic-cowboy","Atomic Cowboy · Colfax",'Restaurants',"https://www.theatomiccowboy.com/locations-colfax","Denver Biscuit Company Fat Sullys pizza",["Breakfast biscuits","Fat Sully’s Pizza","Late-night"],'#3c5357',{dining:{"district":"City Park / Colfax","address":"3237 E Colfax Ave, Denver, CO 80206","highlight":"Denver Biscuit Company by day and Fat Sully’s pizza into the night at the Colfax location.","menu":"https://www.theatomiccowboy.com/locations-colfax","booking":{"label":"Join waitlist","url":"https://www.theatomiccowboy.com/locations"}}}),
 provider("denver-casa-bonita","Casa Bonita · Lakewood",'Restaurants',"https://www.casabonitadenver.com/","cliff divers waterfall Mexican food",["Cliff diving","Family outing","Dining"],'#3c5357',{dining:{"district":"Lakewood","address":"6715 W Colfax Ave, Lakewood, CO 80214","highlight":"Theatrical Mexican dining with cliff divers and an indoor waterfall; advance reservations are required.","menu":"https://www.casabonitadenver.com/","booking":{"label":"Check reservations","url":"https://www.casabonitadenver.com/"}}}),
 provider('loc','Library of Congress','Archives','https://www.loc.gov/collections/','historic radio photographs',['Historic radios','Jazz photographs','Historic maps'],'#3b3849'),
 provider('nasa-library','NASA Image Library','Science','https://images.nasa.gov/','Carina nebula',['Carina nebula','James Webb telescope','Apollo 11'],'#172d50')
]);
const make=(tag,cls,text)=>{const e=document.createElement(tag);e.className=cls||'';if(text!==undefined)e.textContent=text;return e};
export function sourceURL(value,host){try{const u=new URL(value);if(u.protocol!=='https:'||u.username||u.password)return null;if(host&&u.hostname!==host&&!u.hostname.endsWith('.'+host))return null;return u.href}catch{return null}}
export function normalizeResults(data,card){
 if(card.id==='nasa-library')return (data?.collection?.items||[]).map(x=>{const d=x.data?.[0]||{};return {title:d.title,url:'https://images.nasa.gov/details/'+encodeURIComponent(d.nasa_id||''),image:x.links?.find(l=>l.rel==='preview')?.href,description:d.description,credit:d.secondary_creator||d.photographer||d.center||'NASA',date:d.date_created}}).filter(x=>x.title&&sourceURL(x.image));
 const host=new URL(card.official).hostname.replace(/^www\./,'').replace(/^coins\./,'');
 return (Array.isArray(data?.results)?data.results:[]).filter(x=>sourceURL(x.url,host)).map(x=>({title:String(x.title||''),url:x.url,image:sourceURL(x.img_src||x.thumbnail_src||x.thumbnail||x.image_url||x.image||x.og_image||''),description:String(x.content||x.description||''),credit:new URL(x.url).hostname,date:x.publishedDate||''})).filter(x=>x.title).slice(0,8);
}
// The image index and story search can return the same publisher page with
// different campaign parameters. Match only the publisher article URL, never
// by headline similarity; an unrelated photograph must not appear on a story.
function articleKey(value){
 const safe=sourceURL(value);if(!safe)return '';
 const url=new URL(safe);url.hash='';
 for(const key of [...url.searchParams.keys()])
  if(/^(?:utm_.*|fbclid|gclid)$/i.test(key))url.searchParams.delete(key);
 return url.origin+url.pathname.replace(/\/+$/,'')+url.search;
}
export function attachArticleImages(rows,art){
 const byArticle=new Map();
 for(const item of art){
  const key=articleKey(item.url);
  if(key&&sourceURL(item.image)&&!byArticle.has(key))byArticle.set(key,item.image);
 }
 return rows.map(row=>({...row,image:row.image||byArticle.get(articleKey(row.url))||null}));
}
const cache=new Map();
async function lookup(card,query){
 const key=card.id+'|'+query,cached=cache.get(key);if(cached&&Date.now()-cached.time<900000)return cached;
 const url=card.id==='nasa-library'?new URL('https://images-api.nasa.gov/search'):new URL('https://orange-brook-a2ac.marvaseater.workers.dev/search');
 if(card.id==='nasa-library'){url.search=new URLSearchParams({q:query,media_type:'image',page_size:'12'})}
 else {const host=new URL(card.official).hostname.replace(/^www\./,'').replace(/^coins\./,'');url.search=new URLSearchParams({q:'site:'+host+' '+query,format:'json',categories:'general',safesearch:'1'})}
 const response=await fetch(url,{credentials:'omit',signal:AbortSignal.timeout(14000)});if(!response.ok)throw new Error('Source search unavailable');
 let rows=normalizeResults(await response.json(),card);
 // Use the broker's attributed image previews when available; never invent art.
 if(card.id!=='nasa-library'){
  try{const pictures=new URL(url);pictures.searchParams.set('categories','images');const r=await fetch(pictures,{credentials:'omit',signal:AbortSignal.timeout(7000)});if(r.ok){const art=normalizeResults(await r.json(),card).filter(x=>x.image);const urls=new Set(rows.map(x=>articleKey(x.url)));rows=attachArticleImages(rows,art);for(const row of art){const key=articleKey(row.url);if(!urls.has(key)){rows.push(row);urls.add(key)}}if(art.length&&!rows[0]?.image)rows=[art[0],...rows.filter(x=>articleKey(x.url)!==articleKey(art[0].url))];}}catch{}
 }
 const result={time:Date.now(),rows:rows.slice(0,12)};cache.set(key,result);return result;
}

/* A collectible is the main visual object, not a generic search field. Source
 * links accompany each photographed example; no image is invented or retouched. */
export function mountCollectorGallery(host,card){
 const items=getCollectorSpotlights(card.id)?.filter(validCollectorFeature);
 if(!items?.length)return false;
 let selected=0;
 const caption=make('p','premium-feature-caption','REAL COLLECTIBLE · ORIGINAL-SOURCE IMAGE');
 const presentation=make('div','premium-feature-layout');
 const controls=make('nav','premium-feature-nav');
 controls.setAttribute('aria-label',card.name+' example navigation');
 const previous=make('button','premium-feature-arrow','‹');
 const next=make('button','premium-feature-arrow','›');
 previous.type=next.type='button';
 previous.setAttribute('aria-label','Previous photographed example');
 next.setAttribute('aria-label','Next photographed example');
 const counter=make('span','premium-feature-count');
 controls.append(previous,counter,next);
 const itemActions=make('div','premium-feature-action-host');
 function draw(){
  const item=items[selected];
  presentation.replaceChildren();
  itemActions.replaceChildren();
  const picture=make('a','premium-feature-image-link');
  picture.href=item.imageSource;picture.target='_blank';picture.rel='noopener noreferrer';
  picture.setAttribute('aria-label','See original photograph: '+item.title);
  const photo=make('img','premium-feature-image');
  photo.src=item.image;photo.alt=item.title+'; photograph credited to '+item.credit;
  photo.decoding='async';photo.loading='eager';photo.referrerPolicy='no-referrer';
  photo.addEventListener('error',()=>{
   picture.replaceChildren(make('span','premium-image-unavailable','Original image unavailable here. Open the photographed source.'));
  },{once:true});
  picture.append(photo);
  const information=make('div','premium-feature-information');
  information.append(
   make('p','premium-feature-eyebrow',item.subhead),
   make('h3','',item.title),
   make('p','premium-feature-description',item.detail)
  );
  const facts=make('div','premium-feature-facts');
  for(const fact of item.facts)facts.append(make('span','',fact));
  information.append(facts,make('p','premium-feature-value',item.valueNote));
  const original=make('a','premium-feature-source','View photographed source');
  original.href=item.imageSource;original.target='_blank';original.rel='noopener noreferrer';
  information.append(original,make('p','premium-feature-credit','Image: '+item.credit));
  if(item.id==='scarface-ms62'){
   const comparable=make('a','premium-feature-comparable','View the separate 2024 Heritage auction comparable');
   comparable.href='https://coins.ha.com/itm/morgan-dollars/1888-o-1-scarface-vam-1b3-ms64-pcgs-cac/a/1377-2187.s';
   comparable.target='_blank';comparable.rel='noopener noreferrer';information.append(comparable);
  }
  presentation.append(picture,information);
  counter.textContent=(selected+1)+' of '+items.length;
  previous.disabled=selected===0;next.disabled=selected===items.length-1;
  mountCardActions(itemActions,{
   id:card.id+'-spotlight-'+item.id,name:item.title,category:card.category,
   url:item.imageSource,featureUrl:item.imageSource,titleQuickSearch:true,
   route:'/?card='+encodeURIComponent(card.id)+'&spotlight='+encodeURIComponent(item.id)
  });
 }
 previous.addEventListener('click',()=>{if(selected>0){selected--;draw();}});
 next.addEventListener('click',()=>{if(selected<items.length-1){selected++;draw();}});
 const wanted=new URLSearchParams(location.search).get('spotlight');
 selected=Math.max(0,items.findIndex(x=>x.id===wanted));
 host.append(caption,presentation,controls,itemActions);
 draw();
 return true;
}

export function mountPremiumCard(card){
 const article=make('article','iqc-card premium-card');if(card.dining)article.classList.add('denver-dining-card');article.dataset.sourceId=card.id;article.dataset.sourceName=card.name;article.dataset.sourceReady='true';article.dataset.official=card.official;article.dataset.sourceCategory=card.category;article.dataset.sourceQuery=card.query;article.style.setProperty('--premium-accent',card.color);
 const header=make('header','premium-heading');header.append(make('p','iqc-kind',card.category+' · INFINITY 2026®'),make('h2','',card.name));
 const identity=make('a','premium-origin',new URL(card.official).hostname);identity.href=card.official;identity.target='_blank';identity.rel='noopener noreferrer';header.append(identity);
 const browse=make('a','premium-browse-source',card.dining?'Visit official restaurant ↗':'Explore '+card.name+' listings ↗');browse.href=card.official;browse.target='_blank';browse.rel='noopener noreferrer';header.append(browse);
 const form=make('form','premium-search');const label=make('label','',card.id==='nasa-library'?'Explore the NASA image collection':'Search '+card.name);
 const field=make('input');field.type='search';field.value=card.query;field.required=true;field.maxLength=160;field.setAttribute('aria-label','Search '+card.name);label.append(field);
 const submit=make('button','','Search');submit.type='submit';form.append(label,submit);
 const topics=make('div','premium-topics');topics.setAttribute('aria-label',card.name+' topics');
 for(const topic of card.topics){const b=make('button','',topic);b.type='button';b.addEventListener('click',()=>{article.dataset.spotlightManual='true';field.value=topic;void run()});topics.append(b)}
 const state=make('p','premium-state','Choose a topic or search the original source.');state.setAttribute('role','status');
 const content=make('div','premium-content'),actions=make('div');
 const gallery=make('div','premium-feature-host');
 const hasGallery=mountCollectorGallery(gallery,card);
 const searchDetails=make('details','premium-research-details');
 const searchToggle=make('summary','','Search additional '+card.name+' records');
 searchDetails.append(searchToggle,form);
 const disclaimer=make('p','premium-footnote',card.id==='nasa-library'?'NASA collection images and captions. Check the original record for credits and usage guidance.':card.category==='Restaurants'?'Search original restaurant pages. Confirm current offers, dates and eligibility at the restaurant.':card.category==='Auctions'||card.category==='Shopping'?'Original-source search results. Confirm price, availability and sale details on the source page.':'Independent QuantaPhi research card · original publisher sources.');
 let diningInfo=null;
 if(card.dining){
  diningInfo=make('div','denver-dining-details');
  diningInfo.append(make('p','denver-dining-place',card.dining.district+' · '+card.dining.address),
   make('p','denver-dining-description',card.dining.highlight));
  const links=make('nav','denver-dining-links');links.setAttribute('aria-label',card.name+' restaurant actions');
  const add=(label,href,primary=false)=>{
   const a=make('a',primary?'denver-dining-main':'',label);
   a.href=href;a.target='_blank';a.rel='noopener noreferrer';links.append(a);
  };
  add('View menu',card.dining.menu,true);
  const directions=new URL('https://www.google.com/maps/search/?api=1');
  directions.searchParams.set('query',card.dining.address);
  add('Directions',directions.href);
  if(card.dining.booking)add(card.dining.booking.label,card.dining.booking.url);
  diningInfo.append(links,make('p','denver-dining-note','View current menus and booking options at the restaurant. This card does not place a reservation or claim live availability.'));
 }
 if(hasGallery){
  state.textContent='Featured original photographs · select a topic to research more.';
  article.append(header,gallery,topics,searchDetails,state,content,disclaimer);
 }else if(diningInfo)article.append(header,diningInfo,content,disclaimer,actions);
 else article.append(header,content,form,topics,state,disclaimer,actions);
 if(!hasGallery)mountCardActions(actions,{...card,route:'/?card='+card.id,featureUrl:card.official});
 const rotating=!hasGallery&&['Restaurants','Shopping','Trading cards','Auctions'].includes(card.category);
 let serial=0,loaded=false;
 if(rotating)mountRotatingSpotlights(article,card,{onEmpty:()=>{if(!loaded)void run()}});
 async function run(){
  const query=field.value.trim();if(!query)return;const request=++serial;loaded=true;state.textContent='Searching '+card.name+'…';article.setAttribute('aria-busy','true');
  try{
   const result=await lookup(card,query);if(request!==serial)return;
   content.replaceChildren();const rows=hasGallery?result.rows.filter(row=>row.image):result.rows;const requested=new URLSearchParams(location.search).get('item');let selected=Math.max(0,rows.findIndex(row=>hash(row.url)===requested));
   state.textContent=rows.length+' original-source results · checked '+new Date(result.time).toLocaleTimeString([],{hour:'numeric',minute:'2-digit'});
   if(!rows.length){state.textContent=hasGallery?'No other source photographs found. The attributed featured examples remain above.':'No verified source results returned. Try another topic or use the original source above.';return}
   const visual=make('section','premium-selected');const nav=make('div','premium-result-nav');
   const previous=make('button','','‹ Previous item'),count=make('span'),next=make('button','','Next item ›');previous.type=next.type='button';nav.append(previous,count,next);
   function show(){
    const row=rows[selected];visual.replaceChildren();
    const media=make('div','premium-media');
    const fallback=make('div','premium-photo-fallback');
    fallback.append(make('strong','','Publisher photograph unavailable here'),
     make('p','','View the original result for full photographs, availability and sale details.'));
    const photoLink=make('a','premium-photo-source','See images at '+card.name+' ↗');
    photoLink.href=row.url;photoLink.target='_blank';photoLink.rel='noopener noreferrer';fallback.append(photoLink);
    media.append(fallback);visual.append(media);
    if(row.image){
     const image=make('img','premium-photo');image.alt=row.title;image.referrerPolicy='no-referrer';image.loading='lazy';image.hidden=true;
     image.addEventListener('load',()=>{if(image.isConnected){image.hidden=false;fallback.hidden=true}},{once:true});
     image.addEventListener('error',()=>{image.remove();fallback.hidden=false},{once:true});
     media.prepend(image);image.src=row.image;
    }
    visual.append(make('p','premium-credit',row.credit+(row.date?' · '+String(row.date).slice(0,10):'')),make('h3','',row.title),make('p','premium-description',String(row.description||'').replace(/<[^>]*>/g,'').slice(0,600)));
    const open=make('a','premium-open','Read at '+card.name+' ↗');open.href=sourceURL(row.url);open.target='_blank';open.rel='noopener noreferrer';visual.append(open);
    const itemActions=make('div');mountCardActions(itemActions,{id:card.id+'-item-'+hash(row.url),name:row.title,category:card.category,url:row.url,route:'/?card='+card.id+'&topic='+encodeURIComponent(query)+'&item='+hash(row.url)});visual.append(itemActions);
    count.textContent=(selected+1)+' / '+rows.length;previous.disabled=selected===0;next.disabled=selected===rows.length-1;
   }
   previous.addEventListener('click',()=>{selected--;show()});next.addEventListener('click',()=>{selected++;show()});content.append(visual,nav);show();
  }catch{if(request===serial){content.replaceChildren();state.textContent=card.name+' search is unavailable right now. Retry or use the original source above.'}}
  finally{if(request===serial)article.removeAttribute('aria-busy')}
 }
 article.addEventListener('oracle:activate',()=>{if(!hasGallery&&!rotating&&!loaded)void run()});
 form.addEventListener('submit',e=>{e.preventDefault();article.dataset.spotlightManual='true';void run()});
 const params=new URLSearchParams(location.search);if(params.get('card')===card.id&&params.get('topic'))field.value=params.get('topic').slice(0,160);
 // Only the card actually displayed makes a request; hidden banks never fan out.
 const observer=new IntersectionObserver(items=>{if(items.some(x=>x.isIntersecting)&&!loaded&&!hasGallery&&!rotating)void run()});observer.observe(article);
 return article;
}
function hash(text){let n=2166136261;for(const c of text)n=Math.imul(n^c.charCodeAt(0),16777619);return (n>>>0).toString(36)}
function mount(){const bank=document.getElementById('premiumSourceCards');if(!bank)return;for(const card of PREMIUM_CARDS)bank.append(mountPremiumCard(card));window.dispatchEvent(new Event('quantaphi:source-cards-ready'))}
if(typeof document!=='undefined'){if(document.readyState==='loading')document.addEventListener('DOMContentLoaded',mount,{once:true});else mount()}
