// GITs are source contribution units. They are separate from cash and all other assets.
// Only an already recorded server-side Bubble Bit commit receipt can settle here.
const reject=code=>{throw Object.assign(new Error(code),{status:503})};
const canonical=x=>JSON.stringify(Object.keys(x).sort().map(k=>[k,x[k]]));
const hash=async value=>[...new Uint8Array(await crypto.subtle.digest('SHA-256',new TextEncoder().encode(value)))].map(n=>n.toString(16).padStart(2,'0')).join('');
export const productionSchema=[
 'CREATE TABLE IF NOT EXISTS gits_commit_credits(credit_id TEXT PRIMARY KEY,repository TEXT NOT NULL,commit_sha TEXT NOT NULL,owner_id TEXT NOT NULL,amount INTEGER NOT NULL CHECK(amount>=0 AND amount<=9007199254740991),source_receipt_id TEXT NOT NULL UNIQUE,created_at INTEGER NOT NULL,UNIQUE(repository,commit_sha))',
 'CREATE INDEX IF NOT EXISTS gits_credits_owner ON gits_commit_credits(owner_id,created_at DESC)',
 'CREATE TABLE IF NOT EXISTS gits_source_blobs(repository TEXT NOT NULL,path TEXT NOT NULL,blob_sha TEXT NOT NULL,credit_id TEXT NOT NULL,PRIMARY KEY(repository,path,blob_sha))',
 'CREATE TABLE IF NOT EXISTS gits_credit_retry(receipt_id TEXT PRIMARY KEY,retry_after INTEGER NOT NULL)',
 ...['gits_commit_credits','gits_source_blobs'].flatMap(table=>['UPDATE','DELETE'].map(action=>`CREATE TRIGGER IF NOT EXISTS ${table}_no_${action.toLowerCase()} BEFORE ${action} ON ${table} BEGIN SELECT RAISE(ABORT,'immutable_gits_credit'); END`))
];
export async function initializeProductionLedger(env){
 if(!env.DB)reject('gits_database_unavailable');
 for(const sql of productionSchema)await env.DB.prepare(sql).run();
}

export async function verifyCommitContribution(input,env,request=fetch){
 if(!/^www-infinity4\/[A-Za-z0-9_.-]+$/.test(input?.repository||'')||!/^[a-f0-9]{40}$/.test(input?.sourceSha||'')||input.tool!=='github.commit')reject('gits_commit_required');
 const base='https://api.github.com/repos/'+input.repository+'/commits/'+input.sourceSha;
 const signal=AbortSignal.timeout(6000); // One total budget inside the Brain's 10-second settlement request.
 const read=async path=>{
  const response=await request(base+path,{redirect:'error',headers:{Accept:'application/vnd.github+json','User-Agent':'Infinity-Production-Wallet','X-GitHub-Api-Version':'2022-11-28',
   ...(env.GITS_GITHUB_TOKEN?{Authorization:'Bearer '+env.GITS_GITHUB_TOKEN}:{})},signal});
  if(!response.ok)reject('gits_github_http_'+response.status);
  const raw=await response.text();if(raw.length>2000000)reject('gits_commit_too_large');
  try{return JSON.parse(raw)}catch{reject('gits_github_invalid_json')}
 };
 const commit=await read('?per_page=100');
 if(commit.sha!==input.sourceSha||!Array.isArray(commit.parents)||commit.parents.length!==1||!Array.isArray(commit.files)||!commit.files.length||commit.files.length>=100)reject('gits_commit_incomplete');
 const files=[];let totalAdditions=0,totalDeletions=0;const paths=new Set();
 for(const file of commit.files){
  if(typeof file.filename!=='string'||!file.filename||file.filename.length>500||paths.has(file.filename)||!/^[a-f0-9]{40}$/.test(file.sha||'')||
     !Number.isSafeInteger(file.additions)||file.additions<0||!Number.isSafeInteger(file.deletions)||file.deletions<0)reject('gits_file_invalid');
  paths.add(file.filename);totalAdditions+=file.additions;totalDeletions+=file.deletions;
  if(!file.additions)continue;
  if(typeof file.patch!=='string')reject('gits_patch_incomplete');
  const lines=file.patch.split('\n'),added=lines.filter(line=>line.startsWith('+')),deleted=lines.filter(line=>line.startsWith('-'));
  if(added.length!==file.additions||deleted.length!==file.deletions||!lines.some(line=>/^@@ /.test(line)))reject('gits_patch_incomplete');
  const amount=added.filter(line=>line.slice(1).trim().length>0).length;
  if(amount)files.push({path:file.filename,blobSha:file.sha,amount});
 }
 if(totalAdditions!==commit.stats?.additions||totalDeletions!==commit.stats?.deletions)reject('gits_commit_incomplete');
 const [checks,status]=await Promise.all([read('/check-runs?per_page=100'),read('/status')]);
 if(!Array.isArray(checks.check_runs)||checks.total_count!==checks.check_runs.length||checks.check_runs.length>=100||
    !checks.check_runs.some(c=>c.app?.slug==='github-actions'&&c.head_sha===input.sourceSha&&c.status==='completed'&&c.conclusion==='success')||
    checks.check_runs.some(c=>c.head_sha!==input.sourceSha||c.status!=='completed'||!['success','skipped','neutral'].includes(c.conclusion)))reject('gits_checks_pending_or_failed');
 if(!Number.isSafeInteger(status.total_count)||status.total_count<0||status.total_count>0&&status.state!=='success')reject('gits_status_pending_or_failed');
 return {files};
}

export async function creditProductionGits(env,input,request=fetch){
 if(env.GITS_ENABLED!=='1'||!env.DB||!env.IDENTITY_DB)reject('gits_unavailable');
 if(input?.tool!=='github.commit'||!/^bb_[a-f0-9]{64}$/.test(input.receiptId||''))reject('gits_commit_required');
 const ownerId=env.PRODUCTION_OWNER_ACCOUNT_ID;
 if(typeof ownerId!=='string'||!ownerId||!await env.IDENTITY_DB.prepare('SELECT id FROM accounts WHERE id=?1').bind(ownerId).first())reject('gits_owner_unavailable');
 const source=await env.DB.prepare('SELECT user_id,packet_json FROM bubble_bit_credits WHERE receipt_id=?1').bind(input.receiptId).first();
 if(source?.user_id!==input.userId)reject('gits_source_receipt_required');
 let saved;try{saved=JSON.parse(source.packet_json)}catch{reject('gits_source_receipt_required')}
 if(canonical(saved)!==canonical(input))reject('gits_source_receipt_conflict');
 await initializeProductionLedger(env);
 const repository=input.repository.toLowerCase(),commitSha=input.sourceSha;
 const prior=await env.DB.prepare('SELECT credit_id,owner_id,amount FROM gits_commit_credits WHERE repository=?1 AND commit_sha=?2').bind(repository,commitSha).first();
 if(prior){if(prior.owner_id!==ownerId)reject('gits_owner_conflict');return {ok:true,asset:'GITS',creditId:prior.credit_id,amount:Number(prior.amount),replayed:true}}
 let evidence;
 if(env.GITS_VERIFIER){
  const response=await env.GITS_VERIFIER.fetch('https://brain.internal/internal/gits-evidence',{method:'POST',headers:{'Content-Type':'application/json','X-Bot-Work-Key':env.BOT_WORK_SECRET},body:JSON.stringify({tool:input.tool,repository:input.repository,sourceSha:input.sourceSha}),signal:AbortSignal.timeout(7500)});
  const proof=await response.json();
  if(!response.ok||proof.ok!==true||proof.repository!==input.repository||proof.sourceSha!==input.sourceSha||!Array.isArray(proof.evidence?.files))reject('gits_evidence_unavailable');
  evidence=proof.evidence;
 }else{evidence=await verifyCommitContribution(input,env,request)}
 if(evidence.files.length>=100||evidence.files.some(file=>typeof file.path!=='string'||!file.path||file.path.length>500||!/^[a-f0-9]{40}$/.test(file.blobSha||'')||!Number.isSafeInteger(file.amount)||file.amount<=0))reject('gits_evidence_invalid');
 const creditId='gc_'+await hash(repository+':'+commitSha),now=Date.now(),params=[creditId,repository,commitSha,ownerId,input.receiptId,now,JSON.stringify(evidence.files)];
 // The amount and blob reservations are calculated in the SAME D1 transaction.
 // Concurrent commits/retries cannot both claim the same source blob.
 const statements=[env.DB.prepare("INSERT OR IGNORE INTO gits_commit_credits(credit_id,repository,commit_sha,owner_id,source_receipt_id,created_at,amount) SELECT ?1,?2,?3,?4,?5,?6,COALESCE(SUM(json_extract(f.value,'$.amount')),0) FROM json_each(?7) f WHERE NOT EXISTS(SELECT 1 FROM gits_source_blobs s WHERE s.repository=?2 AND s.path=json_extract(f.value,'$.path') AND s.blob_sha=json_extract(f.value,'$.blobSha'))").bind(...params)];
 for(const file of evidence.files)statements.push(env.DB.prepare('INSERT OR IGNORE INTO gits_source_blobs(repository,path,blob_sha,credit_id) SELECT ?1,?2,?3,?4 WHERE EXISTS(SELECT 1 FROM gits_commit_credits WHERE credit_id=?4 AND owner_id=?5)').bind(repository,file.path,file.blobSha,creditId,ownerId));
 await env.DB.batch(statements);
 const result=await env.DB.prepare('SELECT credit_id,owner_id,amount FROM gits_commit_credits WHERE credit_id=?1').bind(creditId).first();
 if(result?.owner_id!==ownerId||!Number.isSafeInteger(Number(result.amount))||Number(result.amount)<0)reject('gits_credit_readback_failed');
 return {ok:true,asset:'GITS',creditId,amount:Number(result.amount),replayed:false};
}

export async function readProductionGits(env,userId){
 if(env.GITS_ENABLED!=='1'||!env.DB)return {available:false,balance:null};
 try{
  const row=await env.DB.prepare('SELECT COALESCE(SUM(amount),0) balance FROM gits_commit_credits WHERE owner_id=?1').bind(userId).first();
  const balance=Number(row?.balance);if(!Number.isSafeInteger(balance)||balance<0)reject('gits_balance_invalid');
  return {available:true,balance,transferAvailable:false,spendAvailable:false};
 }catch{return {available:false,balance:null}}
}

export async function syncProductionCredits(env,userId){
 if(env.GITS_ENABLED!=='1')return {ok:false,status:'unavailable'};
 await initializeProductionLedger(env);
 const rows=await env.DB.prepare("SELECT b.receipt_id,b.packet_json FROM bubble_bit_credits b LEFT JOIN gits_credit_retry r ON r.receipt_id=b.receipt_id WHERE b.user_id=?1 AND b.tool='github.commit' AND COALESCE(r.retry_after,0)<=?2 AND NOT EXISTS(SELECT 1 FROM gits_commit_credits g WHERE g.repository=lower(json_extract(b.packet_json,'$.repository')) AND g.commit_sha=json_extract(b.packet_json,'$.sourceSha')) ORDER BY b.created_at LIMIT 2").bind(userId,Date.now()).all();
 let settled=0,pending=0;
 for(const row of rows.results){
  try{await creditProductionGits(env,JSON.parse(row.packet_json));settled++}
  catch{pending++;await env.DB.prepare('INSERT INTO gits_credit_retry(receipt_id,retry_after) VALUES(?1,?2) ON CONFLICT(receipt_id) DO UPDATE SET retry_after=excluded.retry_after').bind(row.receipt_id,Date.now()+300000).run()}
 }
 return {ok:true,settled,pending};
}
