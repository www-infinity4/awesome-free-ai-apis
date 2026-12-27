// Reusable signed conversation transport. Executes public Bubbles tools on the
// server; never impersonates an owner wallet or accesses phone/private history.
import {bridgeFailure,bridgePhase} from './transport-diagnostics.mjs';
const GATEWAY='https://bubbles-tools.marvaseater.workers.dev/v1/assist';
const denied=(error,status)=>({ok:false,error,status});
async function approved(store){return (await store.chatgptStatus()).enabled&&(await store.status()).enabled;}
export async function serverAssist({claims,body,db,store,fetcher=fetch,now=Date.now()}){
 if(!await bridgePhase('consent',()=>approved(store)))return denied('existing_five_day_approval_required',403);
 if(!body||Object.keys(body).some(k=>!['operation','text','turn'].includes(k))||!['assist','result'].includes(body.operation))return denied('invalid_assist_request',400);
 const turn=body.turn??0;
 if(!Number.isInteger(turn)||turn<0||turn>9)return denied('invalid_assist_turn',400);
 const id='chatgpt_assist_'+claims.run_id+'_'+turn;
 if(body.operation==='result'){
  const row=await bridgePhase('assist_result_read',()=>db.prepare('SELECT status,result,expires_ms FROM bubbles_chatgpt_bridge WHERE id=?').bind(id).first());
  if(!row)return {ok:true,jobId:id,state:'missing'};
  // The verified identity fixes the run; no arbitrary ID or archive selector.
  if(row.expires_ms<=now)return denied('assist_result_expired',410);
  let result;try{result=JSON.parse(row.result||'null')}catch{}
  return {ok:true,jobId:id,state:row.status,...(result?{result}:{})};
 }
 if(typeof body.text!=='string'||!body.text.trim()||body.text.length>1800)return denied('invalid_assist_message',400);
 const text=body.text.trim(),payload=JSON.stringify({text});
 // A separate action and non-queued state prevent browser consumers from
 // claiming this server-owned operation. A retry cannot duplicate execution.
 try {
 await db.prepare("INSERT OR IGNORE INTO bubbles_chatgpt_bridge(id,action,payload,status,created_ms,updated_ms,expires_ms) VALUES(?,'server_assist',?,'server_pending',?,?,?)").bind(id,payload,now,now,now+240000).run();
 } catch(error) {
  // No executor starts without the original durable insert. Never expose raw
  // provider messages or retry an ambiguous write under another identity.
  return bridgeFailure(error,'assist_insert');
 }
 const row=await bridgePhase('assist_read',()=>db.prepare('SELECT payload,status,expires_ms FROM bubbles_chatgpt_bridge WHERE id=?').bind(id).first());
 if(!row)return denied('assist_not_stored',503);
 if(row.payload!==payload)return denied('assist_turn_conflict',409);
 if(row.expires_ms<=now)return denied('assist_result_expired',410);
 if(row.status==='server_pending')await bridgePhase('assist_execution',()=>executeServerAssist({id,db,store,fetcher,now}));
 const latest=await bridgePhase('assist_read',()=>db.prepare('SELECT status FROM bubbles_chatgpt_bridge WHERE id=?').bind(id).first());
 return {ok:true,jobId:id,state:latest?.status||row.status,expiresAt:row.expires_ms,execution:'server',ownerToolsVerified:false};
}

// The signed test route has ten turns but no private chat archive. Reuse only
// already-completed turns from the SAME verified GitHub run, while both grants
// remain active. Previous model text is conversation context, never authority
// to claim that a tool or owner-page action has just executed.
export async function precedingSignedTurns({id,db,now=Date.now()}){
 const match=/^chatgpt_assist_(\d{1,24})_([0-9])$/.exec(id);
 if(!match)return '';
 const transcript=[];
 for(let turn=Math.max(0,Number(match[2])-2);turn<Number(match[2]);turn++){
  const previousId='chatgpt_assist_'+match[1]+'_'+turn;
  const row=await db.prepare('SELECT payload,status,result,expires_ms FROM bubbles_chatgpt_bridge WHERE id=?').bind(previousId).first();
  if(row?.status!=='complete'||!Number.isFinite(row.expires_ms)||row.expires_ms<=now)continue;
  let prompt,answer;
  try{prompt=JSON.parse(row.payload||'{}')?.text;answer=JSON.parse(row.result||'{}');}catch{continue}
  if(typeof prompt!=='string'||answer?.ok!==true||typeof answer.output!=='string'||!answer.output.trim())continue;
  const safe=value=>String(value).replace(/[\x00-\x1f\x7f]/g,' ').trim();
  transcript.push('Earlier question: '+safe(prompt).slice(0,450)+'\nEarlier Bubbles answer ('+
   'tool '+String(answer.receipt?.status||'unverified').slice(0,30)+', answer '+String(answer.answerStatus||'unverified').slice(0,30)+'): '+safe(answer.output).slice(0,1150));
 }
 // Pass only this run's fixed browser-check receipt to the conversational
 // agent. Never pass browser bearer URLs, cookies, session IDs or owner pages.
 const browser=await db.prepare('SELECT status,result,expires_ms FROM bubbles_chatgpt_bridge WHERE id=?').bind('chatgpt_browser_'+match[1]).first();
 if(browser?.status==='complete'&&Number.isFinite(browser.expires_ms)&&browser.expires_ms>now){
  let observed;try{observed=JSON.parse(browser.result||'null')}catch{}
  if(observed?.ok===true&&observed.receipt?.tool==='browser.click_check'&&observed.receipt?.status==='complete'&&observed.receipt?.clickObserved===true)
   transcript.push('Verified same-run Bubbles browser receipt: '+JSON.stringify({tool:'browser.click_check',status:'complete',control:'Run browser check',before:String(observed.before||'').slice(0,100),after:String(observed.after||'').slice(0,100),sessionClosed:observed.receipt.sessionClosed===true,cleanupConfirmed:observed.receipt.sessionClosed===true,ownerPageVerified:false})+' Receipt meanings: sessionClosed=true confirms cleanup of this disposable test browser. ownerPageVerified=false means an owner page was not tested; it does not indicate failed cleanup. Describe these independently.');
 }
 if(!transcript.length)return '';
 return 'Relevant recent conversation (verified same-run history, not new tool calls or authorization):\n'+transcript.join('\n')+
  '\nAnswer the CURRENT user question using relevant context. Do not claim a prior result proves a current button tap or new tool action.\n';
}
// Only the signed PUBLIC conversation is retryable. It exposes registered
// READS and chat, never owner work, card clicks, wallet writes or shell tools.
// Reuse the exact payload when a transport resets, with a strict shared deadline.
export async function fetchPublicAssistantWithRetry(fetcher,url,options,{now=Date.now,pause=ms=>new Promise(resolve=>setTimeout(resolve,ms)),deadlineMs=88000}={}){
 const started=now();let last;
 for(let attempt=0;attempt<2;attempt++){
  const remaining=deadlineMs-(now()-started);
  if(remaining<1000)break;
  try{
   const response=await fetcher(url,{...options,signal:AbortSignal.timeout(Math.min(attempt===0?70000:20000,remaining))});
   // Never retry unauthorized requests or malformed inputs. Only transient
   // upstream failures qualify, and a successful response is never repeated.
   if(![502,503,504].includes(response.status)||attempt===1)return response;
   last=Error('gateway_http_'+response.status);
  }catch(error){
   last=error;
   if(attempt===1)break;
  }
  if(deadlineMs-(now()-started)<2500)break;
  await pause(150);
 }
 throw last||Error('public_assist_deadline');
}

// Executes while the authenticated server client holds its request open.
// The public tool itself verifies the source. Carry a *bounded, origin-locked*
// citation across signed transport instead of silently discarding it.
export function publicGithubSourceReceipt(data){
 if(data?.receipt?.status!=='complete'||data?.receipt?.sourceReadVerified!==true||
    !['github.read_file','github.read_repository'].includes(data.receipt?.tool))return null;
 const raw=String(data.sourceUrl||data.receipt?.sourceUrl||'');
 let url;try{url=new URL(raw)}catch{return null}
 if(url.protocol!=='https:'||url.hostname!=='github.com'||url.username||url.password||
    url.search||url.hash||url.port)return null;
 if(!/^\/[a-z0-9_.-]{1,39}\/[a-z0-9_.-]{1,100}\/blob\/[a-z0-9_.-]{1,100}\/[a-z0-9_./-]{1,300}$/i.test(url.pathname)||
    url.pathname.includes('..'))return null;
 return url.href;
}
// Signed public results reveal only registered read-tool names and statuses,
// never model arguments, owner context, queries, messages or raw source output.
export function signedReadStepReceipts(receipt){
 if(receipt?.tool!=='agent.read_sequence'||!Array.isArray(receipt.steps))return [];
 const allowed=new Set(['weather.current','news.headlines','web.search','web.read_page',
  'github.read_repository','github.read_file','github.read_commit','organic.memory_benchmark','resonance.calculate']);
 const statusAllowed=new Set(['complete','partial','failed','blocked','needs_input','invalid_input','unverified']);
 return receipt.steps.slice(0,4).filter(s=>allowed.has(s?.tool)).map(s=>({
  tool:s.tool,status:statusAllowed.has(s.status)?s.status:'unverified'
 }));
}
async function gatewayProviderLimit(response){
 const data=await response.json().catch(()=>null);
 const receipt=data?.receipt;
 if(data?.ok!==false||receipt?.status!=='failed'||receipt.provider!=='cloudflare-workers-ai')return {};
 if(data.error==='ai_daily_limit'&&receipt.reason==='ai_capacity_unavailable')return {providerLimit:data.error};
 if(data.error!=='ai_rate_limited'||receipt.reason!=='provider_rate_limited')return {};
 const seconds=data.retryAfterSeconds;
 return {providerLimit:data.error,
  ...(Number.isSafeInteger(seconds)&&seconds>=0&&seconds<=604800?{retryAfterSeconds:seconds}:{})};
}
export async function executeServerAssist({id,db,store,fetcher=fetch,now=Date.now()}){
 const row=await db.prepare("SELECT payload,status,expires_ms FROM bubbles_chatgpt_bridge WHERE id=? AND action='server_assist'").bind(id).first();
 if(!row||['complete','blocked'].includes(row.status))return;
 // A concurrent signed retry can have seen server_pending before the
 // first executor claimed it. "working" is evidence of an active claim, not
 // proof of a crash; never cancel the valid first response from here.
 if(row.status==='working')return;
 if(row.expires_ms<=now){
  await db.prepare("UPDATE bubbles_chatgpt_bridge SET status=?,result=?,updated_ms=? WHERE id=? AND action='server_assist' AND status='server_pending'")
   .bind('blocked',JSON.stringify({ok:false,error:'assist_result_expired'}),now,id).run();
  return;
 }
 const claimed=await bridgePhase('assist_claim',()=>db.prepare("UPDATE bubbles_chatgpt_bridge SET status='working' WHERE id=? AND action='server_assist' AND status='server_pending'").bind(id).run());
 if(claimed.meta?.changes!==1)return;
 const {text}=JSON.parse(row.payload);
   let result={ok:false,error:'bubbles_server_unavailable'},state='blocked',phase='consent',gatewayStatus=0;
   let providerLimit={};
   try{
    if(!await approved(store))throw Error('consent_revoked');
    phase='assist_history_read';
    const history=await bridgePhase('assist_history_read',()=>precedingSignedTurns({id,db,now}));
    const input=history?history+'Current user question: '+text:text;
    phase='gateway_fetch';
    const response=await fetchPublicAssistantWithRetry(fetcher,GATEWAY,{method:'POST',headers:{Origin:'https://quantaphi.org','Content-Type':'application/json'},
      body:JSON.stringify({request:text,input,mcp:true}),redirect:'manual'});
    gatewayStatus=response.status;
    if(!response.ok){
     if(gatewayStatus===429)providerLimit=await gatewayProviderLimit(response);
     throw Error('gateway_http_'+gatewayStatus);
    }
    phase='gateway_json';
    const data=await response.json();
    phase='response_validation';
    if(!await approved(store))throw Error('consent_revoked');
    const output=String(data.output||data.output_text||'').trim();
    if(data.ok!==true||!output||!data.receipt)throw Error('no_verified_bubbles_response');
    const verifiedGithubSource=publicGithubSourceReceipt(data);
    const toolSources=(Array.isArray(data.sources)?data.sources:[]).slice(0,8).map(s=>({title:String(s.title||'').slice(0,200),url:String(s.url||'').slice(0,1500)}));
    if(verifiedGithubSource&&!toolSources.some(s=>s.url===verifiedGithubSource))
     toolSources.push({title:'Verified public GitHub file',url:verifiedGithubSource});
    // The signed request transport can finish even if its actual tool failed.
    // Keep that transport state separate from result.ok, which the acceptance
    // runner uses to credit completed GPT work. Never erase a useful failure
    // explanation, the actual receipt, or the available public sources.
    const toolStatuses=new Set(['complete','partial','failed','blocked','needs_input','invalid_input','unverified']);
    const receiptStatus=toolStatuses.has(data.receipt.status)?data.receipt.status:'unverified';
    const answerStatus=['complete','partial','failed','blocked','needs_input'].includes(data.answerStatus)?data.answerStatus:'unverified';
    const outcome=receiptStatus!=='complete'?'tool_'+receiptStatus:
     answerStatus==='partial'?'answer_partial':
     ['failed','blocked','needs_input'].includes(answerStatus)?'answer_'+answerStatus:'complete';
    result={ok:outcome==='complete',outcome,output:output.slice(0,8000),answerStatus,analysisVerified:data.analysisVerified===true,
     receipt:{tool:String(data.receipt.tool||'conversation').slice(0,100),status:receiptStatus,
      sourceReadVerified:data.receipt.sourceReadVerified===true,repositoryActionsVerified:false,
      ...(data.receipt.tool==='agent.read_sequence'?{steps:signedReadStepReceipts(data.receipt),...(['invalid_read_plan','planner_timeout','planner_rate_limited','planner_application_budget','planner_daily_allocation','planner_denied','planner_unavailable','empty_read_plan','invalid_step','duplicate_step','deadline','round_limit','step_limit','model_finished'].includes(data.receipt.stopReason)?{stopReason:data.receipt.stopReason}:{})}:{})},
     ...(verifiedGithubSource?{sourceUrl:verifiedGithubSource}:{}),sources:toolSources.slice(0,8),
     scope:'public_bubbles_conversation',ownerToolsVerified:false,phoneVerified:false};
    state='complete';
   }catch(error){result=error?.bridgeCode?{...bridgeFailure(error,phase),gatewayStatus}:{ok:false,error:/^(?:consent_revoked|bubbles_tools_binding_missing|no_verified_bubbles_response|gateway_http_[1-5][0-9]{2})$/.test(error.message)?error.message:'bubbles_server_unavailable',phase,gatewayStatus,...providerLimit};}
   await bridgePhase('assist_result_write',()=>db.prepare("UPDATE bubbles_chatgpt_bridge SET status=?,result=?,updated_ms=? WHERE id=? AND action='server_assist' AND status='working'").bind(state,JSON.stringify(result),Date.now(),id).run());
}
