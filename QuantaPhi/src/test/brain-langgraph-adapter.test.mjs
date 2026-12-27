import test from 'node:test'; import assert from 'node:assert';
import {createBuilderGraph} from '../brain-langgraph-adapter.mjs';
test('offline queues',()=>{const g=createBuilderGraph();g.enqueue({id:'a'});assert.deepEqual(g.pending(),['a']);});
test('not enabled plain reason',async()=>{const g=createBuilderGraph();g.enqueue({id:'a'});assert.equal((await g.runNext()).reason,'langgraph not enabled');});
test('runs with engine',async()=>{const g=createBuilderGraph({engine:{invoke:async j=>j.id+'-done'}});g.enqueue({id:'a'});assert.equal((await g.runNext()).out,'a-done');});
test('id required',()=>assert.throws(()=>createBuilderGraph().enqueue({})));
test('empty plain',async()=>assert.equal((await createBuilderGraph().runNext()).reason,'empty'));
