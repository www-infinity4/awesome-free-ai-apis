import {TINYFISH_CARDS} from './tinyfish-card-catalog.mjs';
import {HOUSING_QUICK_CARD,HOUSING_ALIASES} from './disability-housing-core.mjs';
import {HOUSING_HELP_RESOURCES,HOUSING_RESOURCE_ALIASES,housingResourceCard} from './housing-help-catalog.mjs';
import {createQuickCardSearchIndex} from './quick-card-search-index.mjs';

const normalized=value=>String(value||'').normalize('NFKD').replace(/\p{M}/gu,'').toLowerCase().replace(/[^a-z0-9]+/g,' ').trim();
const DIRECT_ALIASES=Object.freeze({bk:'burger-king',burgerking:'burger-king',mcdonalds:'mcdonalds'});

export function lookupQuickCard(id){
 if(id===HOUSING_QUICK_CARD.id)return HOUSING_QUICK_CARD;
 if(typeof id==='string'&&id.startsWith('housing-help-'))return housingResourceCard({id:id.slice('housing-help-'.length)});
 if(typeof id!=='string'||!Object.hasOwn(TINYFISH_CARDS,id))return null;
 const item=TINYFISH_CARDS[id];
 try{
  const url=new URL(item.url);
  if(url.protocol!=='https:'||url.username||url.password||url.port)return null;
  return {id:item.id,name:item.name,official:url.href,feature:'Visit '+item.name,kind:'Website',
   description:'Open the original website. Availability and services are confirmed by the provider.',
   route:'/source-quick-card.html?card='+encodeURIComponent(item.id)};
 }catch{return null}
}

const aliasesFor=id=>Object.entries(DIRECT_ALIASES).filter(([,target])=>target===id).map(([alias])=>alias);
const indexRecord=(card,aliases=[])=>card&&typeof card.id==='string'&&typeof card.name==='string'?{id:card.id,name:card.name,aliases}:null;
const QUICK_CARD_INDEX=createQuickCardSearchIndex([
 indexRecord(HOUSING_QUICK_CARD,HOUSING_ALIASES),
 ...HOUSING_HELP_RESOURCES.map(resource=>indexRecord(housingResourceCard(resource),HOUSING_RESOURCE_ALIASES[resource.id]||[])),
 ...Object.keys(TINYFISH_CARDS).map(id=>indexRecord(lookupQuickCard(id),aliasesFor(id)))
].filter(Boolean));

export function searchQuickCards(query,{limit=4}={}){
 const q=normalized(String(query||'').slice(0,2000));if(!q)return [];
 const compact=q.replace(/ /g,''),alias=DIRECT_ALIASES[compact]||'',words=q.split(' ');
 const ranked=new Map();
 const add=(card,score)=>{
  if(!card)return;
  const previous=ranked.get(card.id);
  if(!previous||score>previous.score)ranked.set(card.id,{card,score});
 };
 const housingPhrase=HOUSING_ALIASES.some(alias=>(' '+q+' ').includes(' '+normalized(alias)+' '));
 if(housingPhrase||q==='usda'||(/\b(?:disability|disabled|ssi|ssdi)\b/.test(q)&&/\b(?:home|homes|house|housing|loan)\b/.test(q)))add(HOUSING_QUICK_CARD,1100);
 for(const resource of HOUSING_HELP_RESOURCES){
  const match=(HOUSING_RESOURCE_ALIASES[resource.id]||[]).some(alias=>(' '+q+' ').includes(' '+normalized(alias)+' '));
  if(match)add(housingResourceCard(resource),1000);
 }
 for(const id of Object.keys(TINYFISH_CARDS)){
  const card=lookupQuickCard(id);if(!card)continue;
  const name=normalized(card.name),nameCompact=name.replace(/ /g,''),identity=normalized(id);
  let score=id===alias?1200:name===q?1000:nameCompact===compact?950:identity===q?900:0;
  if(!score&&q.length>=3){
   if((' '+q+' ').includes(' '+name+' '))score=800+name.length;
   else if(words.every(word=>name.split(' ').includes(word)))score=500-q.length;
  }
  if(score)add(card,score);
 }
 for(const [position,id] of QUICK_CARD_INDEX.search(q,{limit:32}).entries())add(lookupQuickCard(id),300-position);
 return [...ranked.values()].sort((a,b)=>b.score-a.score||a.card.name.localeCompare(b.card.name)).slice(0,Math.max(1,Math.min(8,Number(limit)||4))).map(item=>item.card);
}
