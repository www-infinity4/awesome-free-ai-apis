'use strict'
const assert = require('node:assert/strict')
const crypto = require('node:crypto')
const vectors = require('./vectors.json')

function compare(a,b) {
  const x=Array.from(a), y=Array.from(b)
  for(let i=0;i<Math.min(x.length,y.length);i++) {
    const d=x[i].codePointAt(0)-y[i].codePointAt(0)
    if(d) return d
  }
  return x.length-y.length
}
function quote(s) {
  for(const c of s) {
    const n=c.codePointAt(0)
    if(n>=0xd800 && n<=0xdfff) throw Error('surrogate')
  }
  return JSON.stringify(s).replace(/[\x7f-\uffff]/g,
    c=>'\\u'+c.charCodeAt(0).toString(16).padStart(4,'0'))
}
function encode(x) {
  if(x===null || typeof x==='boolean') return JSON.stringify(x)
  if(typeof x==='string') return quote(x)
  if(Number.isSafeInteger(x) && !Object.is(x,-0)) return String(x)
  if(Array.isArray(x)) return '['+x.map(encode).join(',')+']'
  if(typeof x==='object' && Object.getPrototypeOf(x)===Object.prototype)
    return '{'+Object.keys(x).sort(compare).map(k=>quote(k)+':'+encode(x[k])).join(',')+'}'
  throw Error('outside portable profile')
}
function verify(v) {
  const bytes=Buffer.from(encode(v.input),'utf8')
  assert.deepEqual(bytes,Buffer.from(v.ascii,'utf8'))
  assert.equal(crypto.createHash('sha256').update(bytes).digest('hex'),v.sha256)
}
assert.equal(vectors.length,6)
vectors.forEach(verify)
for(const bad of [-0,1.5,2**53,NaN,Infinity,'\ud800']) assert.throws(()=>encode({bad}))
assert.throws(()=>verify({...vectors[0],sha256:''}))
assert.throws(()=>verify({...vectors[0],ascii:'{ }'}))
console.log('6 vectors and 8 rejection checks passed')
