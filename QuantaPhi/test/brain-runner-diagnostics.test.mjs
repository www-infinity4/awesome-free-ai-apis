import test from 'node:test';
import assert from 'node:assert/strict';
import {readBrainRunnerResponse} from '../scripts/brain-runner-response.mjs';

const codes=[
 'runner_queue_scope_invalid',
 'runner_queue_page_invalid',
 'runner_queue_cursor_invalid'
];

for(const code of codes){
 test('Preserve '+code,async()=>{
  await assert.rejects(
   readBrainRunnerResponse(Response.json({
    ok:false,error:code,
    detail:'private-marker'
   },{status:503}),'claim'),
   error=>{
    assert.equal(error.message,code);
    assert.equal(error.runnerFailure.httpStatus,503);
    assert.equal(error.runnerFailure.operation,'claim');
    assert.ok(!String(error).includes('private-marker'));
    return true;
   }
  );
 });
}

test('Reject unapproved error details',async()=>{
 await assert.rejects(
  readBrainRunnerResponse(Response.json({
   ok:false,error:'private-marker'
  },{status:503}),'claim'),
  error=>{
   assert.equal(error.message,'runner_claim_http_503');
   return true;
  }
 );
});
