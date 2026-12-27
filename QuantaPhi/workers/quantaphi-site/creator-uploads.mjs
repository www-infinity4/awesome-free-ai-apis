/* Read-only keyless YouTube Atom RSS adapter. Validates channel IDs and
 * performs requests against a fixed HTTPS host; cannot proxy arbitrary URLs.
 * YouTube RSS is a recent-upload window, not full channel history. */
const CHANNEL=/^UC[A-Za-z0-9_-]{22}$/;
const VIDEO=/^[A-Za-z0-9_-]{11}$/;
const one=(text,tag)=>{const m=text.match(new RegExp('<'+tag+'(?:\\s[^>]*)?>([\\s\\S]*?)<\\/'+tag+'>','i'));return m?.[1]?.trim()||'';};
// YouTube Atom uses either the full UC ID or its exact prefix-free suffix.
// Compare the channel field itself; a matching ID elsewhere is not proof.
const matchesChannel=(xml,channelId)=>{
 const value=one(xml,'yt:channelId');
 return value===channelId||value===channelId.slice(2);
};
const decode=text=>String(text).replace(/&(?:amp|lt|gt|quot|apos|#(\d+)|#x([\da-f]+));/gi,(s,decimal,hex)=>{
 const named={'&amp;':'&','&lt;':'<','&gt;':'>','&quot;':'"','&apos;':"'"};
 if(named[s.toLowerCase()])return named[s.toLowerCase()];
 const n=decimal?Number(decimal):parseInt(hex,16);
 return Number.isInteger(n)&&n>0&&n<=0x10ffff&&!(n>=0xd800&&n<=0xdfff)?String.fromCodePoint(n):'';
});
export function parseCreatorUploads(xml,channelId){
 if(typeof xml!=='string'||xml.length>300000||!CHANNEL.test(channelId))return [];
 if(!matchesChannel(xml,channelId))return [];
 const entries=xml.match(/<entry(?:\s[^>]*)?>[\s\S]*?<\/entry>/gi)||[];
 const found=[],seen=new Set();
 for(const entry of entries.slice(0,30)){
  const videoId=one(entry,'yt:videoId'),title=decode(one(entry,'title'))
    .replace(/[<>\u0000-\u001f]/g,'').trim().slice(0,160);
  const date=one(entry,'published');
  if(!VIDEO.test(videoId)||!title||seen.has(videoId))continue;
  seen.add(videoId);
  found.push({videoId,channelId,title,
   publishedAt:date&&Number.isFinite(Date.parse(date))?date:null,
   sourceUrl:'https://www.youtube.com/watch?v='+videoId,origin:'rss'});
  if(found.length>=15)break;
 }
 return found;
}
const response=(data,status=200)=>Response.json(data,{status,headers:{
 'Cache-Control':status===200?'public, max-age=300':'no-store',
 'X-Content-Type-Options':'nosniff'
}});
// Public Atom snapshot, 2026-12-14. Never label these entries as fresh.
const snapshotChannel='UC6ySmwN_K8fGGD2EKLQdEGA';
const snapshotRows=[["jma51nq3WMk","“I Missed This Park So Much, Mama!”","2026-12-06T08:45:25+00:00"],
 ["kAOnSKiWg4w","Four Brothers Turn the Playground Into an Amusement Park","2026-12-05T14:36:52+00:00"],
 ["7YvFO05TC8w","Flowers for the Deer, Two Leaves for a Nursing Break","2026-12-04T13:07:52+00:00"],
 ["hfeErgRhHjU","Our Toddler Led the Way Until He Lost a Shoe","2026-12-03T02:11:41+00:00"],
 ["Hgnky3ALB4Y","The Garden Had One Rule","2026-11-11T13:00:25+00:00"],
 ["T64q4LZyPC4","Three Boys, One Camel","2026-11-09T13:00:32+00:00"],
 ["oZgNdI7ucpc","Brave in the Trees, Shy Around the Horse","2026-11-08T13:02:19+00:00"],
 ["4tEjA7MtQ4c","Nursing at the Park, Then a Happier Swing With Mama","2026-11-06T13:00:16+00:00"],
 ["60w77ykYymM","Too Sleepy for the Park? Not for Long","2026-11-06T01:00:11+00:00"],
 ["-2KZNvD9p9g","The Grass Was Taller Than Jasper","2026-11-05T13:00:36+00:00"],
 ["0v2P37KtrpY","One More Ride With Mama","2026-11-04T13:00:12+00:00"],
 ["Y2-6zvZOOTg","One Kitten Climbed Out. The Other Needed a Lift.","2026-11-03T13:00:32+00:00"],
 ["zdFKl75Ah98","A Nursing Break in the Wild Grass","2026-11-02T13:00:14+00:00"],
 ["R1vwLCz1AdU","Kitten Chaos & Nursing in the Sunshine","2026-11-01T13:00:39+00:00"],
 ["RsAc3Khs-Xg","The Kittens Have Everyone Distracted","2026-11-01T00:00:06+00:00"]];

async function readUploads(channelId,key){
 try{
  const saved=await globalThis.caches?.default?.match(key);
  if(!saved)return;
  const data=await saved.json();
  if(data.ok===true&&data.channelId===channelId&&data.source==='YouTube public uploads RSS'&&
   Array.isArray(data.videos)&&data.videos.length&&data.videos.length<=15&&
   data.videos.every(v=>v.channelId===channelId&&VIDEO.test(v.videoId)))return data;
 }catch{/* Cache misses must leave the upstream path available. */}
}
// Public YouTube Atom snapshots, checked 2026-12-19 UTC. Only IDs and dates.
const savedChannels=new Map([
 ["UC4ZlERGU2sUoBP_ssCagn5g", [["1yMH9eexq7w", "2026-12-19T10:44:51+00:00"], ["Iea1oSHC8YA", "2026-12-18T19:04:05+00:00"], ["q7Gmi9mv-ZU", "2026-12-18T15:22:19+00:00"], ["fTVb70rWQJI", "2026-12-18T13:50:35+00:00"], ["TCwGpVe8Cd4", "2026-12-18T09:55:49+00:00"], ["O2_hJzA8SPo", "2026-12-17T20:57:12+00:00"]]],
 ["UCFsg41h5GN7TAxFUK3Sl00w", [["-hfOTwJRwOk", "2026-12-19T03:11:58+00:00"], ["GDVAXcw8Ke4", "2026-12-18T12:35:43+00:00"], ["8gVq2sLofKo", "2026-12-18T11:21:22+00:00"], ["tdyl83__QzY", "2026-12-17T02:32:36+00:00"], ["z0Qh8ex0SUg", "2026-12-16T17:59:20+00:00"], ["Fl6IR-hAtTY", "2026-12-16T01:38:20+00:00"]]],
 ["UCQU1zvNELO2AatGXMRQ2bSw", [["2TIeq9HEDjA", "2026-12-11T18:00:20+00:00"], ["R0MjDYMes34", "2026-12-02T23:58:31+00:00"], ["dG-O5iI3G-c", "2026-11-19T23:19:23+00:00"], ["ZXcfl1rNQP0", "2026-11-05T20:00:07+00:00"], ["MuZXaYXfPXs", "2026-11-03T21:00:32+00:00"], ["9YtPCLTaa_E", "2026-10-23T00:26:25+00:00"]]],
 ["UCjht-pbc_924v1ovsKHZd9Q", [["VnDurY3dysA", "2023-11-16T21:14:40+00:00"], ["5vkwoZXc6Vg", "2023-11-06T23:15:56+00:00"], ["GzTixQ8PVvY", "2023-10-25T15:31:30+00:00"], ["ZqXrplTyGg0", "2023-10-16T21:20:43+00:00"], ["MNcG0UM9t4c", "2023-10-10T21:43:32+00:00"], ["97l1heMfoiE", "2023-09-21T16:14:24+00:00"]]],
 ["UCt_P3xPrrnOkYT5UQQ4vUIg", [["VHqCwPA0XAk", "2026-12-17T12:00:17+00:00"], ["kLI_ZdficQY", "2026-12-14T12:00:20+00:00"], ["2W5_cyRQ6sE", "2026-12-04T12:00:08+00:00"], ["-BCkW8tVlOk", "2026-11-29T12:00:36+00:00"], ["7XCny2YF-Yc", "2026-11-28T12:00:26+00:00"], ["3pGb6ajyBIQ", "2026-11-27T16:00:32+00:00"]]],
]);
function savedUploads(channelId,data,status,error,failure){

 if(data)return response({...data,failure,stale:true,delivery:'saved'});
 const extra=savedChannels.get(channelId);
 if(channelId!==snapshotChannel&&!extra)return response({ok:false,error,failure},status);
 const rows=extra?extra.map(([id,date])=>[id,'Saved YouTube upload · '+date.slice(0,10)+' · '+id,date]):snapshotRows;
 const videos=rows.map(([videoId,title,publishedAt])=>({
  videoId,channelId,title,publishedAt,origin:'snapshot',sourceUrl:'https://www.youtube.com/watch?v='+videoId
 }));
 return response({ok:true,complete:false,stale:true,channelId,source:'YouTube public uploads RSS',delivery:'saved',
  failure,checkedAt:extra?'2026-12-19T14:18:00Z':'2026-12-14T11:41:00Z',videos});
}
export async function creatorUploadsApi(request,fetcher=fetch){
 if(request.method!=='GET')return response({ok:false,error:'Method not allowed'},405);
 const url=new URL(request.url),channelId=url.searchParams.get('channel')||'';
 if(!CHANNEL.test(channelId))return response({ok:false,error:'Valid YouTube channel ID required'},400);
 const key='https://quantaphi.org/api/creator-uploads?cache=v1&channel='+channelId;
 const cached=await readUploads(channelId,key);
 const age=Date.now()-Date.parse(cached?.checkedAt);
 if(cached&&!cached.stale&&age>=0&&age<300000)
  return response({...cached,delivery:'cache'});
 const feed='https://www.youtube.com/feeds/videos.xml?channel_id='+channelId;
 let deadline;
 try{
  deadline=AbortSignal.timeout(2500);
  const upstream=await fetcher(feed,{method:'GET',headers:{Accept:'application/atom+xml'},redirect:'error',
   signal:deadline});
  if(!upstream.ok)return savedUploads(channelId,cached,502,'YouTube uploads feed unavailable','upstream_http');
  const length=Number(upstream.headers.get('Content-Length')||0);
  if(length>300000)return response({ok:false,error:'Feed too large'},502);
  const body=await upstream.text();
  if(body.length>300000)return response({ok:false,error:'Feed too large'},502);
  const videos=parseCreatorUploads(body,channelId);
  if(!body.includes('<feed')||!matchesChannel(body,channelId))
   return response({ok:false,error:'YouTube feed did not match channel'},502);
  const data={ok:true,channelId,complete:false,source:'YouTube public uploads RSS',
   checkedAt:new Date().toISOString(),videos};
  if(videos.length){
   try{
    await globalThis.caches?.default?.put(key,Response.json(data,{headers:{'Cache-Control':'public, max-age=604800'}}));
   }catch{}
  }
  return response(data);
 }catch(err){
  const failure=deadline?.aborted||err?.name==='TimeoutError'?'timeout':'fetch_error';
  console.warn('creator feed unavailable',failure);
  return savedUploads(channelId,cached,503,'YouTube uploads feed could not be loaded',failure);
 }
}
