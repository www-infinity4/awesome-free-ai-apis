// Real Account Connections page, isolated Chromium, no production network.
const fs=require('node:fs');
const path=require('node:path');
const assert=require('node:assert/strict');
const {chromium}=require('playwright');
const root=path.resolve(__dirname,'..');
const origin='https://quantaphi.org';
const token='sq_'+'A'.repeat(43);
const number='1'.padStart(78,'0');
const types=new Map([
 ['/bubbles-accounts.html','text/html'],
 ['/cloud-wallet-client.js','text/javascript'],
 ['/bubbles-connections.mjs','text/javascript'],
 ['/bubbles-provider-verification.mjs','text/javascript'],
 ['/bubbles-auth.css','text/css'],
]);
async function check(browser,kind){
 const context=await browser.newContext({
   viewport:{width:393,height:844},isMobile:true,hasTouch:true,
   serviceWorkers:'block',
 });
 try{
  const page=await context.newPage();
  const sessions=[],unexpected=[],errors=[];
  let iframeRequests=0;
  page.on('pageerror',error=>errors.push(error.message));
  await page.addInitScript(({kind,token})=>{
   if(location.origin!=='https://quantaphi.org'||kind==='absent')return;
   localStorage.setItem('starquest_session',JSON.stringify({key:'fixture'}));
   localStorage.setItem('starquest_ledger_device_v1:fixture',token);
  },{kind,token});
  await page.route('**/*',async route=>{
   const url=new URL(route.request().url());
   if(url.origin==='https://www-infinity4.github.io'&&url.pathname==='/QuantaPhi/wallet-link.html'){
    iframeRequests++;
    // The legacy frame loads but never returns the recovery message.
    return route.fulfill({contentType:'text/html',body:'<!doctype html><title>Unresponsive fixture</title>'});
   }
   if(url.origin===origin&&types.has(url.pathname)){
    return route.fulfill({contentType:types.get(url.pathname),body:fs.readFileSync(path.join(root,url.pathname))});
   }
   const prefix='/api/bubbles/connections';
   if(url.origin===origin&&url.pathname.startsWith(prefix+'/')){
    const name=url.pathname.slice(prefix.length);
    const sent=route.request().headers().authorization||'';
    if(name==='/session'){
     const bridge=await page.evaluate(()=>window.QuantaCloudConnection.status.bridge);
     sessions.push({sent,bridge});
    }
    if(kind==='absent'||sent!=='Bearer '+token||kind==='rejected'){
     return route.fulfill({status:401,json:{ok:false,error:'verified_wallet_required'}});
    }
    if(kind==='unavailable'){
     return route.fulfill({status:503,json:{ok:false,error:'wallet_validation_unavailable'}});
    }
    const replies={
      '/session':{walletVerified:true,globalIdentity:{version:'nwi-v1',scope:'quantaphi',isAuthentication:false,number}},
      '/catalog':{providers:[]},'/accounts':{accounts:[]},
      '/wallet-email/preferences':{enabled:false},'/handoff/cloudflare/resume':{status:'missing'},
    };
    if(Object.hasOwn(replies,name))return route.fulfill({json:{ok:true,...replies[name]}});
   }
   unexpected.push(url.origin+url.pathname);
   await route.abort();
  });
  await page.goto(origin+'/bubbles-accounts.html',{waitUntil:'domcontentloaded'});
  const status=kind==='valid'?'No connected accounts yet.':
    kind==='unavailable'?'Could not verify account connections. Please retry.':
    'This browser has no verified Bubbles account session.';
  await page.getByText(status,{exact:kind!=='rejected'&&kind!=='absent'}).waitFor({timeout:12000});
  await page.waitForFunction(()=>[...document.querySelectorAll('button')].some(b=>b.textContent==='Check connected accounts'&&!b.disabled));
  assert.equal(iframeRequests,1);
  assert.deepEqual(sessions,[{sent:kind==='absent'?'':'Bearer '+token,bridge:kind==='absent'?'timeout':'pending'}],
    'saved credentials must reach verification while legacy recovery is pending; missing credentials must wait for recovery');
  assert.equal(await page.locator('#bubblesGlobalUserId').textContent(),kind==='valid'?number:'');
  assert.equal(await page.getByRole('button',{name:'Copy account number',exact:true}).isDisabled(),kind!=='valid');
  assert.equal(await page.evaluate(()=>localStorage.getItem('starquest_ledger_device_v1:fixture')),kind==='absent'?null:token);
  assert.deepEqual(unexpected,[]);
  assert.deepEqual(errors,[]);
  console.log('PASS Account Connections at 393px: '+kind);
 }finally{await context.close();}
}
(async()=>{
 const browser=await chromium.launch({headless:true,
   ...(process.env.QA_CHROMIUM_EXECUTABLE?{executablePath:process.env.QA_CHROMIUM_EXECUTABLE}:{}),
   args:['--no-sandbox','--disable-dev-shm-usage']});
 try{await Promise.all(['valid','absent','rejected','unavailable'].map(kind=>check(browser,kind)));}
 finally{await browser.close();}
})().catch(error=>{console.error(error);process.exitCode=1;});
