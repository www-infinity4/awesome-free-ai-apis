import test from 'node:test';
import assert from 'node:assert/strict';
import {enroll,readSeed,readiness} from '../distributed-vault/c13b0-seed.mjs';
function device(){
 const keys=new Map();
 return {stage:'staging',consent:true,ownerHash:'a'.repeat(64),keyStore:{
  get:id=>keys.get(id),putIfAbsent(id,value){
   if(keys.has(id))return false;
   keys.set(id,value);
   return true;
  }
 }};
}
test('owner can recover from reordered ciphertext without exporting key',()=>{
 const host=device(),bundle=enroll(host);
 const seed=readSeed(host,bundle);
 assert.equal(seed.length,32);
 assert.deepEqual(Object.keys(bundle),['manifest','fragments']);
 bundle.fragments.reverse();
 assert.deepEqual(readSeed(host,bundle),seed);
 assert.throws(()=>enroll(host),/already enrolled/);
});
test('no implicit consent, production, cross-user restore or silent rotation',()=>{
 const host=device();
 for(const flags of [{consent:false},{stage:'production'},{ownerHash:''}])
  assert.throws(()=>enroll({...host,...flags}),/consent/);
 const bundle=enroll(host),other={...host,ownerHash:'b'.repeat(64)};
 const second=enroll(other);
 assert.notDeepEqual(readSeed(host,bundle),readSeed(other,second));
 assert.throws(()=>readSeed(other,bundle),/key watch/);
 host.keyStore.get(host.ownerHash).key[0]^=1;
 assert.throws(()=>readSeed(host,bundle),/key watch/);
});
test('reject damaged or incomplete shards',()=>{
 const host=device(),bundle=enroll(host);
 bundle.fragments[0].data='AAAA';
 assert.throws(()=>readSeed(host,bundle),/integrity/);
 bundle.fragments.shift();
 assert.throws(()=>readSeed(host,bundle),/missing/);
});
test('readiness never invokes a cloud binding',()=>{
 const fail=()=>assert.fail('unexpected network');
 assert.deepEqual(readiness(),{workersAI:false,d1:false,mcp:false});
 assert.deepEqual(readiness({AI:{run:fail},DB:{prepare:fail},MCP:{listTools:fail}}),
  {workersAI:true,d1:true,mcp:true});
});
test('D1 lookup binds only authenticated owner and detects stale enrollment',async()=>{
 const {checkEnrollment}=await import('../distributed-vault/c13b0-seed.mjs');
 const host=device(),bundle=enroll(host);
 let row=null;
 const DB={prepare(sql){
  assert.match(sql,/^SELECT .*owner_hash = \?1$/);
  return {bind(...args){
   assert.deepEqual(args,[host.ownerHash]);
   return {first:async()=>row};
  }};
 }};
 assert.equal((await checkEnrollment(host,{DB})).status,'unregistered');
 row={file_id:bundle.manifest.fileId};
 assert.equal((await checkEnrollment(host,{DB})).status,'matched');
 row.file_id='changed';
 assert.equal((await checkEnrollment(host,{DB})).status,'key watch mismatch');
});
