import test from 'node:test';
import assert from 'node:assert/strict';
import {serverAssist} from '../workers/bubbles-cloud-browser/server-assist.mjs';
const fixture=(message,enabled=true)=>{
 let calls=0, fetches=0;
 const args={claims:{run_id:'123'},body:{operation:'assist',text:'public fixture',turn:0},now:1000,
  store:{chatgptStatus:async()=>({enabled}),status:async()=>({enabled:true})},
  db:{prepare(sql){calls++;assert.match(sql,/^INSERT OR IGNORE/);return {bind(){return {run:async()=>{throw Error(message)}}}}}},
  fetcher:async()=>{fetches++;assert.fail('no inference without verified durable insert')}};
 return {args,counts:()=>[calls,fetches]};
};
test('storage capacity refusal is explicit, bounded, and does not start execution',async()=>{
 const f=fixture('D1_ERROR: maximum account storage reached; private provider detail');
 const result=await serverAssist(f.args).catch(()=>null);
 assert.ok(result,'provider failure must return a bounded receipt');
 assert.deepEqual(result,{ok:false,error:'bridge_storage_capacity_exhausted',status:503,phase:'assist_insert'});
 assert.deepEqual(f.counts(),[1,0]);
});
test('other failed or ambiguous inserts stay transport failures with no retry',async()=>{
 const f=fixture('connection reset; private provider detail');
 const result=await serverAssist(f.args).catch(()=>null);
 assert.ok(result,'provider failure must return a bounded receipt');
 assert.deepEqual(result,{ok:false,error:'bridge_transport_unavailable',status:503,phase:'assist_insert'});
 assert.deepEqual(f.counts(),[1,0]);
});
test('revoked consent prevents all database operations',async()=>{
 const f=fixture('maximum account storage reached',false);
 assert.deepEqual(await serverAssist(f.args),{ok:false,error:'existing_five_day_approval_required',status:403});
 assert.deepEqual(f.counts(),[0,0]);
});

test('recorded D1 maximum DB size refusal is classified as storage capacity',async()=>{
 const f=fixture('D1_ERROR: Exceeded maximum DB size (code 7500); private provider detail');
 assert.deepEqual(await serverAssist(f.args),{ok:false,error:'bridge_storage_capacity_exhausted',status:503,phase:'assist_insert'});
 assert.deepEqual(f.counts(),[1,0]);
});
test('an unrelated provider code is not classified as storage capacity',async()=>{
 const f=fixture('D1_ERROR: code 7500; unknown provider failure');
 assert.deepEqual(await serverAssist(f.args),{ok:false,error:'bridge_transport_unavailable',status:503,phase:'assist_insert'});
 assert.deepEqual(f.counts(),[1,0]);
});
