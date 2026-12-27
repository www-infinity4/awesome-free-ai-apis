import test from 'node:test';
import assert from 'node:assert/strict';
import {readFileSync} from 'node:fs';
import {runInNewContext} from 'node:vm';

const source=readFileSync(new URL(
 '../workers/infinity-brain-clock/worker.js',
 import.meta.url
),'utf8');

const start=source.indexOf('const diagnostic=[');
assert.ok(start>=0);

const end=source.indexOf(
 "console.warn('brain_claim_operation_unavailable',diagnostic);",
 start
);
assert.ok(end>start);

const block=source.slice(start,end);

function classify(error){
 return runInNewContext(
  block+'\ndiagnostic;',
  {error},
  {timeout:1000}
 );
}

for(const code of [
 'runner_queue_scope_invalid',
 'runner_queue_page_invalid',
 'runner_queue_cursor_invalid',
 'runner_queue_graph_unavailable'
]){
 test('Preserve '+code,()=>{
  assert.equal(classify(Error(code)),code);
 });
}

for(const value of [
 Error('private-marker'),
 Error('runner_queue_scope_invalid private'),
 null,
 undefined
]){
 test('Sanitize unknown exception',()=>{
  assert.equal(classify(value),
   'runner_operation_unavailable');
 });
}
