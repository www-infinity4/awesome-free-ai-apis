import test from 'node:test'; import assert from 'node:assert';
import {createStarQuestScene} from '../starquest-babylon-adapter.mjs';
test('offline queues',()=>{const s=createStarQuestScene();s.enqueue({id:'a'});assert.deepEqual(s.pending(),['a'])});
test('not enabled plain reason',async()=>{const s=createStarQuestScene();s.enqueue({id:'a'});assert.equal((await s.renderNext()).reason,'babylon not enabled')});
test('renders with engine',async()=>{const s=createStarQuestScene({engine:{render:async x=>x.id}});s.enqueue({id:'a'});assert.equal((await s.renderNext()).ok,true)});
test('id required',()=>{assert.throws(()=>createStarQuestScene().enqueue({}))});
test('empty plain',async()=>{assert.equal((await createStarQuestScene().renderNext()).reason,'empty')});
