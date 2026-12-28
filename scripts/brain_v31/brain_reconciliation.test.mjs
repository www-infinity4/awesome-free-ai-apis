#!/usr/bin/env node
// Small independent v3.1 reconciliation reference + regression tests.
// This is not a production database migration or a replacement Brain module.
import assert from 'node:assert/strict';
import {createHash} from 'node:crypto';
import {test} from 'node:test';

const hash=x=>createHash('sha256').update(JSON.stringify(x)).digest('hex');
const token=x=>x.normalize('NFC').trim().replace(/\s+/g,' ').toLowerCase();
const utc=x=>{
  if(typeof x!=='string'||! /^\d{4}-\d\d-\d\dT\d\d:\d\d:\d\d(?:\.\d{1,3})?(?:Z|[+-]\d\d:\d\d)$/.test(x)) throw Error('Invalid or unsupported timestamp');
  const day=x.slice(0,10);
  if(new Date(day+'T00:00:00Z').toISOString().slice(0,10)!==day) throw Error('Invalid calendar day');
  return new Date(x).toISOString();
};
function key(r){
  if(!r.concept?.trim()||!r.source_type?.trim()) throw Error('Missing historical identity');
  return hash({v:3,source_type:r.source_type,semantic_namespace:token(r.namespace||'default'),concept_key:token(r.concept),disambiguation_scope:token(r.scope||'')});
}
function url(x){
  const u=new URL(x);
  if(!['http:','https:'].includes(u.protocol)||u.username||u.password) throw Error('Invalid source URL');
  u.hash='';
  return u.href;
}
function put(m,k,v){
  if(m.has(k)) throw Error('Duplicate legacy key: '+k);
  m.set(k,v);
}
const pair=(a,b)=>JSON.stringify([a,b]);
const ordered=(a,b)=>a<b?-1:a>b?1:0;
function reconcile(revisions,registry=[],observations=[]){
  const seen=new Map(), aliases=new Map(), events=new Map(), counters=new Map(), evidence=new Map(), ids=new Map(), obs=new Map();
  const sorted=revisions.map(r=>({...r,at:utc(r.at),url:url(r.url)})).sort((a,b)=>ordered(a.at,b.at)||ordered(a.legacy,b.legacy)||a.seq-b.seq);
  for(const r of sorted){
    if(!r.legacy||!Number.isSafeInteger(r.seq)||r.seq<1||typeof r.summary!=='string') throw Error('Invalid historical revision');
    const k=key(r);
    const n=(counters.get(k)||0)+1;
    counters.set(k,n);
    const digest=hash([r.concept,r.summary,r.namespace||'default',r.scope||'']);
    const event={knowledge_id:k,revision_seq:n,digest,legacy:r.legacy,legacy_seq:r.seq,at:r.at,url:r.url,summary:r.summary};
    put(seen,pair(r.legacy,r.seq),event);
    put(events,pair(k,n),event);
    if(!aliases.has(r.legacy)) aliases.set(r.legacy,new Set());
    aliases.get(r.legacy).add(k);
    evidence.set(pair(k,r.url),{knowledge_id:k,url:r.url,count:0});
  }
  for(const f of registry){
    const event=seen.get(pair(f.legacy,f.seq));
    if(!event||!f.id) throw Error('Orphan registry entry');
    put(ids,f.id,event);
  }
  for(const o of observations){
    const e=ids.get(o.finding);
    if(!e||!o.id||e.legacy!==o.legacy||e.legacy_seq!==o.seq) throw Error('Observation registry mismatch');
    const at=utc(o.at);
    put(obs,o.id,{...e,at});
    evidence.get(pair(e.knowledge_id,e.url)).count++;
  }
  return {seen,aliases,events,counters,evidence,ids,obs};
}
function resolve(plan,id){
  const choices=plan.aliases.get(id);
  if(!choices||choices.size!==1) throw Error('Unresolved or ambiguous legacy alias');
  return [...choices][0];
}
const r=(legacy,seq,concept='memory',at='2026-01-01T00:00:00Z',extra={})=>({legacy,seq,concept,at,source_type:'API_DOCS',url:'https://example.invalid/'+legacy,summary:'test',...extra});

test('two legacy sources converge without revision sequence loss',()=>{
  const p=reconcile([r('a',1),r('b',1)]);
  assert.equal(p.events.size,2);
  assert.equal(p.counters.size,1);
  assert.equal(resolve(p,'a'),resolve(p,'b'));
  assert.deepEqual([...p.events.values()].map(e=>e.revision_seq),[1,2]);
  assert.equal(p.evidence.size,2);
});
test('one URL-scoped legacy identity can split; never choose silently',()=>{
  const p=reconcile([r('old',1,'memory'),r('old',2,'processor')]);
  assert.equal(p.aliases.get('old').size,2);
  assert.throws(()=>resolve(p,'old'),/ambiguous/);
});
test('namespaces and disambiguation scopes keep homonyms separate',()=>{
  const p=reconcile([r('a',1,'bank',undefined,{scope:'river'}),r('b',1,'bank',undefined,{scope:'finance'}),r('c',1,'bank',undefined,{namespace:'geography',scope:'river'})]);
  assert.equal(p.counters.size,3);
});
test('repeated content retains both historical events',()=>{
  const p=reconcile([r('a',1),r('a',2)]);
  const e=[...p.events.values()];
  assert.equal(e.length,2);
  assert.equal(e[0].digest,e[1].digest);
});
test('timestamps compare in UTC rather than textual timezone order',()=>{
  const p=reconcile([r('a',1,'memory','2026-01-01T02:00:00+03:00'),r('b',1,'memory','2026-01-01T00:00:00Z')]);
  assert.equal([...p.events.values()][0].legacy,'a');
  assert.throws(()=>utc('2026-02-30T00:00:00Z'));
});
test('registry entries without observations remain; independent observations survive',()=>{
  const p=reconcile([r('a',1),r('b',1)],[{id:'f1',legacy:'a',seq:1},{id:'f2',legacy:'b',seq:1}],[{id:'o1',finding:'f1',legacy:'a',seq:1,at:'2026-01-02T00:00:00Z'},{id:'o2',finding:'f1',legacy:'a',seq:1,at:'2026-01-02T00:00:00Z'}]);
  assert.equal(p.ids.size,2);
  assert.equal(p.obs.size,2);
  assert.deepEqual([...p.evidence.values()].map(e=>e.count),[2,0]);
});
test('duplicate historical revisions and orphan registry are rejected',()=>{
  assert.throws(()=>reconcile([r('a',1),r('a',1)]),/Duplicate/);
  assert.throws(()=>reconcile([r('a',1)],[{id:'f',legacy:'missing',seq:1}]),/Orphan/);
});
test('missing historical concept is rejected rather than guessed',()=>{
  assert.throws(()=>reconcile([r('a',1,'')]),/Missing/);
});
test('source canonicalization and deterministic tie ordering',()=>{
  const a=r('a',1,'memory',undefined,{url:'https://EXAMPLE.invalid:443/doc#section'});
  const b=r('b',1,'memory',undefined,{url:'https://example.invalid/doc'});
  const p=reconcile([b,a]);
  assert.equal(p.evidence.size,1);
  assert.deepEqual([...p.events.values()], [...reconcile([a,b]).events.values()]);
});
test('duplicate observation ID and mismatched registry reference are rejected',()=>{
  const rs=[r('a',1),r('a',2)];
  const fs=[{id:'f',legacy:'a',seq:1}];
  const o={id:'o',finding:'f',legacy:'a',seq:1,at:'2026-01-02T00:00:00Z'};
  assert.throws(()=>reconcile(rs,fs,[o,o]),/Duplicate/);
  assert.throws(()=>reconcile(rs,fs,[{...o,seq:2}]),/mismatch/);
});
