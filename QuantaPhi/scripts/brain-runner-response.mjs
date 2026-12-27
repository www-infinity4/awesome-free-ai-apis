// Treat a gateway error as a failed operation, never an empty queue or a
// successful receipt. Do not log upstream HTML, raw JSON or redirect URLs.
const safeErrors=new Set(['runner_operation_unavailable','runner_queue_scope_invalid','runner_queue_page_invalid','runner_queue_cursor_invalid','provider_quota_exhausted','runner_database_read_quota_exhausted','runner_identity_required','runner_identity_rejected','runner_signature_rejected','runner_keys_unavailable','runner_key_unknown','runner_lease_expired','runner_lease_required','runner_lease_mismatch']);
const record=value=>!!value&&typeof value==='object'&&!Array.isArray(value);
const nonempty=value=>typeof value==='string'&&value.trim().length>0;
function validClaimObservations(value){
 if(!record(value))return false;
 const keys=Object.keys(value);
 return keys.length>0&&keys.every(key=>['activity','ownerSelection'].includes(key)&&value[key]==='unverified');
}
function validClaimLease(lease){
 return record(lease)&&record(lease.job)&&
  [lease.key,lease.leaseId,lease.ticketId,lease.jobId,lease.job.instructions].every(nonempty)&&
  typeof lease.repository==='string'&&/^[^/\s]+\/[^/\s]+$/.test(lease.repository)&&
  lease.job.repository===lease.repository&&lease.job.id===lease.jobId&&
  lease.status==='claimed'&&Number.isSafeInteger(lease.leaseUntil)&&lease.leaseUntil>0;
}
export async function readBrainRunnerResponse(response,operation){
 const op=typeof operation==='string'&&/^[a-z][a-z0-9_-]{0,39}$/.test(operation)?operation:'unknown';
 const status=response.status;
 const runnerFailure=Object.freeze({operation:op,httpStatus:status});
 const makeError=message=>Object.assign(Error(message),{runnerFailure});
 const fail=kind=>makeError('runner_'+op+'_'+kind+'http_'+status);
 if(response.redirected||status>=300&&status<400)throw fail('redirect_');
 if(!/^application\/(?:json|[a-z0-9.+-]+\+json)(?:\s*;|$)/i.test(response.headers.get('content-type')||'')){
  const error=fail('non_json_');
  if(op==='claim'&&status===429)
   Object.defineProperty(error,'retryAfter',{value:response.headers.get('retry-after')});
  throw error;
 }
 let data;
 try{data=await response.json();}catch{throw fail('invalid_json_');}
 if(!response.ok||data?.ok===false){
  // A daily D1 limit is a blocked claim, not a transient gateway retry.
  if(op==='claim'&&status===429&&data?.error==='runner_database_read_quota_exhausted'&&
     data.provider==='cloudflare-d1'&&data.recoveryVerified===false){
   const now=Date.now();
   if(Number.isSafeInteger(data.retryAt)&&data.retryAt>now&&data.retryAt<=now+25*60*60*1000){
    const details=Object.freeze({...runnerFailure,provider:'cloudflare-d1',
     retryAt:data.retryAt,recoveryVerified:false});
    throw Object.assign(Error(data.error),{runnerFailure:details});
   }
  }
  if(typeof data?.error==='string'&&safeErrors.has(data.error))throw makeError(data.error);
  throw fail('');
 }
 if(!data||typeof data!=='object'||Array.isArray(data)||data.ok!==true||
  op==='claim'&&(!Object.hasOwn(data,'lease')||data.lease!==null&&!validClaimLease(data.lease)||
   Object.hasOwn(data,'claimObservations')&&(data.lease===null||!validClaimObservations(data.claimObservations))))
  throw fail('invalid_receipt_');
 return data;
}

// Retry only gateway throttling before a lease. Never replay a mutation or
// shorten a server wait that exceeds the local budget.
export async function claimWithBackoff(claim, {
  sleep = ms => new Promise(resolve => setTimeout(resolve, ms)),
  now = Date.now, random = Math.random, onRetry = () => {}
} = {}) {
  for (let attempt = 0; ; attempt++) {
    try {
      return await claim();
    } catch (error) {
      if (attempt >= 2 || error.message !== 'runner_claim_non_json_http_429' ||
          error.runnerFailure?.operation !== 'claim' || error.runnerFailure.httpStatus !== 429) throw error;
      const header = error.retryAfter;
      let delay = 1000 * 2 ** attempt;
      if (header != null) {
        if (/^\d+$/.test(header)) delay = Number(header) * 1000;
        else {
          const time = Date.parse(header);
          if (!Number.isFinite(time) || new Date(time).toUTCString() !== header) throw error;
          delay = time - now();
        }
      }
      if (delay > 30000) throw error;
      const waitMs = Math.max(delay, 1000) + Math.floor(random() * 500);
      onRetry(waitMs);
      await sleep(waitMs);
    }
  }
}
