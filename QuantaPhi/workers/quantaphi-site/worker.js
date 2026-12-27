import {videoAPI} from './video-api.mjs';
const EDGE_VERSION = 'quantaphi-org-service-20261029-housing-v15';
const CANONICAL_ORIGIN = 'https://quantaphi.org';
// Static public crawler documents, independent of GitHub at request time.
// These strings must match the root repository files exactly.
const PUBLIC_CRAWLER_FILES = Object.freeze({
 '/robots.txt': 'User-agent: *\nAllow: /\n\nSitemap: https://quantaphi.org/sitemap.xml\n',
 '/ads.txt': 'google.com, pub-4614831062084491, DIRECT, f08c47fec0942fa0\n'
});
const APPS = [
 { slug: '/infinity-phi/', aliases: ['/infinity/', '/InfinityPhi/', '/Infinity-Phi/'], repo: 'C13b0' },
 { slug: '/omni-phi/', aliases: ['/omni/', '/OmniPhi/'], repo: 'Omni-Phi' },
 { slug: '/news-phi/', aliases: ['/news/', '/NewsPhi/'], repo: 'News-Phi' },
 { slug: '/web-phi/', aliases: ['/web/', '/WebPhi/'], repo: 'Web-Phi' },
 { slug: '/builder-reserve/', aliases: ['/builder/', '/BuilderReserve/'], repo: 'Builder-Reserve' },
 { slug: '/infinity-radio/', aliases: ['/radio/', '/InfinityRadio/'], repo: 'Alien-Radio' },
 { slug: '/omni-tv/', aliases: ['/tv/', '/OmniTV/'], repo: 'Omni-TV' },
 { slug: '/alien-coin/', aliases: ['/alien/', '/AlienCoin/'], repo: 'Alien-Coin' },
 { slug: '/bitcoin-crusher/', aliases: ['/crusher/', '/BitcoinCrusher/'], repo: 'Bitcoin-Crusher' },
 { slug: '/oracle-octaves/', aliases: ['/octaves/'], repo: 'Oracle-Octaves' },
 { slug: '/mckee-coins/', aliases: ['/coins/', '/McKeeCoins/'], repo: 'Mckee-Coins-Inc' },
 { slug: '/shoplc/', aliases: ['/shop/'], repo: 'ShopLC' },
 { slug: '/starquest/', aliases: ['/StarQuest/'], repo: 'StarQuest', sourceRoot: '/mlb-watch' }
];
const SUPPORT_REPOS=[
 {prefix:'/TV-Database/',repo:'TV-Database'},
 {prefix:'/Mint-For-Infinity/',repo:'Mint-For-Infinity'},
 {prefix:'/Control-Phi/',repo:'Control-Phi'},
 {prefix:"/Hermit-TV/",repo:"Hermit-TV"},
 {prefix:"/Star-Launcher/",repo:"Star-Launcher"},
 {prefix:"/HBO/",repo:"HBO"},
 {prefix:"/Starz/",repo:"Starz"},
 {prefix:"/Cinemax/",repo:"Cinemax"},
 {prefix:"/Showtime/",repo:"Showtime"},
 {prefix:"/Encore/",repo:"Encore"},
 {prefix:"/Cartoon-Network/",repo:"Cartoon-Network"},
 {prefix:"/WGN/",repo:"WGN"},
 {prefix:"/TNT/",repo:"TNT"},
 {prefix:"/NBC/",repo:"NBC"},
 {prefix:"/FOX/",repo:"FOX"},
 {prefix:"/FX/",repo:"FX"},
 {prefix:"/Nickelodeon/",repo:"Nickelodeon"},
 {prefix:"/FSN/",repo:"FSN"},
 {prefix:"/ESPN/",repo:"ESPN"},
 {prefix:"/MTV/",repo:"MTV"},
 {prefix:"/VH1/",repo:"VH1"},
 {prefix:"/AMC/",repo:"AMC"},
 {prefix:"/Disney/",repo:"Disney"},
 {prefix:"/USA/",repo:"USA"},
 {prefix:"/Comedy-Central/",repo:"Comedy-Central"},
 {prefix:"/BET/",repo:"BET"},
 {prefix:"/Discovery/",repo:"Discovery"},
 {prefix:"/Nintendo-TV/",repo:"Nintendo-TV"},
 {prefix:"/Chiller/",repo:"Chiller"},
 {prefix:"/TBS/",repo:"TBS"},
 {prefix:"/ABC/",repo:"ABC"},
 {prefix:"/CBS/",repo:"CBS"},
 {prefix:"/PBS/",repo:"PBS"},
 {prefix:"/History-Channel/",repo:"History-Channel"},
 {prefix:"/CNN/",repo:"CNN"},
 {prefix:"/Trump-TV/",repo:"Trump-TV"},
 {prefix:"/ShopLC/",repo:"ShopLC"},
 {prefix:"/Ozzy-TV/",repo:"Ozzy-TV"},
 {prefix:"/CCR-TV/",repo:"CCR-TV"},
 {prefix:"/Motor-TV/",repo:"Motor-TV"},
 {prefix:"/Physics-TV/",repo:"Physics-TV"},
 {prefix:"/Adventure-TV/",repo:"Adventure-TV"},
 {prefix:"/Trigger-TV/",repo:"Trigger-TV"},
 {prefix:"/Time-Surfers/",repo:"Time-Surfers"},
 {prefix:"/Syncord/",repo:"Syncord"},
 {prefix:"/Astraflix/",repo:"Astraflix"},
 {prefix:"/Vintech/",repo:"Vintech"},
 {prefix:"/Flix-Blender/",repo:"Flix-Blender"},
 {prefix:"/Abstractia-/",repo:"Abstractia-"},
 {prefix:"/Animasync/",repo:"Animasync"},
 {prefix:"/SeekSync/",repo:"SeekSync"}
];
const RAW_TYPES = {
 html: 'text/html; charset=utf-8', js: 'application/javascript; charset=utf-8', mjs: 'application/javascript; charset=utf-8',
 css: 'text/css; charset=utf-8', json: 'application/json; charset=utf-8',
 svg: 'image/svg+xml', png: 'image/png', jpg: 'image/jpeg', jpeg: 'image/jpeg',
 webp: 'image/webp', ico: 'image/x-icon', txt: 'text/plain; charset=utf-8', xml: 'application/xml; charset=utf-8',
 woff: 'font/woff', woff2: 'font/woff2'
};
const appByIncomingPath = path => APPS.find(app => [app.slug, ...app.aliases].some(prefix => path === prefix.slice(0, -1) || path.startsWith(prefix)));
const OMNI_SUBROUTES=['build','overview','images','video','audio','structured','cards','code','create','ecosystem','share','share-card'];
const INFINITY_SUBROUTES=['wallet','profile','history','business','research','phi'];
const routeFor = incoming => {
 let path = incoming.pathname;
 // Next Link can add its base path a second time to an already rooted URL.
 if (/^\/infinity-phi\/infinity-phi(?:\/|$)/.test(path))
  return {redirect:path.replace(/^\/infinity-phi\/infinity-phi(?:\/|$)/,'/infinity-phi/')+incoming.search};
 if (path.startsWith('/StarQuest/mlb-watch/')) return {redirect: '/starquest/' + path.slice('/StarQuest/mlb-watch/'.length) + incoming.search};
 if (path.startsWith('/starquest/mlb-watch/')) return {redirect: '/starquest/' + path.slice('/starquest/mlb-watch/'.length) + incoming.search};
 const first=path.split('/').filter(Boolean)[0]||'';
 if(OMNI_SUBROUTES.includes(first)){
  return {redirect:'/omni-phi'+path+(path==='/' + first?'/':'')+incoming.search};
 }
 if(INFINITY_SUBROUTES.includes(first)){
  if(path==='/' + first)return {redirect:path+'/'};
  return {repo:'C13b0',sourcePath:path.endsWith('/')?path+'index.html':path,publicPath:path};
 }
 // Shared Oracle interface now belongs to QuantaPhi's tested main stylesheet.
 if (path === '/QuantaPhi' || path === '/QuantaPhi/' || path === '/QuantaPhi/index.html') return { redirect: '/' + incoming.search };
 if (path === '/' || path === '/index.html') return { repo: 'QuantaPhi', sourcePath: '/index.html', publicPath: '/' };
 for (const guide of ['/continuitybuilder', '/avatarai']) {
  const sourcePath = guide + '/index.html';
  if (path === guide || path === guide + '/' || path === sourcePath) return { repo: 'QuantaPhi', sourcePath, publicPath: guide };
 }
 for (const section of ['directory','studio','pixie','bubbles-agent-workshop']) {
  if(path==='/'+section)return {redirect:'/'+section+'/'+incoming.search};
  if(path.startsWith('/'+section+'/'))return {repo:'QuantaPhi',sourcePath:path.endsWith('/')?path+'index.html':path,publicPath:path};
 }
 if (path === '/story') return { redirect: '/story/' + incoming.search };
 if (path === '/storybook/' || path === '/storybook/index.html') return { repo: 'QuantaPhi', sourcePath: '/storybook/index.html', publicPath: '/storybook/' };
 if (path === '/story/' || path === '/story/index.html') return { repo: 'QuantaPhi', sourcePath: '/story/index.html', publicPath: '/story/' };
 if (path === '/platinum') return { redirect: '/platinum/' + incoming.search };
 if (path === '/platinum/' || path === '/platinum/index.html') return { repo: 'QuantaPhi', sourcePath: '/platinum/index.html', publicPath: '/platinum/' };
 if (path === '/wireless') return { redirect: '/wireless/' + incoming.search };
 if (path === '/wireless/' || path === '/wireless/index.html') return { repo: 'QuantaPhi', sourcePath: '/wireless/index.html', publicPath: '/wireless/' };
 if (path === '/cellular') return { redirect: '/cellular/' + incoming.search };
 if (path === '/cellular/' || path === '/cellular/index.html') return { repo: 'QuantaPhi', sourcePath: '/cellular/index.html', publicPath: '/cellular/' };
 if (path === '/phone') return { redirect: '/phone/' + incoming.search };
 if (/^\/phone\/n\/[1-9][0-9]{7,14}\/?$/.test(path)) return { repo: 'QuantaPhi', sourcePath: '/phone/index.html', publicPath: path };
 if (/^\/phone\/[a-z][a-z0-9-]{2,25}\/?$/.test(path) || path === '/phone/' || path === '/phone/index.html') return { repo: 'QuantaPhi', sourcePath: '/phone/index.html', publicPath: path };
 if (path === '/page') return { redirect: '/page/' + incoming.search };
 if (path === '/page/' || path === '/page/index.html') return { repo: 'QuantaPhi', sourcePath: '/page/index.html', publicPath: '/page/' };
 if (path === '/learn') return { redirect: '/learn/' };
 if (path.startsWith('/learn/')) return { repo: 'QuantaPhi', sourcePath: path.endsWith('/') ? path + 'index.html' : path, publicPath: path };
 const support=SUPPORT_REPOS.find(item=>path.startsWith(item.prefix));
 if(support){let suffix=path.slice(support.prefix.length);if(!suffix||suffix.endsWith('/'))suffix+='index.html';return {repo:support.repo,sourcePath:'/'+suffix,publicPath:path};}
 const app = appByIncomingPath(path);
 if (app) {
  const matched = [app.slug, ...app.aliases].find(prefix => path === prefix.slice(0, -1) || path.startsWith(prefix));
  if (path === matched.slice(0, -1)) return { redirect: app.slug };
  let suffix = path.slice(matched.length);
  if (!suffix || suffix.endsWith('/')) suffix += 'index.html';
  return { repo: app.repo, sourcePath: (app.sourceRoot || '') + '/' + suffix, publicPath: app.slug + suffix.replace(/index\.html$/, '') };
 }
 const legacy = APPS.find(item => path === '/' + item.repo || path.startsWith('/' + item.repo + '/'));
 if (legacy) {
  const suffix = path.slice(legacy.repo.length + 1).replace(/^\//, '');
  return { redirect: legacy.slug + suffix + incoming.search };
 }
 if (!path.slice(1).includes('/')) return { repo: 'QuantaPhi', sourcePath: path, publicPath: path };
 return { repo: 'QuantaPhi', sourcePath: path, publicPath: path };
};

function decodePublicHtml(value){
 return String(value||'')
  .replace(/<script[\s\S]*?<\/script>/gi,' ')
  .replace(/<style[\s\S]*?<\/style>/gi,' ')
  .replace(/<noscript[\s\S]*?<\/noscript>/gi,' ')
  .replace(/<[^>]+>/g,' ')
  .replace(/&amp;/gi,'&').replace(/&quot;/gi,'"').replace(/&#39;|&apos;/gi,"'")
  .replace(/&nbsp;/gi,' ').replace(/&#(\d+);/g,(_m,n)=>String.fromCharCode(Number(n)))
  .replace(/\s+/g,' ').trim();
}
function allowedIbmUrl(value){
 try{
  const url=new URL(String(value||''));
  const host=url.hostname.toLowerCase();
  if(url.protocol!=='https:'||!(host==='ibm.com'||host.endsWith('.ibm.com')))return null;
  url.hash='';return url;
 }catch{return null}
}
async function readIbmPublicPage(request,incoming){
 const target=allowedIbmUrl(incoming.searchParams.get('url'));
 if(!target)return Response.json({ok:false,error:'invalid_ibm_url'},{status:400,headers:{'Cache-Control':'no-store'}});
 const response=await fetch(target.href,{headers:{'Accept':'text/html,application/xhtml+xml','User-Agent':'QuantaPhi-IBM-Reader/1.0'},redirect:'follow',signal:AbortSignal.timeout(10000)});
 const finalUrl=allowedIbmUrl(response.url);
 if(!response.ok||!finalUrl)return Response.json({ok:false,error:'ibm_page_unavailable'},{status:502,headers:{'Cache-Control':'no-store'}});
 const type=response.headers.get('content-type')||'';
 if(!/text\/html/i.test(type))return Response.json({ok:false,error:'ibm_page_not_html'},{status:415,headers:{'Cache-Control':'no-store'}});
 const html=await response.text();
 const title=(html.match(/<title[^>]*>([\s\S]*?)<\/title>/i)?.[1]||'IBM').replace(/\s+/g,' ').trim().slice(0,240);
 const text=decodePublicHtml(html).slice(0,30000);
 return Response.json({ok:true,title,text,url:finalUrl.href},{headers:{'Cache-Control':'no-store','x-quantaphi-edge':EDGE_VERSION}});
}

const APK_RELEASES={
 bubbles:{tag:'bubbles-preview-current',asset:'Bubbles-Preview5-Android12.apk',title:'Bubbles'},
 site:{tag:'infinity-platinum-preview-current',asset:'Infinity-Platinum-Android12-Preview.apk',title:'Site / Infinity Platinum'}
};
async function publishedApk(kind){
 const config=APK_RELEASES[kind];
 const response=await fetch('https://api.github.com/repos/www-infinity4/QuantaPhi/releases/tags/'+config.tag,{
  headers:{Accept:'application/vnd.github+json','User-Agent':'QuantaPhi-APK-Downloads'},cf:{cacheTtl:60,cacheEverything:true},signal:AbortSignal.timeout(10000)
 });
 if(!response.ok)throw Error('release_unavailable_'+response.status);
 const release=await response.json();
 if(release.draft)throw Error('release_unpublished');
 // Prefer an immutable versioned build: the rolling alias is reused and its
 // label says "Current", so its release metadata cannot identify version 46.
 const ready=(release.assets||[]).filter(item=>item.state==='uploaded'&&item.size>0);
 const versioned=kind==='bubbles'?ready.filter(item=>/^Bubbles-v\d+\.\d+\.\d+-Preview5-Android12\.apk$/.test(item.name)).sort((a,b)=>{
  const av=a.name.match(/Bubbles-v(\d+)\.(\d+)\.(\d+)-/).slice(1).map(Number);
  const bv=b.name.match(/Bubbles-v(\d+)\.(\d+)\.(\d+)-/).slice(1).map(Number);
  return bv[0]-av[0]||bv[1]-av[1]||bv[2]-av[2];
 }):[];
 const asset=versioned[0]||ready.find(item=>item.name===config.asset);
 if(!asset)throw Error('apk_not_published');
 const url=new URL(asset.browser_download_url);
 if(url.origin!=='https://github.com'||url.pathname!=='/www-infinity4/QuantaPhi/releases/download/'+config.tag+'/'+asset.name)throw Error('invalid_asset');
 const version=asset.name.match(/^Bubbles-v(\d+\.\d+\.\d+)-Preview5-Android12\.apk$/)?.[1]||String(asset.label||'').match(/\bv(\d+\.\d+(?:\.\d+)?(?:-[a-z0-9.-]+)?)/i)?.[1]||null;
 return {available:true,name:config.title,filename:asset.name,version,size:asset.size,publishedAt:asset.updated_at||asset.created_at,url:url.href,sha256:asset.digest?.startsWith('sha256:')?asset.digest.slice(7):null};
}
async function apkRoute(request,incoming){
 // Fail closed for Platinum regardless of the old GitHub release asset.
 if(incoming.pathname==='/downloads/site.apk')return new Response('Infinity Platinum APK withdrawn pending security review. Do not install the old preview.',{status:410,headers:{'Content-Type':'text/plain; charset=utf-8','Cache-Control':'no-store'}});
 if(!['GET','HEAD'].includes(request.method))return new Response('Method not allowed',{status:405,headers:{Allow:'GET, HEAD'}});
 if(incoming.pathname==='/api/apk-releases'){
  const result={};
  result.site={available:false,error:'security_hold',message:'Infinity Platinum APK withdrawn pending security review; do not install.'};
  await Promise.all(Object.keys(APK_RELEASES).filter(kind=>kind!=='site').map(async kind=>{try{result[kind]=await publishedApk(kind)}catch(error){result[kind]={available:false,error:String(error.message||'release_unavailable')}}}));
  return Response.json(result,{headers:{'Cache-Control':'no-store'}});
 }
 const kind=incoming.pathname==='/downloads/bubbles.apk'?'bubbles':'site';
 try{
  const release=await publishedApk(kind);
  const downloadUrl=new URL(release.url);downloadUrl.searchParams.set('published',release.publishedAt);
  const upstream=await fetch(downloadUrl.href,{method:request.method,signal:AbortSignal.timeout(20000)});
  if(!upstream.ok)throw Error('download_unavailable');
  const headers=new Headers({'Content-Type':'application/vnd.android.package-archive','Content-Disposition':'attachment; filename="'+(release.filename||APK_RELEASES[kind].asset)+'"','Cache-Control':'no-store','X-Content-Type-Options':'nosniff'});
  if(upstream.headers.get('Content-Length'))headers.set('Content-Length',upstream.headers.get('Content-Length'));
  return new Response(request.method==='HEAD'?null:upstream.body,{headers});
 }catch{return new Response('The latest APK is unavailable. Please retry shortly.',{status:503,headers:{'Cache-Control':'no-store','Retry-After':'30'}})}
}

async function getUpstream(url, request, headers, timeoutMs = 10000) {
 const controller = new AbortController();
 const timer = setTimeout(() => controller.abort(), timeoutMs);
 try {
  return await fetch(new Request(url, {
   method: request.method, headers, redirect: 'manual', signal: controller.signal,
   body: ['GET', 'HEAD'].includes(request.method) ? undefined : request.body
  }));
 } finally { clearTimeout(timer); }
}

// Preserve a last-known-good PUBLIC homepage at each Cloudflare edge location.
// This cache is restricted to static homepage HTML: never cache authenticated,
// wallet, account, API, or personalized requests.
const VERIFIED_HOME_CACHE_KEY = new Request('https://quantaphi.org/__qp-edge/verified-home-v1');
function isVerifiedHomepageHtml(html) {
 return /<!doctype html>/i.test(html) &&
  /<html\b/i.test(html) &&
  /<title>QuantaPhi\b/i.test(html) &&
  /<link rel="canonical" href="https:\/\/quantaphi\.org\/"/i.test(html) &&
  /<\/html>/i.test(html);
}
async function storeVerifiedHomepage(html, ctx) {
 const cache = globalThis.caches?.default;
 if (!cache || !isVerifiedHomepageHtml(html)) return;
 const headers = new Headers({
  'Content-Type': 'text/html; charset=utf-8',
  'Cache-Control': 'public, max-age=604800',
  'X-Content-Type-Options': 'nosniff',
  'x-quantaphi-app': 'QuantaPhi',
  'x-quantaphi-edge': EDGE_VERSION
 });
 try {
  const write = cache.put(VERIFIED_HOME_CACHE_KEY, new Response(html, {status:200, headers}));
  if (ctx?.waitUntil) ctx.waitUntil(write.catch(() => {}));
  else await write;
 } catch {}
}
async function loadVerifiedHomepage(request) {
 if (!['GET', 'HEAD'].includes(request.method)) return null;
 try {
  const cache = globalThis.caches?.default;
  const saved = await cache?.match(VERIFIED_HOME_CACHE_KEY);
  if (!saved || saved.status !== 200 ||
      !/^text\/html/i.test(saved.headers.get('Content-Type') || '')) return null;
  const html = await saved.text();
  if (!isVerifiedHomepageHtml(html)) return null;
  const headers = new Headers(saved.headers);
  headers.set('Cache-Control', 'no-cache, max-age=0, must-revalidate');
  headers.set('x-quantaphi-home-fallback', 'stale-if-error');
  headers.set('x-quantaphi-edge', EDGE_VERSION);
  return new Response(request.method === 'HEAD' ? null : html, {status:200, headers});
 } catch { return null; }
}


// GA4 measures browser activity, not raw Cloudflare request counts.
// Instrument only successful public HTML. Never send URLs with query tokens,
// text inputs, account details, wallet routes, or private housing submissions.
const QP_GA4_ID = 'G-JXQKLVZQT1';
const QP_GA4_PRIVATE_PATH = /(?:^|\/)(?:api|admin|account|accounts|auth|callback|login|logout|signin|sign-in|wallet|profile|checkout|payment|payments|recovery|settings|phone|health|housing|housing-help|disability-housing)(?:[/.]|$)|\/bubbles-(?:account|auth|signin|connection|setting|profile|wallet)[a-z0-9-]*\.(?:html|htm)$/i;
function instrumentPublicGa4(html, request, headers) {
 const url = new URL(request.url);
 if (request.method !== 'GET' || url.hostname !== 'quantaphi.org' ||
     QP_GA4_PRIVATE_PATH.test(url.pathname) ||
     headers.has('Content-Security-Policy') ||
     /<meta\s+[^>]*http-equiv\s*=\s*["']Content-Security-Policy["']/i.test(html) ||
     !/<head\b[^>]*>/i.test(html) || !/<\/head>/i.test(html) ||
     /<meta\s+[^>]*name\s*=\s*["']robots["'][^>]*noindex/i.test(html) ||
     !/<html\b/i.test(html)) return {html, status:null};
 const existing = /G-JXQKLVZQT1/i.test(html) && /(?:gtag\s*\(|googletagmanager\.com\/gtag)/i.test(html);
 const ga4 = existing ? '' : 
  '<script async data-quantaphi-ga4="sitewide" src="https://www.googletagmanager.com/gtag/js?id='+QP_GA4_ID+'"></script>'+
  '<script data-quantaphi-ga4="config">'+
  'window.dataLayer=window.dataLayer||[];window.gtag=window.gtag||function(){dataLayer.push(arguments);};'+
  "gtag('js',new Date());"+
  "gtag('config','G-JXQKLVZQT1',{page_location:location.origin+location.pathname,allow_google_signals:false,allow_ad_personalization_signals:false});"+
  '</script>';
 const clicks = html.includes('data-quantaphi-clicks=') ? '' :
  '<script data-quantaphi-clicks="v1">'+
  "document.addEventListener('click',function(event){"+
  "if(!event.isTrusted||!event.target||typeof event.target.closest!=='function')return;"+
  "var t=event.target.closest('a,button,[role=\"button\"]');"+
  "if(!t||t.closest('form,[data-analytics-ignore]'))return;"+
  "if(typeof window.gtag==='function')window.gtag('event','quanta_click',"+
  "{interaction_kind:t.tagName==='A'?'link':'button',page_location:location.origin+location.pathname,page_path:location.pathname});"+
  '},true);'+
  '</script>';
 return {html:html.replace(/<head\b[^>]*>/i, match=>match+'\n'+ga4+clicks),status:existing?'existing':'installed'};
}

function rewriteSuiteText(text) {
 // Preserve inline Crusher behavior even while the page origin serves older HTML.
 if(text.includes('id="quanta-inline-crusher"')){
  text=text.replace('<a class="bodyShoe left bitcoinCrusherShoe" id="bitcoinCrusherShoe" href="/bitcoin-crusher/"','<button type="button" class="bodyShoe left bitcoinCrusherShoe" id="bitcoinCrusherShoe"').replace('▶ Play here</small></span></a>','▶ Play here</small></span></button>');
  text=text.replace("  event?.preventDefault();\n  const opening=wrap.hidden;","  event?.preventDefault();\n  event?.stopImmediatePropagation();\n  const opening=wrap.hidden;").replace(" foot.addEventListener('click',show);"," foot.addEventListener('click',show,true);");
 }

 // This bridge must execute on the old storage origin. It authenticates
 // postMessage replies against that origin, so suite navigation rewriting
 // must never move the bridge itself to quantaphi.org.
 const bridgeUrl='https://www-infinity4.github.io/QuantaPhi/wallet-link.html';
 text=text.split(bridgeUrl).join('__QUANTAPHI_STORAGE_BRIDGE__');
 text=text.split('https://www-infinity4.github.io/Infinity-Phi/').join(CANONICAL_ORIGIN + '/infinity-phi/');
 text=text.split('https://www-infinity4.github.io/Infinity-Phi').join(CANONICAL_ORIGIN + '/infinity-phi');
 for(const support of SUPPORT_REPOS){
  text=text.split('https://www-infinity4.github.io/'+support.repo+'/').join(CANONICAL_ORIGIN+support.prefix);
 }
 for (const app of APPS) {
  const github = 'https://www-infinity4.github.io/' + app.repo;
  text = text.split(github + '/').join(CANONICAL_ORIGIN + app.slug);
  text = text.split(github).join(CANONICAL_ORIGIN + app.slug.slice(0, -1));
  text = text.split('/' + app.repo + '/').join(app.slug);
  text = text.split('/' + app.repo).join(app.slug.slice(0, -1));
 }
 text = text.split('https://www-infinity4.github.io/QuantaPhi/').join(CANONICAL_ORIGIN + '/');
 return text.split('__QUANTAPHI_STORAGE_BRIDGE__').join(bridgeUrl);
}
// Social crawlers do not execute the browser app. Render topic metadata on the edge.
// Card shares render their original image, never the generic site banner.
function qpShareEscape(value) {
 return String(value || '').replace(/[&<>"']/g, ch => ({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[ch]));
}
function qpSharePlain(value, max) {
 return String(value || '').replace(/[\x00-\x1f\x7f]/g,' ').replace(/\s+/g,' ').trim().slice(0,max);
}
function qpShareImage(value) {
 try {
  const url=new URL(String(value || ''));
  const imageCDN=(['lsco.scene7.com','lscoglobal.scene7.com'].includes(url.hostname) && url.pathname.startsWith('/is/image/')) ||
   (url.hostname==='img.guess.com' && url.pathname.startsWith('/image/upload/'));
   if(url.protocol!=='https:' || url.username || url.password || url.port || url.href.length>1600 || /\.(?:svg|html|js)$/i.test(url.pathname) || (!/\.(?:png|jpe?g|webp|gif)$/i.test(url.pathname) && !imageCDN)) return '';
  if(['localhost','127.0.0.1','0.0.0.0','::1'].includes(url.hostname) || url.hostname.endsWith('.local')) return '';
  return url.href;
 }catch{return ''}
}
function qpShareResponse(incoming) {
 const search=qpSharePlain(incoming.searchParams.get('q'),320);
 const title=qpSharePlain(incoming.searchParams.get('title'),160) || search || 'QuantaPhi AI Research';
 const summary=qpSharePlain(incoming.searchParams.get('text'),450) || 'Discover original research, surprising stories, images, video and sound with QuantaPhi.';
 const kind=qpSharePlain(incoming.searchParams.get('kind'),30) || 'research';
 const customImage=qpShareImage(incoming.searchParams.get('image'));
 const image=customImage;
 const destination=new URL('/',CANONICAL_ORIGIN);
 if(search)destination.searchParams.set('q',search);
 destination.hash='result';
 const provided=qpSharePlain(incoming.searchParams.get('dest'),1800);
 if(provided) {
  try{const next=new URL(provided,CANONICAL_ORIGIN);if(next.origin===CANONICAL_ORIGIN && !next.pathname.startsWith('/q-share')){destination.pathname=next.pathname;destination.search=next.search;destination.hash=next.hash;}}
  catch {}
 }
 const canonical=new URL(incoming);canonical.hash='';
 const tags=[
  '<!doctype html><html lang="en"><head><meta charset="utf-8">',
  '<meta name="viewport" content="width=device-width,initial-scale=1">',
  '<title>'+qpShareEscape(title)+' | QuantaPhi</title>',
  '<meta name="description" content="'+qpShareEscape(summary.slice(0,240))+'">',
  '<link rel="canonical" href="'+qpShareEscape(canonical.href)+'">',
  '<meta property="og:type" content="article">',
  '<meta property="og:site_name" content="QuantaPhi">',
  '<meta property="og:url" content="'+qpShareEscape(canonical.href)+'">',
  '<meta property="og:title" content="'+qpShareEscape(title)+'">',
  '<meta property="og:description" content="'+qpShareEscape(summary.slice(0,240))+'">',
  '<meta name="twitter:card" content="'+(image?'summary_large_image':'summary')+'">',
  '<meta name="twitter:title" content="'+qpShareEscape(title)+'">',
  '<meta name="twitter:description" content="'+qpShareEscape(summary.slice(0,240))+'">',
 ];
 if(image)tags.push(
  '<meta property="og:image" content="'+qpShareEscape(image)+'">',
  '<meta property="og:image:alt" content="'+qpShareEscape(title+' Quick Card image')+'">',
  '<meta name="twitter:image" content="'+qpShareEscape(image)+'">',
  '<meta name="twitter:image:alt" content="'+qpShareEscape(title+' Quick Card image')+'">'
 );
 const html=tags.join('\n')+'</head><body style="background:#0a215f;color:white;font:16px system-ui;padding:2rem;max-width:42rem;margin:auto">'+
  '<h1>'+qpShareEscape(title)+'</h1><p>'+qpShareEscape(summary.slice(0,800))+'</p>'+
  '<a style="color:#ffe2b5" href="'+qpShareEscape(destination.href)+'">Open in QuantaPhi</a>'+
  '<script>location.replace('+JSON.stringify(destination.href).replace(/</g,'\\u003c')+')</script></body></html>';
 return new Response(html,{status:200,headers:{'content-type':'text/html; charset=utf-8','cache-control':'public, max-age=120, s-maxage=300','x-content-type-options':'nosniff','x-quantaphi-edge':EDGE_VERSION,'x-quantaphi-share':kind}});
}

const LEGACY_HANDOFF_HTML="<!doctype html><html><head><meta charset=\"utf-8\"><meta name=\"robots\" content=\"noindex\"><title>Moving QuantaPhi wallet</title></head><body><p>Recovering your existing wallet\u2026</p><script>\n'use strict';\nconst target=(()=>{try{const u=new URL(new URLSearchParams(location.search).get('return')||'');return ['https://quantaphi.org','https://www.quantaphi.org'].includes(u.origin)?u:null}catch{return null}})();\nconst prefix='starquest_ledger_device_v1:',values={};\ntry{\n const sessionRaw=localStorage.getItem('starquest_session');if(sessionRaw)values.starquest_session=sessionRaw;\n let session=null;try{session=JSON.parse(sessionRaw||'null')}catch{}\n const username=String(session?.username||session?.key||'').toLowerCase(),keys=[];\n for(let i=0;i<localStorage.length;i++){const key=localStorage.key(i)||'',value=localStorage.getItem(key)||'';if(key.startsWith(prefix)&&(/^sq_[A-Za-z0-9_-]{32,}$/.test(value)||/\"deviceToken\"\\s*:\\s*\"sq_[A-Za-z0-9_-]{32,}\"/.test(value)))keys.push(key)}\n const chosen=username?keys.filter(key=>key===prefix+username):(keys.length===1?keys:[]);\n for(const key of chosen)values[key]=localStorage.getItem(key);\n const accountKey=String(session?.key||username||chosen[0]?.slice(prefix.length)||'').toLowerCase();\n let users={},backup={};try{users=JSON.parse(localStorage.getItem('starquest_users')||'{}')}catch{}try{backup=JSON.parse(localStorage.getItem('starquest_users_backup_v1')||'{}')}catch{}\n const user=users[accountKey]||backup[accountKey];\n if(chosen.length===1&&user&&String(user.key||accountKey).toLowerCase()===accountKey){\n  const profile={key:accountKey,username:String(user.username||accountKey),passwordHash:String(user.passwordHash||''),joinedAt:user.joinedAt,lastLoginAt:user.lastLoginAt,tokens:user.tokens,pendingShareCredits:user.pendingShareCredits,shareCount:user.shareCount};\n  values.starquest_users=JSON.stringify({[accountKey]:profile});\n  if(!values.starquest_session)values.starquest_session=JSON.stringify({key:accountKey,username:profile.username,signedInAt:Date.now()});\n }\n}catch{}\nif(!target){document.body.textContent='Wallet return address rejected.'}\nelse if(Object.keys(values).some(key=>key.startsWith(prefix))){\n const bytes=new TextEncoder().encode(JSON.stringify({version:1,issuedAt:Date.now(),source:location.origin,values}));let binary='';for(const byte of bytes)binary+=String.fromCharCode(byte);\n target.hash='quantaWalletLink='+btoa(binary).replace(/\\+/g,'-').replace(/\\//g,'_').replace(/=+$/,'');\n location.replace(target.href);\n}else{\n const fallback=new URL('https://www-infinity4.github.io/QuantaPhi/wallet-link.html');fallback.searchParams.set('mode','top');fallback.searchParams.set('v','20261004-account6');fallback.searchParams.set('return',target.href);location.replace(fallback.href);\n}\n</script></body></html>";
export default {
 async fetch(request, env, ctx) {
  const incoming = new URL(request.url);
  // Source-only private telemetry bridge. Both routes fail closed by default.
  // No live data, wallet or Quant ledger writes when either binding/flag is absent.
  if(['/api/quant-events','/api/quant-events/consent','/api/quant-events/data'].includes(incoming.pathname)){
   const consent=incoming.pathname==='/api/quant-events/consent';
   const data=incoming.pathname==='/api/quant-events/data';
   const flag=data?'EVENT_DATA_MANAGEMENT_ENABLED':consent?'EVENT_CONSENT_MANAGEMENT_ENABLED':'EVENTS_BRIDGE_ENABLED';
   const headers={'Cache-Control':'no-store','X-Content-Type-Options':'nosniff','Vary':'Origin'};
   const error=env?.[flag]!=='true'
     ? data?'data_management_disabled':consent?'consent_management_disabled':'event_collection_disabled'
     : !env.EVENTS_BRIDGE?.fetch
       ? data?'data_service_unavailable':consent?'consent_service_unavailable':'event_bridge_unavailable'
       : null;
   if(error)return Response.json({error},{status:503,headers});
   return env.EVENTS_BRIDGE.fetch(request);
  }
  if(incoming.pathname.startsWith('/api/bubbles/connections/')){
   if(!env.BUBBLES_CONNECTIONS)return Response.json({ok:false,error:'connections_not_configured'},{status:503,headers:{'Cache-Control':'no-store'}});
   return env.BUBBLES_CONNECTIONS.fetch(request);
  }
  if(['/api/apk-releases','/downloads/bubbles.apk','/downloads/site.apk'].includes(incoming.pathname))return apkRoute(request,incoming);
  if(incoming.pathname==='/api/creator-uploads')return videoAPI(request,env);
  if(incoming.pathname.startsWith('/api/video/'))return videoAPI(request,env);
  if(incoming.pathname==='/api/ebay/quick-cards'){
   // Local literal dynamic import keeps the legacy Worker VM harness compatible.
   // Wrangler includes this module during bundling; app OAuth stays server-only.
   const {ebayQuickCardsAPI}=await import('./ebay-api.mjs');
   return ebayQuickCardsAPI(request,env);
  }
  if (/^(?:www\.)?quantaphi\.net$/.test(incoming.hostname) && incoming.pathname === '/__wallet-handoff') return new Response(LEGACY_HANDOFF_HTML, { headers: { 'Content-Type': 'text/html; charset=utf-8', 'Cache-Control': 'no-store', 'Referrer-Policy': 'no-referrer', 'x-quantaphi-edge': EDGE_VERSION } });
  if (/^(?:www\.)?quantaphi\.org$/.test(incoming.hostname) && incoming.pathname === '/__wallet-handoff') return new Response(LEGACY_HANDOFF_HTML, { headers: { 'Content-Type': 'text/html; charset=utf-8', 'Cache-Control': 'no-store', 'Referrer-Policy': 'no-referrer', 'x-quantaphi-edge': EDGE_VERSION } });
  if (/^(?:www\.)?quantaphi\.(?:net|org)$/.test(incoming.hostname) && incoming.hostname !== 'quantaphi.org') {
   incoming.hostname = 'quantaphi.org'; incoming.protocol = 'https:';
   return Response.redirect(incoming.toString(), 308);
  }
  if (request.method === 'GET' || request.method === 'HEAD') {
   const body = PUBLIC_CRAWLER_FILES[incoming.pathname];
   if (body !== undefined) return new Response(request.method === 'HEAD' ? null : body, {
    status: 200,
    headers: {
     'Content-Type': 'text/plain; charset=utf-8',
     'Cache-Control': 'public, max-age=300, s-maxage=3600',
     'X-Content-Type-Options': 'nosniff',
     'x-quantaphi-edge': EDGE_VERSION
    }
   });
  }
  // Quant-AI uses a private Worker service binding, never a public GitHub proxy.
  // Strip only the fixed site mount prefix; the browser and wallet stay on
  // quantaphi.org and the upstream Worker receives its expected root paths.
  if (incoming.pathname === '/quant-ai') {
   return Response.redirect(new URL('/quant-ai/' + incoming.search, CANONICAL_ORIGIN).toString(), 308);
  }
  if (incoming.pathname.startsWith('/quant-ai/')) {
   // QUANTAI was deployed before QUANT_AI; accept either private binding.
   const quantService = env.QUANT_AI || env.QUANTAI;
   if (!quantService || typeof quantService.fetch !== 'function') return Response.json(
    { ok: false, error: 'quant_ai_service_not_configured' },
    { status: 503, headers: { 'Cache-Control': 'no-store', 'x-quantaphi-edge': EDGE_VERSION } }
   );
   const upstreamUrl=new URL(request.url);
   upstreamUrl.pathname=incoming.pathname.slice('/quant-ai'.length);
   const forwarded=new Request(upstreamUrl.toString(),request);
   const response=await quantService.fetch(forwarded);
   const headers=new Headers(response.headers);
   headers.set('Cache-Control','no-store');
   headers.set('x-quantaphi-edge',EDGE_VERSION);
   headers.set('x-quantaphi-app','Quant-AI');
   return new Response(response.body,{status:response.status,statusText:response.statusText,headers});
  }
  if(incoming.pathname.startsWith('/quant-ai/api/')){
   if(!env.QUANTAI)return Response.json({ok:false,error:'quant_ai_not_connected'},{status:503});
   return env.QUANTAI.fetch(request);
  }
  if (incoming.pathname.startsWith('/api/codephi/')) {
   if (!env.CODEPHI) return Response.json({ok:false,error:'Code Phi workshop is not bound.'},{status:503});
   const safeHeaders=new Headers(request.headers);safeHeaders.set('x-codephi-edge','trusted-router');
   return env.CODEPHI.fetch(new Request(request,{headers:safeHeaders}));
  }
  if (['/infinity-phi/phi/code','/infinity-phi/phi/code/','/phi/code','/phi/code/'].includes(incoming.pathname)) {
   const destination=new URL('/omni-phi/code/',CANONICAL_ORIGIN);destination.search=incoming.search;destination.searchParams.set('from','infinity');
   return Response.redirect(destination.href,302);
  }
  if (incoming.pathname === '/q-share' && (request.method === 'GET' || request.method === 'HEAD')) { const response=qpShareResponse(incoming); return request.method === 'HEAD' ? new Response(null,{status:response.status,headers:response.headers}) : response; }
  if (incoming.pathname === '/v1/site-read' && request.method === 'GET') {
   const site=(incoming.searchParams.get('site')||'').toLowerCase();
   if(site==='ibm')return readIbmPublicPage(request,incoming);
   return Response.json({ok:false,error:'unknown_site'},{status:404,headers:{'Cache-Control':'no-store'}});
  }
  if (incoming.pathname === '/health') return Response.json({
   ok: true, service: 'quantaphi-site', canonicalOrigin: CANONICAL_ORIGIN, appPath: '/QuantaPhi/index.html',
   version: EDGE_VERSION,
   routes: Object.fromEntries([['quantaPhi','/'], ...APPS.map(app => [app.repo, app.slug])])
  }, { headers: { 'Cache-Control': 'no-store', 'x-quantaphi-edge': EDGE_VERSION } });
  const route = routeFor(incoming);
  if (route.redirect) return Response.redirect(new URL(route.redirect, incoming.origin).toString(), 308);
  const repoPath = '/' + route.repo + route.sourcePath;
  // Versioned repair assets read the exact published commit, avoiding stale main responses.
  const repairRef = ['20261009-billboard-grid5','20261009-eight-subjects5'].includes(incoming.searchParams.get('v'));
  const url = new URL(request.url);
  if (url.pathname.startsWith('/quant-ai/')) {
    const { handle } = await import('./quant-ai-routing.js');
    return handle(request);
  }
  const newQuantaRelease = route.repo === 'QuantaPhi' && (route.sourcePath === '/index.html' || ['20261009-bright-star6','20261009-octaves-routing6'].includes(incoming.searchParams.get('v')));
  const newOctavesRelease = route.repo === 'Oracle-Octaves' && (route.sourcePath === '/index.html' || ['20261009-origin-timing2','20261009-resilient2'].includes(incoming.searchParams.get('v')));
  const requestFlowRelease = route.repo === 'QuantaPhi' && ['/index.html','/bubbles.html','/bubbles/index.html','/bubbles-chrome.html','/bubbles-ai.js','/bubbles-brain-actions.js','/robot-directions.js','/robot-work-report.js','/src/specialist-planner.js','/bubbles-ai.css','/bubbles-card-workspace.mjs'].includes(route.sourcePath);
  const chatRepairRelease = requestFlowRelease && incoming.searchParams.get('v') === '20261019-chat-repair1';
  const signinRelease = route.repo === 'QuantaPhi' && incoming.searchParams.get('v') === '20261026-signin2' && ['/bubbles.html','/bubbles-signin-gate.mjs','/bubbles-connections-gate.mjs'].includes(route.sourcePath);
  const accountRelease = route.repo === 'QuantaPhi' && ['/bubbles.html','/bubbles-accounts.html','/bubbles-signin-gate.mjs','/bubbles-connections-gate.mjs','/bubbles-connections.mjs','/bubbles-auth.css','/bubbles-auth-return.mjs','/assets/auth-cloudflare.svg','/assets/auth-github.svg'].includes(route.sourcePath);
  const sourceRef = accountRelease ? 'main' : signinRelease ? '21a7e92014c7688069094b8ed8131f69ac78880d' : route.repo === 'QuantaPhi' && ((incoming.searchParams.get('v') === '20261024-walmart1' && route.sourcePath === '/oracle-card-deck.js') || (incoming.searchParams.get('v') === '20261024-pizza1' && ['/walmart-card.css','/walmart-card.mjs'].includes(route.sourcePath))) ? 'a0ed33c9fe67a475c8c395af00142fbe4f58c8ac' : route.repo === 'QuantaPhi' && incoming.searchParams.get('v') === '20261024-quality-gate4' && ['/source-quick-cards.mjs','/oracle-card-deck.js','/oracle-card-deck.css','/quanta-card-experience.css','/quanta-card-experience.mjs'].includes(route.sourcePath) ? '60f916b744e24c909106f01ae346d9abb2a187b9' : chatRepairRelease ? '70324fb07090c9e2c15929b4a70c11afa4693c86' : requestFlowRelease ? 'main' : route.repo === 'QuantaPhi' && route.sourcePath === '/bubbles-ai.js' ? 'main' : route.repo === 'QuantaPhi' && ['/bubbles-gpt-live.html','/bubbles-gpt-live.js','/bubbles-live-tools.js'].includes(route.sourcePath) ? '40dc5b89ec8ae53804daa7fae6184a904b73fab0' : route.repo === 'QuantaPhi' && route.sourcePath === '/bubbles-connections.mjs' ? '4cf440ce8e7b1b7ac966e8b141a2578c84658722' : route.repo === 'QuantaPhi' && route.sourcePath === '/apk-downloads.js' ? '6643d2727f5be56dd0f1b217f532099899833bca' : route.repo === 'QuantaPhi' && ['/bubbles-ai.js','/bubbles-brain-actions.js','/bubbles-gpt-live.js'].includes(route.sourcePath) ? '64a0d1e71197ef35730012647dcf0993d8631209' : route.repo === 'Control-Phi' ? '08563cfd39d0ee692ba6b3c73b92da29736ddd23' : route.repo === 'Omni-Phi' && route.sourcePath.startsWith('/code/') ? '5e53cc37bd36f40ee500bb7f21cbc836224e3b05' : newQuantaRelease ? 'main' : newOctavesRelease ? '60c9436507cc34cb674a7b9a766c335a399b8dec' : repairRef && route.repo === 'QuantaPhi' ? 'f2a7ca87a3869397b201acd5d44990e23a47d947' : route.repo === 'QuantaPhi' && ['20261009-fresh-writer4','20261009-card-colors4'].includes(incoming.searchParams.get('v')) ? 'd0480d2f93007e10c73180097057fb05d2484971' : 'main';
  const origin = new URL('https://www-infinity4.github.io' + repoPath);
  origin.search = incoming.search;
  const extension = route.sourcePath.split('.').pop().toLowerCase();
  const textual = ['html','js','mjs','css','json','xml','txt'].includes(extension);
  // Share art is a real image, not GitHub Pages' HTML fallback. Read the
  // original public repository bytes first, then retain existing fallbacks.
  const shareArtwork = route.repo === 'QuantaPhi' &&
    /^\/assets\/share\/[a-z0-9._-]+\.(?:png|jpe?g|webp)$/i.test(route.sourcePath);
  if (textual) origin.searchParams.set('__qpedge', EDGE_VERSION);
  const headers = new Headers(request.headers);
  for (const name of ['Host', 'Cookie', 'Authorization']) headers.delete(name);
  if (textual) {
   headers.set('Cache-Control', 'no-cache');
   // Rewritten text must be complete and decoded using the Worker runtime's
   // supported encodings, not a browser's partial or conditional response.
   for (const name of ['Accept-Encoding','Range','If-Range','If-None-Match','If-Modified-Since']) headers.delete(name);
  }
  let upstream, raw = false;
  const readRequest = ['GET', 'HEAD'].includes(request.method);
  const isPublicHomepage = readRequest && route.repo === 'QuantaPhi' && route.sourcePath === '/index.html';
  const upstreamTimeoutMs = isPublicHomepage ? 3000 : 10000;
  // QuantaPhi itself follows current main first. GitHub Pages can be healthy but
  // briefly stale after a commit, which must never keep an old wallet/search script live.
  // The public cannabis policy is source-only; GitHub raw can lag the published Pages
  // origin even after a merge. Prefer Pages for this ONE neutral module only;
  // existing raw fallback remains if Pages is unavailable. Never alter wallet/auth paths.
  const preferPagesForCannabisPolicy = route.repo === 'QuantaPhi' && route.sourcePath === '/cannabis-directory-policy.mjs';
  // On newsroom releases, GitHub Pages can contain the published merge before
  // the raw-content CDN refreshes. Prefer only this public, read-only reader
  // asset; keep wallet, authentication, Bubbles and other JS raw-first.
  const preferPagesForNewsReader = route.repo === 'QuantaPhi' && route.sourcePath === '/newsroom/fresh-reports.mjs';
  if (!(preferPagesForCannabisPolicy || preferPagesForNewsReader) && ((route.repo === 'Omni-Phi' && route.sourcePath.startsWith('/code/')) || route.repo === 'Alien-Radio' || route.repo === 'Oracle-Octaves' || route.repo === 'Oracle' || route.repo === 'QuantaPhi' || route.repo === 'Bitcoin-Crusher' || route.repo === 'TV-Database' || route.repo === 'ShopLC' || route.repo === 'Control-Phi' || route.repo === 'StarQuest' || SUPPORT_REPOS.some(x=>x.repo===route.repo)) && (textual || shareArtwork) && readRequest) {
   const source = new URL('https://raw.githubusercontent.com/www-infinity4/' + route.repo + '/' + sourceRef + route.sourcePath);
   source.searchParams.set('__qpedge', EDGE_VERSION);
   try { upstream = await getUpstream(source, request, headers, upstreamTimeoutMs); raw = true; } catch {}
   if (upstream && !upstream.ok) { if (upstream.body) await upstream.body.cancel(); upstream = null; raw = false; }
  }
  if (!upstream) {
   try { upstream = await getUpstream(origin, request, headers, upstreamTimeoutMs); raw = false; } catch {}
  }
  // Retain public compiled Pages output locally for transient origin outages.
  const phiPage=route.repo==='C13b0' && ['/index.html','/phi/build/index.html','/studio/build/index.html'].includes(route.sourcePath);
  const phiAsset=route.repo==='C13b0' && /^\/_next\/static\/[\w./-]+\.(js|css)$/.test(route.sourcePath);
  const backupKey=(phiPage||phiAsset)&&request.method==='GET'&&!incoming.search
   ? CANONICAL_ORIGIN+'/__phi_saved/v1'+route.sourcePath : null;
  if(backupKey && (!upstream || upstream.status>=500 || upstream.status===404)){
   try{
    const backup=await globalThis.caches?.default?.match(backupKey);
    if(backup){
     if(upstream?.body)await upstream.body.cancel().catch(()=>{});
     upstream=backup;
     raw=false;
    }
   }catch{}
  }
  if (!isPublicHomepage && (!upstream || (upstream.status >= 300 && upstream.status < 400) || upstream.status >= 500 || upstream.status === 404) && readRequest) {
   if (upstream?.body) await upstream.body.cancel();
   const source = new URL('https://raw.githubusercontent.com/www-infinity4/' + route.repo + '/' + sourceRef + route.sourcePath);
   source.searchParams.set('__qpedge', EDGE_VERSION);
   try { upstream = await getUpstream(source, request, headers); raw = true; } catch { upstream = null; }
  }
  if (isPublicHomepage && (!upstream || !upstream.ok)) {
   const fallback = await loadVerifiedHomepage(request);
   if (fallback) {
    if (upstream?.body) await upstream.body.cancel().catch(() => {});
    return fallback;
   }
  }
  if (!upstream) return new Response('The Phi gateway could not reach this page source. Please retry shortly.', {
   status: 503, headers: { 'Cache-Control': 'no-store', 'Retry-After': '10', 'x-quantaphi-edge': EDGE_VERSION }
  });
  const out = new Headers(upstream.headers);
  // Only the public, unprivileged Bubbles messenger is designed for embedding.
  if (route.repo === 'QuantaPhi' && route.sourcePath === '/bubbles.html' && incoming.searchParams.get('embed') === '1') out.delete('X-Frame-Options');
  out.set('x-quantaphi-edge', EDGE_VERSION);
  out.set('x-quantaphi-app', route.repo);
  if (raw && upstream.ok && RAW_TYPES[extension]) out.set('Content-Type', RAW_TYPES[extension]);
  if(shareArtwork&&upstream.ok){
   out.set('Content-Type',RAW_TYPES[extension]||'application/octet-stream');
   out.set('X-Content-Type-Options','nosniff');
   out.set('Cache-Control','public, max-age=300, s-maxage=1800');
  }
  if (raw) { out.delete('Content-Security-Policy'); out.delete('Content-Disposition'); }
  // Upstream GitHub headers prohibit even our own embedded suite pages.
  const registeredChatCard = (route.repo === 'QuantaPhi' && ['/bubbles-card-host.html','/resonance.html','/storybook/index.html','/infinity-search-results.html','/source-quick-card.html','/science-quick-card.html','/directory/index.html','/studio/index.html','/cardone-capital.html','/bubbles-agent-workshop/index.html','/trending-now.html','/quanta-feed-card.html','/pixie/index.html','/x-money.html','/infinity-affiliates.html','/quick-card-wiring.html','/integra-validation.html','/stripe-business-studio.html'].includes(route.sourcePath))
   || (['Oracle-Octaves','C13b0','Omni-Phi','News-Phi','Mckee-Coins-Inc','Omni-TV','Builder-Reserve','Alien-Coin'].includes(route.repo) && route.sourcePath === '/index.html');
  if ((registeredChatCard || ['Bitcoin-Crusher','ShopLC','Alien-Radio'].includes(route.repo)) && /text\/html/i.test(out.get('Content-Type') || '')) out.set('X-Frame-Options', 'SAMEORIGIN');
  if (route.repo === 'Alien-Coin' && route.sourcePath !== '/index.html' && /text\/html/i.test(out.get('Content-Type') || '')) {
   out.set('X-Frame-Options', 'DENY');
   out.append('Content-Security-Policy', "frame-ancestors 'none'");
  }
  // Public housing intake can run inside QuantaPhi, but cannot submit or send answers.
  if (route.repo === 'QuantaPhi' && ['/disability-housing.html','/housing-help.html'].includes(route.sourcePath) && /text\/html/i.test(out.get('Content-Type') || '')) {
   out.set('X-Frame-Options', 'SAMEORIGIN');
   out.set('Content-Security-Policy', "default-src 'self'; script-src 'self'; style-src 'self'; img-src 'self' data:; connect-src 'none'; object-src 'none'; base-uri 'none'; form-action 'none'; frame-ancestors 'self'");
   out.set('Referrer-Policy', 'no-referrer');
  }
  if (textual || !upstream.ok) out.set('Cache-Control', 'no-cache, max-age=0, must-revalidate');
  const contentType = out.get('Content-Type') || '';
  const infinityHtml = route.repo === 'C13b0' && /text\/html/i.test(contentType);
  if (infinityHtml) {
   // Infinity is a hashed Next.js export. Never let a browser reuse HTML from
   // one deployment after GitHub Pages has switched to a newer chunk set.
   // This preserves wallet/storage state while preventing stale HTML -> 404 CSS/JS.
   out.set('Cache-Control','no-store, no-cache, max-age=0, must-revalidate');
   out.set('Pragma','no-cache');
   out.set('Expires','0');
  }
  if (request.method === 'GET' && upstream.ok && /text\/html|javascript|text\/css|application\/json/.test(contentType)) {
   let bodyText=await upstream.text();
   // Home page is read from a pinned older commit; remove its APK link during the hold.
   if(route.repo==='QuantaPhi'&&route.sourcePath==='/index.html')bodyText=bodyText.replace(/<a href="\/downloads\/site\.apk" data-apk-download="site">[\s\S]*?<\/a>/,'<strong role="status" data-platinum-security-hold style="color:#a51c30">Infinity Platinum APK withdrawn pending security review — do not install the preview.</strong>');
   const validPhi=phiPage ? infinityHtml && bodyText.includes('/_next/static/') && bodyText.includes('</html>')
    : phiAsset && (extension==='css'? /^text\/css/i : /javascript/i).test(contentType) && bodyText.trim().length>0;
   if(backupKey && validPhi && !raw && upstream.status===200 && !out.has('x-phi-backup') && !out.has('set-cookie') && ctx?.waitUntil && globalThis.caches?.default){
    const copy=new Response(bodyText,{headers:{'content-type':contentType,'cache-control':'public, max-age=86400','x-phi-backup':'saved'}});
    ctx.waitUntil(globalThis.caches.default.put(backupKey,copy).catch(()=>{}));
   }
   let rewritten = rewriteSuiteText(bodyText);
   if(infinityHtml && phiPage && route.sourcePath!=='/index.html'){
    const root=CANONICAL_ORIGIN+'/infinity-phi/';
    const canonical=root+route.sourcePath.slice(1,-10);
    // Update both head tags and serialized Next metadata.
    rewritten=rewritten.replace(/(rel="canonical" href="|property="og:url" content=")https:\/\/quantaphi\.org\/infinity-phi\/(?=")/g,'$1'+canonical);
    for(const prefix of ['canonical\\",\\"href\\":\\"','og:url\\",\\"content\\":\\"']){
     rewritten=rewritten.split(prefix+root+'\\"').join(prefix+canonical+'\\"');
    }
   }
   const tracked = /text\/html/i.test(contentType) && upstream.status === 200
    ? instrumentPublicGa4(rewritten, request, out) : {html:rewritten, status:null};
   if (tracked.status) out.set('x-quantaphi-ga4', tracked.status);
   if (isPublicHomepage && upstream.status === 200) await storeVerifiedHomepage(tracked.html, ctx);
   out.delete('Content-Length'); out.delete('Content-Encoding'); out.delete('ETag');
   return new Response(tracked.html, { status: upstream.status, headers: out });
  }
  return new Response(upstream.body, { status: upstream.status, headers: out });
 }
};
