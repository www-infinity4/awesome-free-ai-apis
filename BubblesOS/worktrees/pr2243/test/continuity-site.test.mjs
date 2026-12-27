import test from 'node:test';
import assert from 'node:assert/strict';
import {readFile,mkdtemp,rm} from 'node:fs/promises';
import {tmpdir} from 'node:os';
import path from 'node:path';
import {pathToFileURL,fileURLToPath} from 'node:url';
import {createContinuitySite} from '../workers/continuity-site/worker.mjs';
import {buildContinuitySite,ASSETS} from '../scripts/build-continuity-site.mjs';
const sha='a'.repeat(40),request=(p,method='GET')=>new Request('https://quantaphi.org'+p,{method});
test('static gateway serves separate owner entrypoints without changing workspace',async()=>{
 const assets={'index.html':'Original notebook','owner/index.html':'<style>body{color:red}</style><script>window.test=true</script>','owner/app.mjs':'export {};'};
 const gateway=createContinuitySite(assets,sha);
 assert.equal(await (await gateway.fetch(request('/continuity/'),{})).text(),'Original notebook');
 const owner=await gateway.fetch(request('/continuity/owner/'),{});
 assert.equal(owner.status,200);assert.equal(owner.headers.get('x-continuity-source'),sha);
 assert.match(owner.headers.get('content-security-policy'),/sha256-/);
 assert.doesNotMatch(owner.headers.get('content-security-policy'),/unsafe-inline/);
 assert.match(owner.headers.get('content-security-policy'),/https:\/\/infinity-brain-clock/);
 assert.match((await gateway.fetch(request('/continuity/owner/app.mjs'),{})).headers.get('content-type'),/javascript/);
 assert.equal((await gateway.fetch(request('/continuity/missing'),{})).status,404);
 assert.equal((await gateway.fetch(request('/continuity/owner/','POST'),{})).status,405);
 assert.equal(await (await gateway.fetch(request('/continuity/owner/','HEAD'),{})).text(),'');
});
test('public X binding proxy has fixed read paths and strips all caller credentials',async()=>{
 const seen=[],gateway=createContinuitySite({},sha),env={PUBLIC_X:{async fetch(req){seen.push(req);return Response.json({ok:true});}}};
 const req=new Request('https://preview.example/api/bubbles/public-x/inbox',{headers:{Authorization:'Bearer synthetic',Cookie:'test=1'}});
 assert.equal((await gateway.fetch(req,env)).status,200);
 assert.equal(seen[0].url,'https://public-x.internal/inbox');assert.equal(seen[0].headers.has('authorization'),false);assert.equal(seen[0].headers.has('cookie'),false);
 assert.equal((await gateway.fetch(request('/continuity/api/bubbles/public-x/unknown'),env)).status,404);assert.equal(seen.length,1);
});
test('build pins and includes every reviewed workspace and owner asset',async()=>{
 const root=fileURLToPath(new URL('../',import.meta.url)),out=await mkdtemp(path.join(tmpdir(),'continuity-bundle-'));
 try{
  const manifest=await buildContinuitySite(root,out,sha);assert.equal(Object.keys(manifest.files).length,ASSETS.length+1);
  const {default:gateway}=await import(pathToFileURL(path.join(out,'index.mjs')).href);
  for(const name of ASSETS){const r=await gateway.fetch(request('/continuity/'+name),{});assert.equal(r.status,200);assert.equal(await r.text(),await readFile(path.join(root,'continuity',name),'utf8'));}
 }finally{await rm(out,{recursive:true,force:true});}
});

import {matches} from '../continuity/doctor.mjs';
test('both Continuity views share a filterable, read-only Doctor catalog',async()=>{
 const root=new URL('../continuity/',import.meta.url);
 const assets=Object.fromEntries(await Promise.all(ASSETS.map(async name=>[name,await readFile(new URL(name,root),'utf8')])));
 const gateway=createContinuitySite(assets,sha);
 for(const prefix of ['./','../']){
  const page=assets[prefix==='./'?'index.html':'owner/index.html'];
  assert.ok(page.includes(prefix+'doctor.mjs') && page.includes(prefix+'doctor.css') && page.includes('class="doctor"'));
 }
 const response=await gateway.fetch(request('/continuity/ai-routing-catalog.json'),{});
 assert.match(response.headers.get('content-type'),/^application\/json/);
 const rows=await response.json();
 assert.equal(new Set(rows.map(r=>r.id)).size,rows.length);
 assert.ok(rows.length>=24);
 for(const r of rows){
  for(const key of ['name','id','how','api_protocol','config','config_format']) assert.ok(r[key]?.trim());
  assert.ok(Array.isArray(r.required_env));
  assert.match(r.website,/^https:\/\//);
  assert.ok([true,false,null].includes(r.supports_local_endpoints));
  assert.ok(Object.hasOwn(r,'install_cmd'));
 }
 assert.deepEqual(matches(rows,'CODEX','openai-responses',true).map(r=>r.id),['codex-cli']);
 assert.ok(matches(rows,'','litellm-proxy',false).some(r=>r.id==='dspy'));
 assert.equal(matches(rows,'cursor','',true).length,0);
 assert.equal(matches(rows,'','',true).some(r=>r.id==='openrouter'),false);
 assert.ok(matches(rows,'ollama','',true).some(r=>r.id==='ollama'));
});

import {compareDepth} from '../continuity/vortex.mjs';
test('Doctor depth comparison agrees with the Python example and isolates pressure',async()=>{
 const a={core:.1,tap:.25,pressure:2.2,primary:4.4,secondary:.8,aux:.15,pump:0,error:.05};
 const b={core:.3,tap:.45,pressure:3.9,primary:4.3,secondary:1.1,aux:.17,pump:0,error:.05};
 const result=compareDepth(1,1,a,b);
 assert.equal(result.result,'Gain');
 assert.equal(result.hydraulic,9.81);
 assert.equal(result.delta.toFixed(2),'0.18');
 assert.equal(result.shallow.elastic.toFixed(4),'0.0011');
 assert.equal(compareDepth(1,1,a,{...b,pressure:50}).delta,result.delta);
 assert.equal(compareDepth(1,1,a,{...b,aux:1}).result,'Loss');
 assert.equal(compareDepth(1,1,a,{...b,error:.13}).result,'Unresolved');
 for(const change of [{core:.1},{tap:NaN},{primary:11},{pump:10},{error:-1}])
  assert.throws(()=>compareDepth(1,1,a,{...b,...change}));
 assert.ok(ASSETS.includes('vortex.mjs'));
 for(const prefix of ['','owner/']){
  const html=await readFile(new URL('../continuity/'+prefix+'index.html',import.meta.url),'utf8');
  assert.ok(html.includes('class="doctor vortex"'));
  assert.ok(html.includes((prefix?'../':'./')+'vortex.mjs'));
 }
});
