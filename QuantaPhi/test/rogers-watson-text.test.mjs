import test from "node:test";
import assert from "node:assert/strict";
import {readFileSync} from "node:fs";
import rogersNodeSource from './rogers-node-source.cjs';
const source=rogersNodeSource(readFileSync(new URL('../workers/infinity-rogers/worker.js',import.meta.url),'utf8'));
const {default:worker,BubblesText}=await import("data:text/javascript;base64,"+Buffer.from(source).toString("base64"));
const model="@cf/meta/llama-3.1-8b-instruct-fast";
const request=(path="/v1/chat",origin="https://quantaphi.org",input="hello")=>new Request("https://infinity-rogers.marvaseater.workers.dev"+path,{method:"POST",headers:{Origin:origin,"Content-Type":"application/json"},body:JSON.stringify({input,userId:"synthetic",context:{application:"QuantaPhi"}})});
const env=(extra={})=>({AI:{run:async()=>({response:"original response"})},...extra});
const watson={WATSON_TEXT_PROVIDER:"watson",WATSON_READER_KEY:"a".repeat(64)};
test("disabled by default; existing public text contract remains",async()=>{const r=await worker.fetch(request(),env());assert.equal(r.status,200);const j=await r.json();assert.equal(j.output,"original response");assert.equal(j.inferenceAccount,"original");});
test("Watson text only, fixed URL, actual response proof, no fallback",async()=>{const before=globalThis.fetch;let calls=0;globalThis.fetch=async(url,opt)=>{calls++;assert.equal(url,"https://watson-intelligence.watsonkris611.workers.dev/v1/infer");assert.equal(opt.redirect,"error");assert.equal(opt.headers.Authorization,"Bearer "+watson.WATSON_READER_KEY);const b=JSON.parse(opt.body);assert.equal(b.model,model);assert.equal(b.options.messages.length,2);return Response.json({ok:true,provider:"watson",model,result:{response:"watson response"}})};try{for(const path of ["/v1/chat","/v1/reason"]){const r=await worker.fetch(request(path),env({...watson,AI:{run:async()=>{throw Error("unexpected fallback")}}}));assert.equal(r.status,200);const j=await r.json();assert.equal(j.inferenceAccount,"watson");assert.equal(j.output,"watson response");}assert.equal(calls,2);}finally{globalThis.fetch=before;}});
test("quota never falls back, preserves 429",async()=>{const before=globalThis.fetch;let calls=0;globalThis.fetch=async()=>{calls++;return Response.json({ok:false},{status:429})};try{const r=await worker.fetch(request(),env({...watson,AI:{run:async()=>{throw Error("fallback")}}}));assert.equal(r.status,429);assert.equal(calls,1);}finally{globalThis.fetch=before;}});
test("missing key and unapproved origin never invoke provider",async()=>{const before=globalThis.fetch;globalThis.fetch=async()=>{throw Error("network forbidden")};try{assert.equal((await worker.fetch(request(),env({WATSON_TEXT_PROVIDER:"watson"}))).status,502);assert.equal((await worker.fetch(request("/v1/chat","https://unapproved.example"),env(watson))).status,403);}finally{globalThis.fetch=before;}});
test("book native and health paths stay local",async()=>{const before=globalThis.fetch;globalThis.fetch=async()=>{throw Error("network forbidden")};try{const req=new Request("https://infinity-rogers.marvaseater.workers.dev/v1/book/generate",{method:"POST",headers:{Origin:"https://quantaphi.org","Content-Type":"application/json"},body:JSON.stringify({input:"test",context:{task:"infinite-book-scout"}})});const r=await worker.fetch(req,env(watson));assert.equal(r.status,200);assert.equal((await r.json()).output,"original response");assert.equal((await worker.fetch(new Request("https://infinity-rogers.marvaseater.workers.dev/health"),env(watson))).status,200);}finally{globalThis.fetch=before;}});

test('public chat RPC uses the capped reader with its original message roles and reports throttles',async()=>{
 const original=globalThis.fetch;
 const chat=new BubblesText(watson);
 const chatModel='@cf/openai/gpt-oss-20b';
 const options={messages:[{role:'system',content:'Answer briefly'},{role:'user',content:'Hello'}],max_tokens:650};
 let calls=0;
 globalThis.fetch=async(url,init)=>{
  calls++;
  assert.equal(init.headers.Authorization,'Bearer '+watson.WATSON_READER_KEY);
  assert.deepEqual(JSON.parse(init.body),{model:chatModel,options});
  if(calls===2)return new Response('busy',{status:429});
  return Response.json({ok:true,provider:'watson',model:chatModel,result:{response:'Hello'}});
 };
 try{
  assert.deepEqual(await chat.infer(chatModel,options),{status:200,result:{response:'Hello'}});
  assert.deepEqual(await chat.infer(chatModel,options),{status:429});
  assert.equal((await chat.infer('unsupported',options)).status,400);
  assert.equal((await new BubblesText({}).infer(chatModel,options)).status,503);
  assert.equal(calls,2);
 }finally{globalThis.fetch=original;}
});

test('public broker preserves only the budget reason and retry header',async()=>{
 const original=globalThis.fetch;
 let calls=0;
 globalThis.fetch=async()=>{
  calls++;
  return Response.json({ok:false,error:'budget_unavailable',private:'must not propagate'},
   {status:429,headers:{'Retry-After':'37'}});
 };
 try{
  const reply=await new BubblesText(watson).infer('@cf/openai/gpt-oss-20b',
   {messages:[{role:'user',content:'Hello'}],max_tokens:650});
  assert.deepEqual(reply,{status:429,reason:'application_budget_limited',retryAfter:'37'});
  assert.equal(calls,1);
 }finally{globalThis.fetch=original;}
});
