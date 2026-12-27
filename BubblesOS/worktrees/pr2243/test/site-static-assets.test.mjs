import test from 'node:test';
import assert from 'node:assert/strict';
import {mkdtemp,readFile,writeFile,mkdir,rm,symlink} from 'node:fs/promises';
import {tmpdir} from 'node:os';
import {join} from 'node:path';
import {execFileSync} from 'node:child_process';
import {buildSiteStaticAssets} from '../scripts/build-site-static-assets.mjs';

const repoRoot=new URL('../',import.meta.url).pathname;
const worker=await readFile(new URL('../workers/quantaphi-site/worker.js',import.meta.url),'utf8');
async function fixture(){
 const base=await mkdtemp(join(tmpdir(),'qp-static-'));
 const root=join(base,'source');await mkdir(join(root,'workers/quantaphi-site'),{recursive:true});
 await writeFile(join(root,'workers/quantaphi-site/worker.js'),worker);
 await writeFile(join(root,'index.html'),'<!doctype html><html><head><title>QuantaPhi</title><link rel="canonical" href="https://quantaphi.org/"><link rel="stylesheet" href="/public.css"></head><body><img src="/public.png"><img src="/linked.png"><img src="/.private/photo.png"><script type="module" src="/public.mjs"></script><script src="/wallet-runtime.js"></script><script src="/apk-downloads.js"></script><a href="/private.html">Private</a></body></html>');
 await writeFile(join(root,'public.css'),'body{color:black}');
 await writeFile(join(root,'public.mjs'),'import "./dependency.mjs";globalThis.site="https://www-infinity4.github.io/QuantaPhi/";');
 await writeFile(join(root,'dependency.mjs'),'globalThis.photo="./dependency.webp";');
 await writeFile(join(root,'public.png'),'pinned image bytes');
 await writeFile(join(root,'dependency.webp'),'dependency image bytes');
 await writeFile(join(root,'wallet-runtime.js'),'private owner session fixture');
 await writeFile(join(root,'apk-downloads.js'),'historically pinned fixture');
 await writeFile(join(root,'private.html'),'not an admitted asset');
 await symlink('private.html',join(root,'linked.png'));
 await mkdir(join(root,'.private'));await writeFile(join(root,'.private/photo.png'),'never published');
 execFileSync('git',['init','-q'],{cwd:root});
 execFileSync('git',['add','.'],{cwd:root});
 execFileSync('git',['-c','user.name=Fixture','-c','user.email=fixture@example.invalid','commit','-qm','Pinned public fixture'],{cwd:root});
 return {base,root,output:join(base,'stage')};
}

test('static candidate admits pinned public dependencies without network, private pages or symlinks',async()=>{
 const f=await fixture();
 try{
  const result=await buildSiteStaticAssets({repoRoot:f.root,output:f.output});
  assert.deepEqual(result.assets.map(x=>x.path).sort(),['/dependency.webp','/public.png']);
  assert.equal(await readFile(join(f.output,'assets/public.png'),'utf8'),'pinned image bytes');
  assert.ok(result.excluded.some(x=>x.path==='/wallet-runtime.js'&&x.reason==='private_or_dynamic_path'));
  assert.ok(result.excluded.some(x=>x.path==='/apk-downloads.js'&&x.reason==='source_pin_or_routing'));
  assert.ok(result.excluded.some(x=>x.path==='/linked.png'&&x.reason==='not_regular_tracked_asset'));
  assert.ok(result.excluded.some(x=>x.path==='/.private/photo.png'&&x.reason==='private_or_dynamic_path'));
  assert.ok(result.excluded.some(x=>x.path==='/index.html'&&x.reason==='source_pin_or_routing'));
  assert.equal(result.productionVerified,false);
  assert.equal(result.networkRequests,0);
 }finally{await rm(f.base,{recursive:true,force:true})}
});

test('static candidate reads the exact commit and refuses to overwrite an existing stage',async()=>{
 const f=await fixture();
 try{
  const expected=execFileSync('git',['rev-parse','HEAD'],{cwd:f.root,encoding:'utf8'}).trim();
  await writeFile(join(f.root,'public.png'),'UNFINISHED OWNER WORK');
  const result=await buildSiteStaticAssets({repoRoot:f.root,output:f.output,sourceRef:expected});
  assert.equal(result.sourceSha,expected);
  assert.equal(await readFile(join(f.output,'assets/public.png'),'utf8'),'pinned image bytes');
  assert.equal(await readFile(join(f.root,'public.png'),'utf8'),'UNFINISHED OWNER WORK');
  await assert.rejects(buildSiteStaticAssets({repoRoot:f.root,output:f.output}),/EEXIST/);
 }finally{await rm(f.base,{recursive:true,force:true})}
});

test('partial configuration keeps unknown paths on existing Worker and preserves host redirects',async()=>{
 const f=await fixture();
 try{
  await buildSiteStaticAssets({repoRoot:f.root,output:f.output});
  const config=JSON.parse(await readFile(join(f.output,'assets-config.json'),'utf8'));
  assert.equal(config.assets.run_worker_first,false);
  assert.equal(config.assets.not_found_handling,'none');
  assert.equal(config.assets.html_handling,'none');
  assert.deepEqual(Object.keys(config),['assets']);
  const headers=await readFile(join(f.output,'assets/_headers'),'utf8');
  assert.match(headers,/X-Content-Type-Options: nosniff/);
  assert.match(headers,/Cache-Control: no-cache, max-age=0, must-revalidate/);
  const redirects=await readFile(join(f.output,'assets/_redirects'),'utf8');
  assert.match(redirects,/https:\/\/www.quantaphi.org\/\* https:\/\/quantaphi.org\/:splat 308/);
 }finally{await rm(f.base,{recursive:true,force:true})}
});

test('real QuantaPhi homepage assets produce a bounded manifest and preserve legacy source pins',async()=>{
 const base=await mkdtemp(join(tmpdir(),'qp-static-real-'));
 try{
  const result=await buildSiteStaticAssets({repoRoot,output:join(base,'stage')});
  assert.ok(result.assets.length>=1);
  assert.ok(result.excluded.some(x=>x.path==='/oracle-interface.css'&&x.reason==='source_pin_or_routing'));
  assert.ok(result.assets.every(x=>/\.(?:png|jpe?g|webp|gif|svg|ico|woff2?)$/i.test(x.path)));
  for(const path of ['/index.html','/robot-directions.js','/walmart-card.mjs','/oracle-card-deck.js'])
   assert.ok(result.excluded.some(x=>x.path===path&&x.reason==='source_pin_or_routing'),path);
  assert.ok(result.assets.every(x=>!/^\/(?:workers|work|test|scripts|tools|android|api|v1)\//.test(x.path)));
  assert.equal(result.assets.some(x=>x.path==='/bubbles.html'),false);
  assert.equal(result.assets.some(x=>/wallet|auth|account|session|credential/i.test(x.path)),false);
  assert.ok(result.totalBytes<20*1024*1024);
 }finally{await rm(base,{recursive:true,force:true})}
});
