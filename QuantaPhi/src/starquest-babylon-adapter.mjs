// Wire #8 Babylon.js StarQuest adapter. Phone-local, offline, reversible.
// Engine injected only when Kris enables; no network/secrets/download/CDN.
export function createStarQuestScene({engine=null}={}){
  const queue=[];
  return {
    enqueue(scene){ if(!scene?.id) throw new Error('scene id required'); queue.push({...scene,status:'queued'}); return queue.length; },
    pending(){ return queue.filter(s=>s.status==='queued').map(s=>s.id); },
    async renderNext(){
      const scene=queue.find(s=>s.status==='queued'); if(!scene) return {ok:false,reason:'empty'};
      if(!engine) return {ok:false,reason:'babylon not enabled',id:scene.id};
      scene.status='rendering';
      try{ const out=await engine.render(scene); scene.status='done'; return {ok:true,id:scene.id,out}; }
      catch(e){ scene.status='failed'; return {ok:false,id:scene.id,reason:String(e?.message||e)}; }
    }
  };
}
