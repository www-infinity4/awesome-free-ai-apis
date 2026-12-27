// Wire #7 LangGraph builder workflow adapter. Phone-local, offline, reversible.
// Graph engine injected only when Kris enables; no network/secrets/download.
export function createBuilderGraph({engine=null}={}){
  const queue=[];
  return {
    enqueue(job){ if(!job?.id) throw new Error('job id required'); queue.push({...job,status:'queued'}); return queue.length; },
    pending(){ return queue.filter(j=>j.status==='queued').map(j=>j.id); },
    async runNext(){
      const job=queue.find(j=>j.status==='queued'); if(!job) return {ok:false,reason:'empty'};
      if(!engine) return {ok:false,reason:'langgraph not enabled',id:job.id};
      job.status='running';
      try{ const out=await engine.invoke(job); job.status='done'; return {ok:true,id:job.id,out}; }
      catch(e){ job.status='failed'; return {ok:false,id:job.id,reason:String(e?.message||e)}; }
    }
  };
}
