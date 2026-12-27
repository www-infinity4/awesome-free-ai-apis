'use strict';
const test=require('node:test'),assert=require('node:assert/strict'),fs=require('node:fs');
const owner=fs.readFileSync('robot-brain-owner.js','utf8');
const site=fs.readFileSync('bubbles-ai.js','utf8');
const nativeCss=fs.readFileSync('bubbles-native-chat.css','utf8');
const native=fs.readFileSync('android/bubbles-overlay/app/src/main/java/org/quantaphi/bubbles/BubblesService.java','utf8');

test('native panel connects owner through normal chat, without separate pairing UI',()=>{
 assert.match(site,/consumeOwnerCodeFromChat/);
 assert.match(site,/const result=await window.QuantaBrainOwner\?\.connectWithCode\?\.\(payload\)/);
 assert.match(site,/await connectOwner\(\)/);
 assert.doesNotMatch(site,/nativeOwnerRow|nativeOwnerInput|nativeOwnerPaste|nativeOwnerButton/);
 assert.match(nativeCss,/html\.bubbles-native-overlay \.bubbles-page/);
 assert.match(native,/A pasted pairing secret is NOT a conversation/);
 assert.match(native,/oracleWindow == null \|\| !oracleWindow\.sendTyped\(text\)/);
});
test('owner code is validated server-side and saved only after verification',()=>{
 const method=owner.slice(owner.indexOf('window.QuantaBrainOwner.connectWithCode='),owner.indexOf('function form(message)'));
 assert.match(method,/const result=await verify\(code\)/);
 assert.match(method,/if\(result.state!=='verified'\)return/);
 assert.match(method,/await saveToken\(credential\)/);
 assert.match(method,/unlocked\(result.headers,credential,'key'\)/);
});
test('website-issued one-time pairing code is not spoken or inserted into memory',()=>{
 const from=site.indexOf("if(!embedded&&(/^(?:(?:please|bubbles)[\\s,:]+)*(?:pair|link|sync|connect)");
 const to=site.indexOf("const noteResult=noteCommand(spoken)",from);
 assert.ok(from>0&&to>from);
 const phrase=site.slice(from,to);
 assert.match(phrase,/pairingCode.value=result.code/);
 assert.match(phrase,/pairingCard.hidden=false/);
 assert.match(phrase,/120000/);
 assert.doesNotMatch(phrase,/resultText[^\n]*result.code/);
 assert.doesNotMatch(phrase,/messages.push\([^\n]*result.code/);
});
test('native read-aloud queues phone voice rather than browser voice',()=>{
 assert.match(site,/if\(nativeOverlay\)nativeSpeechReply=String\(text\)\.slice\(0,2200\)/);
 assert.match(site,/else speakText\(text\)/);
});
test('Omni verified-owner reply continuity overrides fabricated pairing-code requirements only',()=>{
 const vm=require('node:vm');
 const start=site.indexOf('function normalizeOwnerAssistantReply('),stop=site.indexOf('function isOwnerWorkRequest(',start);
 assert.ok(start>0&&stop>start);
 const normalize=vm.runInNewContext(site.slice(start,stop)+'\nnormalizeOwnerAssistantReply;',Object.create(null));
 const falseBlock="I'm still blocked; I need the 64-character one-time pairing code from the Bubbles app. Please paste it.";
 const corrected=normalize(falseBlock,'repair the site',true);
 assert.match(corrected,/already connected/i);
 assert.match(corrected,/do not need another pairing code/i);
 assert.doesNotMatch(corrected,/still blocked|please paste it/i);
 const normal='Owner tool is connected. No job has run yet.';
 assert.equal(normalize(normal,'report status',true),normal);
 assert.equal(normalize(falseBlock,'repair the site',false),falseBlock);
 const deviceReply='To link another phone, paste its one-time pairing code.';
 assert.equal(normalize(deviceReply,'Please pair another phone',true),deviceReply);
 assert.match(site,/const answer=normalizeOwnerAssistantReply\(rawAnswer,request,ownerReady&&Boolean\(ownerHeaders\?\.Authorization\)\)/);
 assert.ok(site.indexOf('if(workEvidence){')<site.indexOf('const rawAnswer=extract(json)'), 'authoritative work receipts return first');
});

test('current readiness greeting takes precedence over old APK history and model selection',async()=>{
 const vm=require('node:vm');
 const helpers=site.slice(site.indexOf('function readinessGreeting'),site.indexOf('async function sendMessage'));
 const start=site.indexOf(' if(!pendingImage&&!pendingImages.length&&(readinessGreeting');
 const end=site.indexOf(' if(/^complete me ai',start);
 assert.ok(start>0&&end>start&&end<site.indexOf("if(!embedded&&modelChoice.value==='claude')"));
 for(const mode of ['native','web','expired','offline','embedded']){
  const calls=[], shown=[];
  const context=vm.createContext({
   messages:[{role:'user',text:'link my APK'}],pendingImages:[],pendingImage:null,
   activeThread:'a',status:{},embedded:mode==='embedded',nativeOverlay:mode==='native',
   nativeSpeechPending:mode==='native',nativeSpeechReply:'',config:{voice:false},
   clearSentComposer(){},persistChat(){},display(text,who){if(who==='ai')shown.push(text)},
   verifiedOwnerHeaders:async()=>{if(mode==='expired')throw Error('expired');return {Authorization:'fixture'}},
   BRAIN:'https://fixture.invalid',bubblesFetch:async url=>{
    calls.push(url);if(mode==='offline')throw Error('failed');
    return {ok:true,json:async()=>({ok:true,tickets:[{title:'private'}]})};
   }
  });
  vm.runInContext(helpers,context);
  assert.equal(context.readinessGreeting('Are you ready to go and deploy?'),false);
  assert.equal(context.readinessGreeting('link my APK'),false);
  for(const phrase of ['Bubbles, are you ready to go?','bubbles are you ready to go?','Are you ready?']){
   context.spoken=phrase;
   await vm.runInContext('(async()=>{'+site.slice(start,end)+'})()',context);
  }
  for(const phrase of ['hi','Hello, Bubbles!','Bubbles, hey','Good evening']){
   context.spoken=phrase;
   await vm.runInContext('(async()=>{'+site.slice(start,end)+'})()',context);
   assert.equal(shown.at(-1),'Hi! What are we working on?');
  }
  for(const phrase of ['hello, fix my site','hey Bubbles check owner access','hi there, deploy','hi https://example.org']){
   assert.equal(context.simpleGreeting(phrase),false);
  }
  assert.equal(shown.length,7);
  assert.equal(calls.length,['embedded','expired'].includes(mode)?0:3);
  assert.ok(calls.every(url=>url.endsWith('/work/tickets/list')));
  assert.equal(shown[0].includes('I can read'),['web','native'].includes(mode));
  assert.doesNotMatch(shown.join(' '),/APK|private|pairing/i);
  if(mode==='native')assert.equal(context.nativeSpeechReply,shown[0]);
 }
});
