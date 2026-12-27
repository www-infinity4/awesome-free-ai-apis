// Build-only candidate for the EXISTING quantaphi-site Worker. No network,
// package install, DNS, account, database, binding, billing or deployment writes.
import {execFileSync} from 'node:child_process';
import {mkdir,writeFile} from 'node:fs/promises';
import {resolve,dirname} from 'node:path';
import {createHash} from 'node:crypto';
import {fileURLToPath} from 'node:url';
import vm from 'node:vm';

const ORIGIN='https://quantaphi.org';
const PRIVATE=/(?:^|[\/_.-])(?:wallet|auth|accounts?|sessions?|credentials?|secrets?|tokens?|connections?|signin|private|backup|internal)(?:[\/_.-]|$)|(?:^|\/)\.|^\/(?:workers|work|test|scripts|tools|docs|android|services|api|v1|downloads|profile)(?:\/|$)/i;
const ALLOWED=/\.(?:js|mjs|css|png|jpe?g|webp|gif|svg|ico|woff2?)$/i;
const hash=bytes=>createHash('sha256').update(bytes).digest('hex');
const maxFileBytes=5*1024*1024,maxAssets=500,maxTotalBytes=20*1024*1024;
function git(root,args,encoding='utf8'){
 return execFileSync('git',args,{cwd:root,encoding,maxBuffer:8*1024*1024,stdio:['ignore','pipe','pipe']});
}
function publicPath(value,base='/index.html'){
 if(typeof value!=='string'||value.length>800||/[\x00-\x1f\\]/.test(value)||value.split(/[?#]/)[0].split('/').includes('..'))return null;
 let url;try{url=new URL(value.replaceAll('&amp;','&'),new URL(base,ORIGIN))}catch{return null}
 if(url.origin!==ORIGIN||url.username||url.password)return null;
 if(!/^\/[a-z0-9_./-]+$/i.test(url.pathname)||url.pathname.includes('..'))return null;
 return url.pathname;
}
function dependencies(text,path){
 const values=[];
 if(/\.html$/.test(path)){
  // Admission follows assets actually loaded by the public page, not links
  // to other pages or a recursive repository traversal.
  for(const tag of text.matchAll(/<(?:script|link|img)\b[^>]*>/gi)){
   const value=/\b(?:src|href)\s*=\s*["']([^"']+)["']/i.exec(tag[0])?.[1];
   if(value)values.push(value);
  }
 }else if(/\.(?:m?js)$/.test(path)){
  for(const match of text.matchAll(/\b(?:import|export)\s+(?:[^;\n]*?\s+from\s*)?["']([^"']+)["']|\bimport\s*\(\s*["']([^"']+)["']\s*\)/g))
   values.push(match[1]||match[2]);
  for(const match of text.matchAll(/["']([^"'\n]+\.(?:png|jpe?g|webp|gif|svg|ico|woff2?)(?:\?[^"'\n]*)?)["']/gi))values.push(match[1]);
 }else if(/\.css$/.test(path)){
  for(const match of text.matchAll(/url\(\s*["']?([^\s)'";]+)["']?\s*\)|@import\s+["']([^"']+)["']/g))
   values.push(match[1]||match[2]);
 }
 return values.map(value=>publicPath(value,path)).filter(Boolean);
}
function helpers(source){
 // Reuse the checked-in gateway's exact pure rewrite and source-selection
 // rules. A new unhandled import fails rather than skipping arbitrary code.
 const standalone=source.replace(/^import \{videoAPI\} from '.\/video-api\.mjs';\s*/,'')
  .replace('export default','globalThis.worker=');
 if(/^\s*(?:import|export)\b/m.test(standalone))throw Error('unhandled_gateway_module');
 const scope={URL,Request,Response,Headers,AbortController,setTimeout,clearTimeout};
 vm.runInNewContext(standalone+'\nglobalThis.staticBuild={routeFor,rewriteSuiteText,EDGE_VERSION};',scope,{timeout:1000});
 const routing=source.split('\n').filter(line=>/^  const (?:repairRef|newQuantaRelease|newOctavesRelease|requestFlowRelease|chatRepairRelease|signinRelease|accountRelease|sourceRef) =/.test(line)).join('\n');
 if(!routing.includes('const sourceRef ='))throw Error('source_selection_not_found');
 const sourceRef=new Function('route','incoming',routing+';return sourceRef;');
 const versions=[...new Set([...source.matchAll(/["'](20\d{6}-[a-z0-9_-]+)["']/gi)].map(x=>x[1]))];
 return {...scope.staticBuild,sourceRef,versions};
}

export async function buildSiteStaticAssets({repoRoot=resolve(dirname(fileURLToPath(import.meta.url)),'..'),sourceRef='HEAD',output}={}){
 if(!output)throw Error('new_output_directory_required');
 if(sourceRef!=='HEAD'&&!/^[a-f0-9]{40}$/.test(sourceRef))throw Error('exact_source_commit_required');
 const root=resolve(repoRoot),destination=resolve(output);
 if(destination===root)throw Error('source_output_alias');
 const sourceSha=git(root,['rev-parse','--verify','--end-of-options',sourceRef+'^{commit}']).trim();
 if(!/^[a-f0-9]{40}$/.test(sourceSha))throw Error('source_commit_unverified');
 const tree=new Map(git(root,['ls-tree','-r','-z',sourceSha]).split('\0').filter(Boolean).map(line=>{
  const [meta,path]=line.split('\t');const [mode,type,sha]=meta.split(' ');return [path,{mode,type,sha}];
 }));
 const read=path=>{
  const entry=tree.get(path);
  if(!entry||entry.type!=='blob'||!['100644','100755'].includes(entry.mode))return null;
  const size=Number(git(root,['cat-file','-s',entry.sha]).trim());
  if(!Number.isSafeInteger(size)||size>maxFileBytes)throw Error('asset_size_limit');
  return git(root,['cat-file','blob',entry.sha],null);
 };
 const worker=read('workers/quantaphi-site/worker.js');
 const home=read('index.html');
 if(!worker||!home)throw Error('pinned_gateway_and_home_required');
 const h=helpers(worker.toString('utf8'));
 // Text and share artwork must select current main for ALL existing version
 // selectors; query pins cannot be represented by asset-first routing.
 // Other binary files already read the unversioned public Pages origin.
 const invariant=path=>['',...h.versions].every(v=>{
  const incoming=new URL(path,ORIGIN);if(v)incoming.searchParams.set('v',v);
  const route=h.routeFor(incoming);
  const needsRef=/\.(?:html|js|mjs|css)$/.test(path)||path.startsWith('/assets/share/');
  return route.repo==='QuantaPhi'&&route.sourcePath===path&&(!needsRef||h.sourceRef(route,incoming)==='main');
 });
 const queued=dependencies(home.toString('utf8'),'/index.html'),seen=new Set(),admitted=[],excluded=[];
 // Root remains explicitly blocked while its legacy query pin exists. This
 // candidate reduces static requests but does not claim home/chat recovery.
 excluded.push({path:'/index.html',reason:invariant('/index.html')?'html_header_review_required':'source_pin_or_routing'});
 while(queued.length){
  const path=queued.shift();if(seen.has(path))continue;seen.add(path);
  if(seen.size>1500)throw Error('dependency_inventory_limit');
  let reason;
  if(PRIVATE.test(path))reason='private_or_dynamic_path';
  else if(!ALLOWED.test(path))reason='unsupported_asset_type';
  else if(!invariant(path))reason='source_pin_or_routing';
  const bytes=!reason||reason==='source_pin_or_routing'?read(path.slice(1)):null;
  // Inspect current public dependency text without serving it. This inventory
  // cannot change an old query pin, import a private path or follow a symlink.
  if(reason==='source_pin_or_routing'&&bytes&&/\.(?:js|mjs|css)$/.test(path))
   queued.push(...dependencies(bytes.toString('utf8'),path));
  if(!reason&&!bytes)reason='not_regular_tracked_asset';
  if(reason){excluded.push({path,reason});continue;}
  const textual=/\.(?:js|mjs|css)$/.test(path);
  const content=textual?Buffer.from(h.rewriteSuiteText(bytes.toString('utf8'))):bytes;
  if(textual)queued.push(...dependencies(content.toString('utf8'),path));
  admitted.push({path,content});
  if(admitted.length>maxAssets||admitted.reduce((n,x)=>n+x.content.length,0)>maxTotalBytes)throw Error('static_candidate_limit');
 }
 // Refuse an existing destination; never clean or overwrite owner artifacts.
 await mkdir(destination,{recursive:false});await mkdir(resolve(destination,'assets'));
 const assets=[];
 for(const {path,content} of admitted.sort((a,b)=>a.path.localeCompare(b.path))){
  const target=resolve(destination,'assets',path.slice(1));
  await mkdir(dirname(target),{recursive:true});await writeFile(target,content,{flag:'wx'});
  assets.push({path,bytes:content.length,sha256:hash(content)});
 }
 const headers='/*\n  Cache-Control: no-cache, max-age=0, must-revalidate\n  X-Content-Type-Options: nosniff\n  x-quantaphi-edge: '+h.EDGE_VERSION+'\n  x-quantaphi-app: QuantaPhi\n';
 const redirects=['www.quantaphi.org','quantaphi.net','www.quantaphi.net']
  .map(host=>'https://'+host+'/* https://quantaphi.org/:splat 308').join('\n')+'\n';
 await writeFile(resolve(destination,'assets/_headers'),headers,{flag:'wx'});
 await writeFile(resolve(destination,'assets/_redirects'),redirects,{flag:'wx'});
 const config={assets:{directory:'./assets',run_worker_first:false,html_handling:'none',not_found_handling:'none'}};
 await writeFile(resolve(destination,'assets-config.json'),JSON.stringify(config,null,2)+'\n',{flag:'wx'});
 const report={schema:'quantaphi-static-candidate/v1',sourceSha,workerSha256:hash(worker),
  scope:'public homepage-linked static resources only',assets,excluded:excluded.sort((a,b)=>a.path.localeCompare(b.path)),
  totalBytes:assets.reduce((n,x)=>n+x.bytes,0),networkRequests:0,productionVerified:false,
  activationBlocked:['Existing Worker version, bindings, routes and security headers require independent parity review.',
   'Legacy query-pinned and private routes remain on the existing Worker. Homepage and signed conversations are not restored by this candidate.']};
 await writeFile(resolve(destination,'manifest.json'),JSON.stringify(report,null,2)+'\n',{flag:'wx'});
 return report;
}

if(process.argv[1]&&fileURLToPath(import.meta.url)===resolve(process.argv[1])){
 const args=process.argv.slice(2);let sourceRef='HEAD',output;
 for(let i=0;i<args.length;i++){
  if(args[i]==='--output')output=args[++i];
  else if(args[i]==='--source')sourceRef=args[++i];
  else throw Error('usage: node scripts/build-site-static-assets.mjs --output NEW_DIRECTORY [--source EXACT_SHA]');
 }
 const r=await buildSiteStaticAssets({sourceRef,output});
 console.log(JSON.stringify({sourceSha:r.sourceSha,assets:r.assets.length,totalBytes:r.totalBytes,excluded:r.excluded.length,networkRequests:0,productionVerified:false}));
}
