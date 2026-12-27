/* Local catalog search adapter. FlexSearch is vendored so this works offline. */
import {Index} from './vendor/flexsearch-0.8.214.module.min.mjs';

const normalized=value=>String(value||'').normalize('NFKD').replace(/\p{M}/gu,'').toLowerCase().replace(/[^a-z0-9]+/g,' ').trim();

export function createQuickCardSearchIndex(records){
 const index=new Index({tokenize:'forward',resolution:9,cache:100});
 const ids=new Map();
 let slot=0;
 for(const record of records||[]){
  if(!record||typeof record.id!=='string'||!record.id||typeof record.name!=='string'||!record.name)continue;
  const terms=[record.name,record.id.replace(/-/g,' '),...(Array.isArray(record.aliases)?record.aliases:[])]
   .map(normalized).filter(Boolean);
  if(!terms.length)continue;
  index.add(slot,terms.join(' '));ids.set(slot,record.id);slot++;
 }
 return Object.freeze({search(query,{limit=16}={}){
  const q=normalized(String(query||'').slice(0,2000));if(!q)return [];
  const size=Math.max(1,Math.min(64,Number(limit)||16));
  return index.search(q,size).map(slot=>ids.get(Number(slot))).filter(Boolean);
 }});
}
