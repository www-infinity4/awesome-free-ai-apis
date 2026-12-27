import test from 'node:test';
import assert from 'node:assert/strict';
import {mountMixedCreatorCard} from '../youtube-creator-mixed-card.mjs';
class Element {
 style={}; children=[]; textContent='';
 append(...items){this.children.push(...items)}
 replaceChildren(...items){this.children=items}
 setAttribute(){}
 addEventListener(){}
 text(){return [this.textContent,...this.children.map(x=>x.text())].join(' ')}
}
async function render(t,flags){
 const previous=globalThis.document;
 globalThis.document={createElement:()=>new Element()};
 t.after(()=>{globalThis.document=previous});
 t.mock.method(globalThis,'fetch',async path=>{
  if(flags.offline)throw Error('offline');
  const channelId=new URL(path,'https://example.org').searchParams.get('channel');
  return Response.json({ok:true,channelId,...flags,source:'YouTube public uploads RSS',
   videos:[{videoId:'0123456789a',title:'Fixture',publishedAt:'2026-01-01',sourceUrl:'https://www.youtube.com/watch?v=0123456789a'}]});
 });
 const root=new Element();
 mountMixedCreatorCard(root,{youtubeMixedFeed:true});
 await new Promise(resolve=>setImmediate(resolve));
 return root.text();
}
test('stale rows are explicitly labeled',async t=>assert.match(await render(t,{stale:true}),/Saved upload · may be outdated/));
test('saved delivery alone is sufficient',async t=>assert.match(await render(t,{delivery:'saved'}),/Saved upload · may be outdated/));
test('fresh RSS keeps publication date',async t=>assert.match(await render(t,{}),/YouTube published/));
test('offline shows availability warning and reviewed fallback',async t=>{
 const text=await render(t,{offline:true});
 assert.match(text,/Some recent uploads unavailable/);
 assert.match(text,/reviewed public link/);
});
