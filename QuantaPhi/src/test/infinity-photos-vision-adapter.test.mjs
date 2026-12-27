import test from "node:test"; import assert from "node:assert/strict";
import {createVisionAdapter} from "../infinity-photos-vision-adapter.mjs";
test("offline queues",async()=>{const a=createVisionAdapter();assert.equal(a.status().offline,true);const r=await a.label({id:"1"});assert.equal(r.queued,true);});
test("label with clip",async()=>{const a=createVisionAdapter({clip:async()=>["cat"]});const r=await a.label({id:"1"});assert.deepEqual(r.labels,["cat"]);assert.equal(r.private,true);});
test("segment with sam",async()=>{const a=createVisionAdapter({sam:async()=>[{}]});const r=await a.segment({id:"1"});assert.equal(r.masks.length,1);});
test("id required",async()=>{const a=createVisionAdapter();assert.equal((await a.label({})).ok,false);});
test("drain",async()=>{const a=createVisionAdapter();await a.label({id:"1"});assert.equal(a.drain().length,1);assert.equal(a.status().queued,0);});
