import test from 'node:test';
import assert from 'node:assert/strict';
import {
 authenticateOwnerBridge
} from '../workers/infinity-brain-clock/runner-auth.mjs';

const header=Buffer.from(JSON.stringify({
 alg:'RS256',kid:'test-key'
})).toString('base64url');

const request=()=>new Request(
 'https://example.test/owner/bridge-work',{
 method:'POST',
 headers:{Authorization:`Bearer ${header}.e30.AAAA`}
});

const scenarios=[
 ['HTTP 503',async()=>new Response('',{status:503})],
 ['HTTP 429',async()=>new Response('',{status:429})],
 ['Network failure',async()=>{throw Error('network');}],
 ['Malformed JSON',async()=>new Response('{')],
 ['Missing keys',async()=>Response.json({})],
 ['Invalid keys',async()=>Response.json({keys:'invalid'})]
];

for(const [name,mock] of scenarios){
 test('Owner bridge outage: '+name,async()=>{
  const original=globalThis.fetch;
  try{
   globalThis.fetch=mock;
   await assert.rejects(
    authenticateOwnerBridge(request()),
    {message:'owner_bridge_keys_unavailable'}
   );
  }finally{
   globalThis.fetch=original;
  }
 });
}
