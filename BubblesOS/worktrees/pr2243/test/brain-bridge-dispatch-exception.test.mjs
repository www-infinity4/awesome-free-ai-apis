import test from 'node:test';
import assert from 'node:assert/strict';
import {submitApprovedBridgeWork} from
 '../workers/infinity-brain-clock/runner-request.mjs';

async function invoke(startRequested,dispatch){
 let calls=0;
 const result=await submitApprovedBridgeWork({
  request:new Request('https://example.invalid'),
  claims:{run_id:'123'},
  body:{
   repository:'www-infinity4/QuantaPhi',
   request:'Repair assigned source'
  },
  fetcher:async()=>Response.json({
   ok:true,jobId:'chatgpt_runner_123'
  }),
  submit:async input=>({
   result:{
    ok:true,startRequested,
    deduplicated:!startRequested,
    ticket:{
     id:'ticket-test',
     repository:input.repository,
     request:input.request,
     status:'ready'
    }
   }
  }),
  dispatch:async id=>{
   calls++;
   return dispatch(id);
  }
 });
 return {result:result.result,calls};
}

test('dispatch exception is explicitly unverified',async()=>{
 const {result,calls}=await invoke(true,async()=>{
  throw Error('private diagnostic fixture');
 });
 assert.equal(calls,1);
 assert.deepEqual(result.execution,{
  status:'runner_dispatch_unverified',
  reason:'dispatch_exception'
 });
 assert.equal(result.completed,false);
 assert.equal(result.productionVerified,false);
 assert.ok(!JSON.stringify(result).includes(
  'private diagnostic fixture'
 ));
});

test('deduplicated submission never redispatches',async()=>{
 const {result,calls}=await invoke(false,async()=>{
  throw Error('must not execute');
 });
 assert.equal(calls,0);
 assert.equal(result.deduplicated,true);
 assert.equal(result.execution.status,'scheduled_fallback');
});

test('legitimate dispatch receipt is preserved',async()=>{
 const {result,calls}=await invoke(true,async()=>({
  status:'queued_for_runner',
  reason:'dispatch_accepted_execution_unverified'
 }));
 assert.equal(calls,1);
 assert.equal(result.execution.status,'queued_for_runner');
 assert.equal(result.completed,false);
});

test('admission blocker is preserved',async()=>{
 const {result}=await invoke(true,async()=>({
  status:'job_not_dispatchable',
  reason:'dependency_pending'
 }));
 assert.deepEqual(result.execution,{
  status:'job_not_dispatchable',
  reason:'dependency_pending'
 });
});

test('ordinary fallback remains unchanged',async()=>{
 const {result}=await invoke(true,async()=>({
  status:'scheduled_fallback'
 }));
 assert.equal(result.execution.status,'scheduled_fallback');
});
