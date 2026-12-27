import {test} from 'node:test';
import assert from 'node:assert/strict';
import vm from 'node:vm';
import {readFileSync} from 'node:fs';
const read=file=>readFileSync(new URL(file,import.meta.url),'utf8');
const src=read('app.js'), html=read('index.html');
const entries=[{name:'older.jpg',date:1,album:'Creek',file:{type:'image/jpeg'},star:true},{name:'new.mp4',date:6000,album:'City',file:{type:'video/mp4'}}];
const lib=vm.runInNewContext(src.slice(0,src.indexOf('function element'))+';({select,allowed,record,normalizeMedia})',{File});
test('timeline and filters',()=>{
 assert.equal(lib.select(entries,'Photos','')[0].name,'new.mp4');
 assert.equal(lib.select(entries,'Photos','CREEK')[0].name,'older.jpg');
 assert.equal(lib.select(entries,'Favorites','').length,1);
 assert.equal(lib.select(entries,'Videos','new').length,1);
 assert.equal(lib.select(entries,'Albums','1970-01-01').length,2);
 assert.equal(lib.select(entries,'Favorites','new').length,0);
});
test('no executable imports or stored URLs',()=>{
 for(const type of ['image/svg+xml','text/html','application/zip',''])assert.ok(!lib.allowed.test(type));
 for(const type of ['image/png','image/jpeg','video/mp4'])assert.ok(lib.allowed.test(type));
 assert.equal(lib.record({url:'blob:',file:1}).url,undefined);
});
test('fixed shell and no upload code',()=>{
 assert.match(html,/connect-src 'none'/);
 assert.doesNotMatch(src,/fetch\(|XMLHttpRequest|sendBeacon|innerHTML|https?:/);
 for(const [,id] of src.matchAll(/\$\('([^']+)'\)/g))assert.ok(html.includes('id="'+id+'"'),id);
 const manifest=JSON.parse(read('manifest.webmanifest'));assert.equal(manifest.scope,'./');
 const events={};
 vm.runInNewContext(read('sw.js'),{URL,self:{location:{href:'https://example.org/infinity-photos/sw.js'},addEventListener:(k,v)=>events[k]=v}});
 for(const url of ['https://example.org/private','blob:private','https://example.org/infinity-photos/photo.jpg'])
  events.fetch({request:{method:'GET',url},respondWith:()=>assert.fail()});
});

test('Android missing MIME metadata',async()=>{
 const bytes=new Uint8Array([137,80,78,71,13,10,26,10,0,0]);
 const original=new File([bytes],'Screenshot.png',{
  lastModified:1234
 });
 const result=await lib.normalizeMedia(original);
 assert.equal(result.type,'image/png');
 assert.equal(result.name,original.name);
 assert.equal(result.lastModified,1234);
 assert.deepEqual(
  new Uint8Array(await result.arrayBuffer()),bytes
 );
 assert.equal(original.type,'');
});
test('unknown and executable media remain rejected',async()=>{
 for(const type of ['', 'text/html','image/svg+xml']){
  const file=new File(['<script>bad</script>'],'fake.png',{type});
  assert.equal(await lib.normalizeMedia(file),null);
 }
});
test('generic JPEG metadata is normalized',async()=>{
 const file=new File(
  [new Uint8Array([255,216,255,224])],
  'Camera.jpg',{type:'application/octet-stream'}
 );
 const result=await lib.normalizeMedia(file);
 assert.equal(result.type,'image/jpeg');
});
