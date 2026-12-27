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
function savedUploads(channelId,data,status,error){
 if(data)return response({...data,stale:true,delivery:'saved'});
 if(channelId!==snapshotChannel)return response({ok:false,error},status);
 const videos=snapshotRows.map(([videoId,title,publishedAt])=>({
  videoId,channelId,title,publishedAt,origin:'snapshot',sourceUrl:'https://www.youtube.com/watch?v='+videoId
 }));
 return response({ok:true,complete:false,stale:true,channelId,source:'YouTube public uploads RSS',delivery:'saved',
  checkedAt:'2026-12-14T11:41:00Z',videos});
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
 try{
  const upstream=await fetcher(feed,{method:'GET',headers:{Accept:'application/atom+xml'},redirect:'error',
   signal:AbortSignal.timeout(2500)});
  if(!upstream.ok)return savedUploads(channelId,cached,502,'YouTube uploads feed unavailable');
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
  console.warn('creator feed unavailable',err?.name==='TimeoutError'?'timeout':'request error');
  return savedUploads(channelId,cached,503,'YouTube uploads feed could not be loaded');
 }
}
