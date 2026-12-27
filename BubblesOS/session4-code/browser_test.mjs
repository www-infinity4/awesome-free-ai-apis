import test from 'node:test'
import assert from 'node:assert/strict'
import {intro,subscribe} from './intro.mjs'
const button={}
const node={querySelector:()=>button}
const store=new Map()
const storage={getItem:k=>store.get(k),setItem:(k,v)=>store.set(k,v)}
const account={id:'a',firstVisit:true,dismissed:false}
test('returning and unknown accounts stay hidden',()=>{
  for(const a of [undefined,{...account,firstVisit:false},{...account,dismissed:true}]) {
    intro(node,a,storage)
    assert.equal(node.hidden,true)
  }
})
test('dismiss survives rerender and isolates accounts',async()=>{
  intro(node,account,storage)
  assert.equal(node.hidden,false)
  await button.onclick()
  intro(node,account,storage)
  assert.equal(node.hidden,true)
  intro(node,{...account,id:'b'},storage)
  assert.equal(node.hidden,false)
})
test('permission denied',async()=>{
  assert.equal(await subscribe(null,null,{}, {requestPermission:async()=>'denied'}),false)
})
test('subscription saved',async()=>{
  let saved=false
  const pushManager={getSubscription:async()=>null,subscribe:async opts=>{
    assert.equal(opts.userVisibleOnly,true)
    return {toJSON:()=>({})}
  }}
  const serviceWorker={register:async()=>{},ready:Promise.resolve({pushManager})}
  assert.equal(await subscribe(null,()=>{saved=true},{serviceWorker},{requestPermission:async()=>'granted'}),true)
  assert.ok(saved)
})
test('worker reports completion and opens only its scope',async()=>{
  const handlers={}
  let shown=false, opened=false,closed=false
  globalThis.self={
    addEventListener:(k,f)=>{handlers[k]=f},
    registration:{scope:'/stage/',showNotification:async()=>{shown=true}},
    clients:{openWindow:async url=>{opened=url}}
  }
  await import('./sw.js')
  const e={waitUntil:p=>assert.ok(p instanceof Promise),notification:{close:()=>{closed=true}}}
  handlers.push(e)
  handlers.notificationclick(e)
  assert.ok(shown&&closed)
  assert.equal(opened,'/stage/')
})
