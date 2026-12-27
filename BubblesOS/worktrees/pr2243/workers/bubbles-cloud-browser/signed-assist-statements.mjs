// The native receipt store accepts only the signed transport's fixed statements.
// It cannot query consent keys, private archives, wallets, or another run.
const table='bubbles_chatgpt_bridge';
export const assistReadStatus=`SELECT status,result,expires_ms FROM ${table} WHERE id=?`;
const reads=new Set([assistReadStatus,`SELECT payload,status,expires_ms FROM ${table} WHERE id=?`,`SELECT status FROM ${table} WHERE id=?`,`SELECT payload,status,result,expires_ms FROM ${table} WHERE id=?`,`SELECT payload,status,expires_ms FROM ${table} WHERE id=? AND action='server_assist'`]);
const insert=`INSERT OR IGNORE INTO ${table}(id,action,payload,status,created_ms,updated_ms,expires_ms) VALUES(?,'server_assist',?,'server_pending',?,?,?)`;
const claim=`UPDATE ${table} SET status='working' WHERE id=? AND action='server_assist' AND status='server_pending'`;
const pending=`UPDATE ${table} SET status=?,result=?,updated_ms=? WHERE id=? AND action='server_assist' AND status='server_pending'`;
const working=`UPDATE ${table} SET status=?,result=?,updated_ms=? WHERE id=? AND action='server_assist' AND status='working'`;
const fail=()=>{throw Error('signed_storage_operation_denied')};
export function validateConsentStatement(run,sql,params,method){
 if(!/^\d{1,24}$/.test(run)||!Array.isArray(params))fail();
 const read=reads.has(sql),owns=id=>typeof id==='string'&&new RegExp(`^chatgpt_assist_${run}_[0-9]$`).test(id);
 const time=x=>Number.isSafeInteger(x)&&x>=0,bounded=(x,n)=>typeof x==='string'&&x.length<=n;
 if(read){if(method!=='first'||params.length!==1||!owns(params[0]))fail();}
 else if(method!=='run')fail();
 else if(sql===claim){if(params.length!==1||!owns(params[0]))fail();}
 else if(sql===insert){
  const [id,payload,created,updated,expires]=params;
  if(params.length!==5||!owns(id)||!bounded(payload,4096)||![created,updated,expires].every(time)||created!==updated||expires-created!==240000)fail();
 }else if(sql===pending||sql===working){
  const [state,result,updated,id]=params;
  if(params.length!==4||!owns(id)||!time(updated)||!bounded(result,65536)||!(sql===pending?state==='blocked':['complete','blocked'].includes(state)))fail();
 }else fail();
 return read;
}
export function executeConsentStatement(storage,run,sql,params,method){
 const read=validateConsentStatement(run,sql,params,method);
 // Synchronous schema + statement + change count have no interleaving await.
 // Existing KV consent/assignment records and all original D1 tables stay put.
 storage.sql.exec("CREATE TABLE IF NOT EXISTS signed_public_assist(id TEXT PRIMARY KEY,action TEXT NOT NULL,payload TEXT NOT NULL DEFAULT '{}',status TEXT NOT NULL,result TEXT,created_ms INTEGER NOT NULL,updated_ms INTEGER NOT NULL,expires_ms INTEGER NOT NULL)");
 const cursor=storage.sql.exec(sql.replace(table,'signed_public_assist'),...params);
 if(read)return cursor.toArray()[0]??null;
 const changes=storage.sql.exec('SELECT changes() AS changes').one().changes;
 if(!Number.isInteger(changes)||changes<0||changes>1)throw Error('signed_storage_unavailable');
 return {meta:{changes}};
}
