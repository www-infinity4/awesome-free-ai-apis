// A server-signed entitlement contains hashes and account binding, never prompts or credentials.
const allowed=new Set(['web.search','web.read_page','weather.current','news.headlines','github.read_file','github.read_repository']);
const encode=new TextEncoder(),hex=bytes=>[...new Uint8Array(bytes)].map(x=>x.toString(16).padStart(2,'0')).join('');
const hash=async text=>hex(await crypto.subtle.digest('SHA-256',encode.encode(text)));
const keys=['version','source','asset','receiptId','recipientHash','requestId','tool','criteriaHash','evidenceHash'];
function normalized(input){
 if(input?.version!==1||input.source!=='bubbles_customer_tool_v1'||input.asset!=='BUBBLE_BIT'||!/^bb_[a-f0-9]{64}$/.test(input.receiptId||'')||
    !/^[a-f0-9]{64}$/.test(input.recipientHash||'')||!/^[a-f0-9-]{36}$/i.test(input.requestId||'')||!allowed.has(input.tool)||
    !/^[a-f0-9]{64}$/.test(input.criteriaHash||'')||!/^[a-f0-9]{64}$/.test(input.evidenceHash||'')||Object.keys(input).length!==keys.length)throw Error('invalid_participation_voucher');
 return Object.fromEntries(keys.map(key=>[key,input[key]]));
}
async function signingKey(secret,usage){
 if(typeof secret!=='string'||encode.encode(secret).length<32)throw Error('participation_credit_unavailable');
 return crypto.subtle.importKey('raw',encode.encode(secret),{name:'HMAC',hash:'SHA-256'},false,[usage]);
}
export async function issueParticipationVoucher(env,body,result){
 if(env.BUBBLE_BITS_ENABLED!=='1'||!env.CUSTOMER_BIT_SECRET||!allowed.has(result?.receipt?.tool)||result.receipt.status!=='complete'||result.ok!==true||
    !/^[a-f0-9-]{36}$/i.test(body?.requestId||'')||typeof body.request!=='string'||!body.request.trim()||body.request.length>6000||!/^sq_[A-Za-z0-9_-]{32,180}$/.test(body.walletToken||''))return null;
 if(['web.search','news.headlines'].includes(result.receipt.tool)&&!result.sources?.length)return null;
 const recipientHash=await hash(body.walletToken),tool=result.receipt.tool;
 const packet=normalized({version:1,source:'bubbles_customer_tool_v1',asset:'BUBBLE_BIT',
  receiptId:'bb_'+await hash(JSON.stringify(['customer-tool-v1',recipientHash,body.requestId,tool])),recipientHash,requestId:body.requestId,tool,
  criteriaHash:await hash(body.request.trim()),evidenceHash:await hash(JSON.stringify(result.receipt))});
 const key=await signingKey(env.CUSTOMER_BIT_SECRET,'sign');
 return {packet,signature:hex(await crypto.subtle.sign('HMAC',key,encode.encode(JSON.stringify(packet))))};
}
export async function verifyParticipationVoucher(env,voucher){
 const packet=normalized(voucher?.packet);
 if(!/^[a-f0-9]{64}$/.test(voucher?.signature||''))throw Error('participation_voucher_rejected');
 const key=await signingKey(env.CUSTOMER_BIT_SECRET,'verify'),signature=Uint8Array.from(voucher.signature.match(/../g),x=>parseInt(x,16));
 if(!await crypto.subtle.verify('HMAC',key,signature,encode.encode(JSON.stringify(packet))))throw Error('participation_voucher_rejected');
 return packet;
}
