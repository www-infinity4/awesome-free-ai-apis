// Infinity 2026® collector cards.
// Canonical StarQuest debit, serial and receipt live in ONE IDENTITY_DB transaction.
// Quant data is an idempotent projection; it never issues or charges a card.
const PRICE = 1;
const REVEAL_DELAY_MS = 7 * 24 * 60 * 60 * 1000;
export const museumRevealReady=(firstSaleAt,now=Date.now())=>Number(firstSaleAt)>0&&now>=Number(firstSaleAt)+REVEAL_DELAY_MS;
const SERIES = Object.freeze(['StarQuest','Chiller','ShopLC','Infinity Radio']);
const ART_PREFIX = 'collector-cards/';
const json = (payload,status=200)=>({payload,status});
const clean = (v,max=200)=>String(v||'').trim().slice(0,max);
const validId = v=>/^ic_[a-f0-9-]{36}$/.test(String(v||''));
const validKey = v=>/^[a-zA-Z0-9:_-]{16,160}$/.test(String(v||''));

function artURL(request,id){return new URL('/v1/collector/art/'+id,request.url).toString();}
function receipt(row,request){
 return {receiptId:row.receipt_id,assetTokenId:row.token_id,designId:row.design_id,title:row.title,series:row.series||'StarQuest',
  serialNumber:Number(row.serial_number),goldEdition:'1/'+Number(row.serial_number),purchasePriceStarCoins:PRICE,
  assetCostBasis:{unit:'StarCoin',amount:PRICE},marketResaleValue:null,
  artUrl:artURL(request,row.design_id),purchasedAt:new Date(Number(row.created_at)).toISOString()};
}
async function getCopy(env,account,requestId){
 return env.IDENTITY_DB.prepare("SELECT c.*,d.title,s.series FROM qp_collector_copies c JOIN qp_collector_designs d ON d.design_id=c.design_id LEFT JOIN qp_collector_series s ON s.design_id=d.design_id WHERE c.account_id=? AND c.request_id=? LIMIT 1").bind(account,requestId).first();
}
async function quantProjection(env,wallet,row,request){
 try{
  const db=env.DB;
  const payload=receipt(row,request);
  await db.prepare('INSERT OR IGNORE INTO quant_collector_receipts(token_id,wallet_id,design_id,serial_number,receipt_json,created_at) VALUES(?,?,?,?,?,?)')
   .bind(row.token_id,wallet,row.design_id,row.serial_number,JSON.stringify(payload),row.created_at).run();
  return true;
 }catch(error){console.warn('Collector Quant projection deferred',error);return false;}
}
function checkImageData(image){
 const match=/^data:(image\/(?:png|jpeg|webp));base64,([A-Za-z0-9+/=]+)$/.exec(String(image||''));
 if(!match||match[2].length>11200000)throw Object.assign(new Error('invalid_card_artwork'),{status:400});
 const bytes=Uint8Array.from(atob(match[2]),c=>c.charCodeAt(0));
 if(bytes.length<1024||bytes.length>8000000)throw Object.assign(new Error('card_artwork_size'),{status:413});
 const mime=match[1],isPng=bytes[0]===137&&bytes[1]===80&&bytes[2]===78&&bytes[3]===71;
 const isJpeg=bytes[0]===255&&bytes[1]===216&&bytes[2]===255;
 const isWebp=String.fromCharCode(...bytes.slice(0,4))==='RIFF'&&String.fromCharCode(...bytes.slice(8,12))==='WEBP';
 if(!(mime==='image/png'&&isPng||mime==='image/jpeg'&&isJpeg||mime==='image/webp'&&isWebp))throw Object.assign(new Error('invalid_image_signature'),{status:400});
 return {bytes,mime};
}
// The public museum never leaks unexposed artwork or unreleased sales totals.
// A buyer can explicitly preview the artwork through an authenticated offer,
// before paying. Owners always see receipts for their own copies.
export async function listCollectorMuseum(env,request){
 const rows=await env.IDENTITY_DB.prepare(
  "SELECT d.design_id,d.title,d.created_at,s.series,COUNT(c.token_id) AS sold,MIN(c.created_at) AS first_sold " +
  "FROM qp_collector_designs d LEFT JOIN qp_collector_series s ON s.design_id=d.design_id " +
  "LEFT JOIN qp_collector_copies c ON c.design_id=d.design_id WHERE d.is_active=1 " +
  "GROUP BY d.design_id ORDER BY d.created_at DESC LIMIT 300").all();
 const now=Date.now();
 return json({ok:true,series:SERIES,cards:(rows.results||[]).map(row=>{
  const first=Number(row.first_sold||0);
  const publicAt=first+REVEAL_DELAY_MS;
  const revealed=museumRevealReady(first,now);
  return {designId:row.design_id,title:row.title,series:row.series||'StarQuest',
   revealed,sold:revealed?Number(row.sold):null,firstSoldAt:revealed?new Date(first).toISOString():null,
   revealAt:revealed?new Date(publicAt).toISOString():null,
   artUrl:revealed?artURL(request,row.design_id):null,
   previewAvailable:true,priceStarCoins:PRICE};
 })});
}
export async function serveCollectorArt(request,env,designId,authenticatedPreview=false){
 if(!validId(designId))return new Response('Not found',{status:404});
 if(!env.COLLECTOR_ART)return new Response('Collector storage not configured',{status:503});
 const row=await env.IDENTITY_DB.prepare(
  'SELECT d.art_key,d.art_mime,(SELECT MIN(created_at) FROM qp_collector_copies WHERE design_id=d.design_id) AS first_sold FROM qp_collector_designs d WHERE d.design_id=? AND d.is_active=1'
 ).bind(designId).first();
 if(!row)return new Response('Not found',{status:404});
 const revealed=museumRevealReady(row.first_sold);
 if(!revealed&&!authenticatedPreview)return new Response('Unrevealed museum artwork',{status:403,headers:{'cache-control':'no-store'}});
 const object=await env.COLLECTOR_ART.get(row.art_key);
 if(!object)return new Response('Not found',{status:404});
 return new Response(object.body,{headers:{'content-type':row.art_mime,
   'cache-control':revealed&&!authenticatedPreview?'public,max-age=3600':'private,no-store',
   'x-content-type-options':'nosniff','cross-origin-resource-policy':'cross-origin'}});
}
export async function handleCollectorRequest(request,env,identity,wallet){
 const url=new URL(request.url),path=url.pathname,account=identity.user_id;
 if(path==='/v1/collector/offers'&&request.method==='GET'){
  const catalog=await listCollectorMuseum(env,request);
  const cards=catalog.payload.cards.map(card=>({...card,
   previewUrl:new URL('/v1/collector/preview/'+card.designId,request.url).toString()}));
  return json({ok:true,series:SERIES,cards});
 }
 if(path==='/v1/collector/designs'&&request.method==='POST'){
  if(env.COLLECTOR_CHECKOUT_ENABLED!=='true')return json({ok:false,error:'collector_checkout_disabled'},503);
  if(!env.COLLECTOR_ART)return json({ok:false,error:'collector_storage_not_configured'},503);
  const body=await request.json().catch(()=>({}));
  const title=clean(body.title,140),renderId=clean(body.renderId,140),prompt=clean(body.prompt,1000),series=clean(body.series,50);
  if(title.length<3||!renderId||!SERIES.includes(series))return json({ok:false,error:'missing_or_invalid_design_details'},400);
  let image;
  try{image=checkImageData(body.imageDataUrl);}catch(error){return json({ok:false,error:error.message},error.status||400);}
  const id='ic_'+crypto.randomUUID(),ext=image.mime==='image/png'?'png':image.mime==='image/jpeg'?'jpg':'webp';
  const key=ART_PREFIX+id+'.'+ext,now=Date.now();
  const digest=await crypto.subtle.digest('SHA-256',image.bytes);
  const hash=Array.from(new Uint8Array(digest),b=>b.toString(16).padStart(2,'0')).join('');
  const duplicate=await env.IDENTITY_DB.prepare('SELECT design_id,title FROM qp_collector_designs WHERE creator_account_id=? AND art_sha256=? LIMIT 1').bind(account,hash).first();
  if(duplicate)return json({ok:true,designId:duplicate.design_id,title:duplicate.title,replayed:true,costStarCoins:PRICE,previewUrl:new URL('/v1/collector/preview/'+duplicate.design_id,request.url).toString()});
  await env.COLLECTOR_ART.put(key,image.bytes,{httpMetadata:{contentType:image.mime},customMetadata:{owner:account,renderId}});
  try{
   await env.IDENTITY_DB.batch([env.IDENTITY_DB.prepare('INSERT INTO qp_collector_designs(design_id,creator_account_id,title,art_key,art_mime,art_sha256,render_id,prompt,created_at) VALUES(?,?,?,?,?,?,?,?,?)')
    .bind(id,account,title,key,image.mime,hash,renderId,prompt,now),env.IDENTITY_DB.prepare('INSERT INTO qp_collector_series(design_id,series) VALUES(?,?)').bind(id,series)]);
  }catch(error){
   await env.COLLECTOR_ART.delete(key).catch(()=>{});
   const duplicate=await env.IDENTITY_DB.prepare('SELECT design_id,title FROM qp_collector_designs WHERE creator_account_id=? AND art_sha256=? LIMIT 1').bind(account,hash).first();
   if(duplicate)return json({ok:true,designId:duplicate.design_id,title:duplicate.title,replayed:true,costStarCoins:PRICE,previewUrl:new URL('/v1/collector/preview/'+duplicate.design_id,request.url).toString()});
   throw error;
  }
  return json({ok:true,designId:id,title,series,costStarCoins:PRICE,previewUrl:new URL('/v1/collector/preview/'+id,request.url).toString()});
 }
 if(path==='/v1/collector/purchase'&&request.method==='POST'){
  const body=await request.json().catch(()=>({})),designId=clean(body.designId,90),requestId=clean(body.requestId,160);
  if(!validId(designId)||!validKey(requestId))return json({ok:false,error:'invalid_collector_request'},400);
  let prior=await getCopy(env,account,requestId);
  if(prior){
   if(prior.design_id!==designId)return json({ok:false,error:'request_id_reused_for_different_design'},409);
   const synced=await quantProjection(env,wallet,prior,request);
   return json({ok:true,replayed:true,quantDataSynced:synced,receipt:receipt(prior,request)});
  }
  if(env.COLLECTOR_CHECKOUT_ENABLED!=='true')return json({ok:false,error:'collector_checkout_disabled'},503);
  if(!env.COLLECTOR_ART)return json({ok:false,error:'collector_storage_not_configured'},503);
  const design=await env.IDENTITY_DB.prepare('SELECT art_key FROM qp_collector_designs WHERE design_id=? AND is_active=1').bind(designId).first();
  if(!design)return json({ok:false,error:'design_not_found'},404);
  if(!await env.COLLECTOR_ART.head(design.art_key))return json({ok:false,error:'collector_art_unavailable'},503);
  const tokenId='ict_'+crypto.randomUUID(),receiptId='icr_'+crypto.randomUUID(),now=Date.now();
  // One SQLite statement, one database. Unique serial and request constraints
  // plus the debit trigger forbid two copies or two charges on a retry.
  const statement=env.IDENTITY_DB.prepare(
   'INSERT INTO qp_collector_copies(token_id,receipt_id,design_id,account_id,serial_number,request_id,price_starcoins,created_at) '+
   'SELECT ?,?,?,?,(SELECT COALESCE(MAX(serial_number),0)+1 FROM qp_collector_copies WHERE design_id=?),?,1,? '+
   'FROM qp_collector_designs WHERE design_id=? AND is_active=1'
  ).bind(tokenId,receiptId,designId,account,designId,requestId,now,designId);
  try{
   const inserted=await statement.run();
   if(!Number(inserted.meta?.changes||0))return json({ok:false,error:'design_not_found'},404);
  }catch(error){
   prior=await getCopy(env,account,requestId);
   if(prior){
    if(prior.design_id!==designId)return json({ok:false,error:'request_id_reused_for_different_design'},409);
    const synced=await quantProjection(env,wallet,prior,request);
    return json({ok:true,replayed:true,quantDataSynced:synced,receipt:receipt(prior,request)});
   }
   if(/insufficient_star_coins/i.test(String(error)))return json({ok:false,error:'insufficient_star_coins'},409);
   if(/unique constraint/i.test(String(error)))return json({ok:false,error:'serial_contention_retry_same_request_id'},409);
   throw error;
  }
  const issued=await getCopy(env,account,requestId);
  if(!issued)return json({ok:false,error:'receipt_pending_retry_same_request_id'},503);
  const synced=await quantProjection(env,wallet,issued,request);
  return json({ok:true,replayed:false,quantDataSynced:synced,receipt:receipt(issued,request)},201);
 }
 if(path==='/v1/collector/copies'&&request.method==='GET'){
  const rows=await env.IDENTITY_DB.prepare("SELECT c.*,d.title,s.series FROM qp_collector_copies c JOIN qp_collector_designs d ON d.design_id=c.design_id LEFT JOIN qp_collector_series s ON s.design_id=d.design_id WHERE c.account_id=? ORDER BY c.created_at DESC LIMIT 100").bind(account).all();
  const copies=[];
  for(const row of rows.results||[]){
   copies.push({receipt:receipt(row,request),quantDataSynced:await quantProjection(env,wallet,row,request)});
  }
  return json({ok:true,copies});
 }
 return json({ok:false,error:'not_found'},404);
}
