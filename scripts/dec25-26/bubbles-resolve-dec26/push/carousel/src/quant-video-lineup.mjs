// Quant-powered video lineup — Kris Dec 24 (GPT note, ticket #1603).
// One shared video library, a unique television experience per user:
// Featured lineup + Quick Card carousel learn from that user's Quants.
// Consent first: no consent = shared order unchanged, nothing learned.
// Profiles are per-user and isolated; this module stores nothing itself.
export const SIGNAL_WEIGHTS=Object.freeze({watch:2,skip:-1,star:3,follow:4,collect:3});
const tagsOf=v=>[...(v?.tags||[]),...(v?.categories||[])].map(t=>String(t).toLowerCase());

export function createQuantProfile({userId,consent=false}={}){
  if(!userId)throw new Error('userId required');
  return Object.freeze({userId,consent:consent===true,weights:Object.freeze({}),
    unwantedIds:Object.freeze([]),unwantedTags:Object.freeze([]),seenIds:Object.freeze([])});
}

// Returns a NEW profile; the old one is untouched (isolation + undo stay easy).
export function recordSignal(profile,signal={}){
  if(!profile?.consent)return profile; // no consent: learn nothing
  const {type,video}=signal;
  const weights={...profile.weights};
  const unwantedIds=new Set(profile.unwantedIds),unwantedTags=new Set(profile.unwantedTags);
  const seenIds=new Set(profile.seenIds);
  if(video?.id&&(type==='watch'||type==='skip'))seenIds.add(video.id);
  if(type==='unwanted'){
    if(video?.id)unwantedIds.add(video.id);
    for(const t of tagsOf(video))unwantedTags.add(t);
    for(const t of signal.tags||[])unwantedTags.add(String(t).toLowerCase());
  }else{
    const w=SIGNAL_WEIGHTS[type];
    if(w===undefined)throw new Error(`unknown signal: ${type}`);
    for(const t of [...tagsOf(video),...(signal.tags||[]).map(x=>String(x).toLowerCase())])
      weights[t]=(weights[t]||0)+w;
  }
  return Object.freeze({userId:profile.userId,consent:true,weights:Object.freeze(weights),
    unwantedIds:Object.freeze([...unwantedIds]),unwantedTags:Object.freeze([...unwantedTags]),
    seenIds:Object.freeze([...seenIds])});
}

export function scoreVideo(video,profile){
  if(!profile?.consent)return 0;
  return tagsOf(video).reduce((s,t)=>s+(profile.weights[t]||0),0);
}

const blocked=(v,p)=>p.unwantedIds.includes(v.id)||tagsOf(v).some(t=>p.unwantedTags.includes(t));

// Rank the shared library for one user. discoveryEvery>0 reserves every Nth
// slot for unseen/new content so the lineup never closes in on itself.
export function rankVideos(videos=[],profile,{discoveryEvery=5}={}){
  const list=[...videos];
  if(!profile?.consent)return list;
  const pool=list.filter(v=>!blocked(v,profile));
  const ranked=pool.map((v,i)=>({v,i,s:scoreVideo(v,profile)}))
    .sort((a,b)=>b.s-a.s||a.i-b.i).map(x=>x.v);
  if(!(discoveryEvery>1))return ranked;
  const isDiscovery=v=>v.isNew===true||!profile.seenIds.includes(v.id);
  const out=[],used=new Set();
  const take=v=>{if(v&&!used.has(v.id)){used.add(v.id);out.push(v);}};
  let next=0;
  while(out.length<ranked.length){
    const slot=out.length+1;
    if(slot%discoveryEvery===0){
      // discovery slot: first unseen/new video not already placed
      take(ranked.find(v=>!used.has(v.id)&&isDiscovery(v)));
      if(out.length===slot)continue;
    }
    while(next<ranked.length&&used.has(ranked[next].id))next++;
    take(ranked[next++]);
  }
  return out;
}

// Re-rank what is coming up WITHOUT interrupting what is playing now.
export function adjustQueue(queue=[],currentId,profile,opts){
  const current=queue.find(v=>v.id===currentId);
  const rest=queue.filter(v=>v.id!==currentId);
  const ranked=rankVideos(rest,profile,opts);
  return current?[current,...ranked]:ranked;
}
