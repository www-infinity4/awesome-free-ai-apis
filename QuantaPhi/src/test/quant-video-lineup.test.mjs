import test from 'node:test';import assert from 'node:assert/strict';
import {createQuantProfile,recordSignal,rankVideos,adjustQueue} from '../quant-video-lineup.mjs';
const lib=[
 {id:'food1',tags:['food','travel']},{id:'sci1',tags:['science','discovery']},
 {id:'comic1',tags:['comics','entertainment']},{id:'food2',tags:['food']},
 {id:'sci2',tags:['science']},{id:'new1',tags:['music'],isNew:true}];
const ids=a=>a.map(v=>v.id);
test('no consent: shared order unchanged, nothing learned',()=>{
 const p=createQuantProfile({userId:'a'});
 const p2=recordSignal(p,{type:'watch',video:lib[0]});
 assert.deepEqual(ids(rankVideos(lib,p2)),ids(lib));assert.deepEqual(p2.weights,{});});
test('same library, different users, different lineups (isolation)',()=>{
 let a=createQuantProfile({userId:'a',consent:true});
 a=recordSignal(a,{type:'star',video:lib[0]});
 let b=createQuantProfile({userId:'b',consent:true});
 b=recordSignal(b,{type:'star',video:lib[1]});
 assert.equal(rankVideos(lib,a,{discoveryEvery:0})[0].id,'food1');
 assert.equal(rankVideos(lib,b,{discoveryEvery:0})[0].id,'sci1');
 assert.deepEqual(Object.keys(a.weights).sort(),['food','travel']);});
test('repeated skips move a category backward',()=>{
 let p=createQuantProfile({userId:'a',consent:true});
 for(let i=0;i<3;i++)p=recordSignal(p,{type:'skip',video:lib[2]});
 const r=ids(rankVideos(lib,p,{discoveryEvery:0}));
 assert.ok(r.indexOf('comic1')>r.indexOf('food1'));});
test('unwanted removes video and its tags from recommendations',()=>{
 let p=createQuantProfile({userId:'a',consent:true});
 p=recordSignal(p,{type:'unwanted',video:lib[0]});
 const r=ids(rankVideos(lib,p,{discoveryEvery:0}));
 assert.ok(!r.includes('food1')&&!r.includes('food2'));});
test('discovery slot brings unseen content forward, no duplicates',()=>{
 let p=createQuantProfile({userId:'a',consent:true});
 p=recordSignal(p,{type:'follow',video:lib[0]});
 const r=rankVideos(lib,p,{discoveryEvery:3});
 assert.equal(new Set(ids(r)).size,lib.length);
 assert.ok(!p.seenIds.includes(r[2].id)||r[2].isNew);});
test('queue adjusts without interrupting current video',()=>{
 let p=createQuantProfile({userId:'a',consent:true});
 p=recordSignal(p,{type:'collect',video:lib[1]});
 const q=adjustQueue(lib,'comic1',p,{discoveryEvery:0});
 assert.equal(q[0].id,'comic1');assert.equal(q[1].id,'sci1');});
test('recordSignal does not mutate the old profile',()=>{
 const p=createQuantProfile({userId:'a',consent:true});
 recordSignal(p,{type:'watch',video:lib[0]});
 assert.deepEqual(p.weights,{});assert.deepEqual(p.seenIds,[]);});
