import test from 'node:test';
import assert from 'node:assert/strict';
import {DatabaseSync} from 'node:sqlite';
import {readFileSync,mkdtempSync,rmSync} from 'node:fs';
import {tmpdir} from 'node:os';
import {join} from 'node:path';
import vm from 'node:vm';
import {executeConsentStatement} from '../workers/bubbles-cloud-browser/signed-assist-statements.mjs';
import {selectSignedAssistDb} from '../workers/bubbles-cloud-browser/signed-assist-storage.mjs';
import {serverAssist} from '../workers/bubbles-cloud-browser/server-assist.mjs';
const source=readFileSync('workers/bubbles-cloud-browser/consent.mjs','utf8').replace(/^import .*;$/gm,'').replace('export class BrowserConsentStore','class BrowserConsentStore')+'\nthis.Store=BrowserConsentStore';
const context={DurableObject:class{constructor(ctx){this.ctx=ctx}},executeConsentStatement,Date,console};
vm.runInNewContext(source,context);
const read='SELECT status,result,expires_ms FROM bubbles_chatgpt_bridge WHERE id=?';
const insert="INSERT OR IGNORE INTO bubbles_chatgpt_bridge(id,action,payload,status,created_ms,updated_ms,expires_ms) VALUES(?,'server_assist',?,'server_pending',?,?,?)";
function fixture(file=':memory:'){
 const sql=new DatabaseSync(file),originalRows=new Map();let originalWrites=0,modelCalls=0,queue=Promise.resolve();const inputs=[];
 sql.exec('CREATE TABLE IF NOT EXISTS test_kv(key TEXT PRIMARY KEY,value TEXT)');
 const storage={get:async key=>{const r=sql.prepare('SELECT value FROM test_kv WHERE key=?').get(key);return r?JSON.parse(r.value):undefined},
  put:async(key,value)=>sql.prepare('INSERT OR REPLACE INTO test_kv VALUES(?,?)').run(key,JSON.stringify(value)),
  transaction(fn){
   const next=queue.then(async()=>{sql.exec('BEGIN');try{const result=await fn(storage);sql.exec('COMMIT');return result}catch(error){sql.exec('ROLLBACK');throw error}});
   queue=next.catch(()=>{});return next;
  },
  sql:{exec(query,...params){const statement=sql.prepare(query);
   if(statement.columns().length){const rows=statement.all(...params);return {toArray:()=>rows,one:()=>rows[0]};}
   statement.run(...params);return {toArray:()=>[]};
  }}};
 for(const key of ['owner-chatgpt-bridge-consent','owner-browser-consent'])
  sql.prepare('INSERT OR IGNORE INTO test_kv VALUES(?,?)').run(key,JSON.stringify({enabled:true,expiresAt:Date.now()+600000}));
 const store=new context.Store({storage});
 const env={SIGNED_ASSIST_STORAGE:'consent-sqlite-v1',CONSENT:{idFromName:()=>0,get:()=>store},
  BRIDGE_DB:{prepare(){return {bind(id){return {first:async()=>originalRows.get(id)??null,run:async()=>{originalWrites++;throw Error('D1_ERROR: Exceeded maximum DB size')}}}}}}};
 const db=selectSignedAssistDb(env,{run_id:'123'});
 const args={claims:{run_id:'123'},db,store,now:1000,fetcher:async(url,options)=>{
  modelCalls++;inputs.push(JSON.parse(options.body).input);
  return Response.json({ok:true,output:'fixture answer '+modelCalls,answerStatus:'complete',receipt:{tool:'oracle.chat',status:'complete'}});
 }};
 return {sql,storage,store,env,db,args,originalRows,inputs,send:body=>serverAssist({...args,body}),counts:()=>({originalWrites,modelCalls}),close:()=>sql.close()};
}
test('ten signed turns use actual consent class + SQLite, deduplicate, preserve history and expiry without D1 writes',async()=>{
 const f=fixture();try{
  for(let turn=0;turn<10;turn++){
   assert.equal((await f.send({operation:'assist',turn,text:'public fixture '+turn})).state,'complete');
   assert.equal((await f.send({operation:'result',turn})).result.output,'fixture answer '+(turn+1));
  }
  assert.deepEqual(f.counts(),{originalWrites:0,modelCalls:10});
  assert.equal(f.sql.prepare('SELECT count(*) AS n FROM signed_public_assist').get().n,10);
  assert.match(f.inputs[2],/fixture answer 1/);
  assert.equal((await f.send({operation:'assist',turn:2,text:'public fixture 2'})).state,'complete');
  assert.equal((await f.send({operation:'assist',turn:2,text:'changed prompt'})).status,409);
  assert.equal(f.counts().modelCalls,10);
  assert.equal((await serverAssist({...f.args,now:241000,body:{operation:'result',turn:0}})).status,410);
 }finally{f.close()}
});
test('concurrent native retries claim at most one model invocation',async()=>{
 const f=fixture();try{
  const body={operation:'assist',turn:0,text:'same prompt'};
  await Promise.all([f.send(body),f.send(body)]);
  assert.equal(f.counts().modelCalls,1);assert.equal((await f.send({operation:'result',turn:0})).state,'complete');
 }finally{f.close()}
});
test('native accepted and ambiguous inserts cannot switch back to original storage',async()=>{
 for(const ambiguous of [false,true]){
  const f=fixture();try{
   const original=f.store.signedAssistQuery.bind(f.store);let lost=ambiguous;
   f.store.signedAssistQuery=async(...args)=>{const result=await original(...args);if(lost&&args[1]===insert){lost=false;throw Error('lost private response')}return result};
   const body={operation:'assist',text:'public fixture',turn:0};
   const response=await f.send(body);
   assert.equal(ambiguous?response.status:response.state,ambiguous?503:'complete');
   for(const config of [{SIGNED_ASSIST_STORAGE:'original'},{SIGNED_ASSIST_STORAGE:''}]){
    const db=selectSignedAssistDb({...f.env,...config},f.args.claims);
    assert.equal((await serverAssist({...f.args,db,body})).status,503);
   }
   await f.send(body);await f.send(body);
   assert.deepEqual(f.counts(),{originalWrites:0,modelCalls:1});
  }finally{f.close()}
 }
});
test('actual DO denies foreign IDs, arbitrary SQL, wrong method, revoked/expired grants and missing assignment',async()=>{
 const f=fixture();try{
  await assert.rejects(f.store.signedAssistQuery('123',read,['chatgpt_assist_123_0'],'first'),/assignment_conflict/);
  await f.store.assignSignedAssistStorage('123','consent-sqlite-v1');
  for(const args of [['123',read,['chatgpt_assist_456_0'],'first'],['123','DELETE FROM test_kv',[],'run'],['123',read,['chatgpt_assist_123_0'],'run']])
   await assert.rejects(f.store.signedAssistQuery(...args),/operation_denied/);
  for(const key of ['owner-chatgpt-bridge-consent','owner-browser-consent']){
   await f.storage.put(key,{enabled:true,expiresAt:0});
   await assert.rejects(f.store.signedAssistQuery('123',read,['chatgpt_assist_123_0'],'first'),/consent_revoked/);
   await f.storage.put(key,{enabled:true,expiresAt:Date.now()+600000});
  }
  await f.store.revokeChatGPT();
  assert.equal((await f.send({operation:'assist',text:'public fixture'})).status,403);
  assert.equal(f.counts().modelCalls,0);
 }finally{f.close()}
});
test('historical original turns and conflicting configuration never move or re-execute',async()=>{
 const f=fixture();try{
  f.originalRows.set('chatgpt_assist_123_9',{status:'complete',expires_ms:1});
  assert.equal((await f.send({operation:'assist',text:'public fixture',turn:0})).status,503);
  assert.equal(await f.store.getSignedAssistStorage('123'),null);
  assert.deepEqual(f.counts(),{originalWrites:0,modelCalls:0});
  assert.throws(()=>selectSignedAssistDb({...f.env,SIGNED_ASSIST_CANARY_RUN:'123'},f.args.claims),/configuration_invalid/);
  assert.throws(()=>selectSignedAssistDb({...f.env,SIGNED_ASSIST_STORAGE:'typo'},f.args.claims),/configuration_invalid/);
 }finally{f.close()}
});
test('native turn and immutable assignment survive an actual SQLite close/reopen',async()=>{
 const directory=mkdtempSync(join(tmpdir(),'bubbles-transport-')),file=join(directory,'receipts.sqlite');
 try{
  let f=fixture(file);await f.send({operation:'assist',text:'public fixture',turn:0});f.close();
  f=fixture(file);try{
   assert.equal(await f.store.getSignedAssistStorage('123'),'consent-sqlite-v1');
   assert.equal((await f.send({operation:'assist',text:'public fixture',turn:0})).state,'complete');
   assert.equal((await f.send({operation:'result',turn:0})).result.output,'fixture answer 1');
   assert.equal(f.counts().modelCalls,0);
  }finally{f.close()}
 }finally{rmSync(directory,{recursive:true,force:true})}
});
test('history storage exceptions retain the real phase and a safe code',async()=>{
 const f=fixture();try{
  await f.send({operation:'assist',text:'first fixture',turn:0});
  const original=f.store.signedAssistQuery.bind(f.store);
  f.store.signedAssistQuery=async(...args)=>{if(args[1].startsWith('SELECT payload,status,result'))throw Error('no such table: private session-key');return original(...args)};
  assert.equal((await f.send({operation:'assist',text:'follow up fixture',turn:1})).state,'blocked');
  const result=await f.send({operation:'result',turn:1});
  assert.equal(result.result.error,'bridge_storage_schema_unavailable');
  assert.equal(result.result.phase,'assist_history_read');
  assert.doesNotMatch(JSON.stringify(result),/private|session-key/);
  assert.equal(f.counts().modelCalls,1);
 }finally{f.close()}
});
