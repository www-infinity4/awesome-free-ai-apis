// Owner-side staging adapter. Only a trusted host may supply the authenticated
// principal and the private key store. Never serialize that store into D1.
import {randomBytes,createHash} from 'node:crypto';
import {packFile,restoreFile} from './vault-core.mjs';

const fingerprint=bytes=>createHash('sha256').update(bytes).digest('hex');
function authorize(host){
 if(host.stage!=='staging'||host.consent!==true||!/^[a-f0-9]{64}$/.test(host.ownerHash||''))
  throw Error('authenticated staging consent required');
 return host.ownerHash;
}
export function readiness(bindings={}){
 return {workersAI:typeof bindings.AI?.run==='function',
  d1:typeof bindings.DB?.prepare==='function',
  mcp:typeof bindings.MCP?.listTools==='function'};
}
export function enroll(host){
 const owner=authorize(host);
 const payload=Buffer.concat([Buffer.from('C13B0:'+owner+':'),randomBytes(32)]);
 try{
  const {manifest,fragments,key}=packFile(payload,{shards:8});
  const pin=fingerprint(key);
  // putIfAbsent must be atomic and synchronous on the local device.
  if(host.keyStore.putIfAbsent(owner,{key,pin,fileId:manifest.fileId})!==true)
   throw Error('already enrolled');
  return {manifest,fragments};
 }finally{payload.fill(0)}
}
export function readSeed(host,{manifest,fragments}){
 const owner=authorize(host);
 const entry=host.keyStore.get(owner);
 if(!entry||entry.fileId!==manifest.fileId||fingerprint(entry.key)!==entry.pin)
  throw Error('key watch mismatch');
 const bytes=restoreFile(manifest,fragments,entry.key);
 try{
  const prefix=Buffer.from('C13B0:'+owner+':');
  if(bytes.length!==prefix.length+32||!bytes.subarray(0,prefix.length).equals(prefix))
   throw Error('wrong principal');
  return Buffer.from(bytes.subarray(prefix.length));
 }finally{bytes.fill(0)}
}

// The host supplies a staging-only D1 binding. This read-only check compares
// a previously provisioned file ID without sending any seed material.
export async function checkEnrollment(host,bindings){
 const owner=authorize(host);
 const ready=readiness(bindings);
 const entry=host.keyStore.get(owner);
 if(!entry||fingerprint(entry.key)!==entry.pin)throw Error('key watch mismatch');
 if(!ready.d1)return {ready,status:'offline'};
 const row=await bindings.DB.prepare(
  'SELECT file_id FROM c13b0_enrollments WHERE owner_hash = ?1'
 ).bind(owner).first();
 return {ready,status:!row?'unregistered':row.file_id===entry.fileId?'matched':'key watch mismatch'};
}
