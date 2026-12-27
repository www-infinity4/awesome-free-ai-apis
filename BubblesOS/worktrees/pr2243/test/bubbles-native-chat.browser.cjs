const {test}=require('node:test');
const assert=require('node:assert/strict');
const fs=require('node:fs');
const http=require('node:http');
const {chromium}=require('playwright');

test('Android chat: reachable conversation and compact composer, visible pairing results and ordinary links',async()=>{
 const server=http.createServer((req,res)=>{
  const pathname=new URL(req.url,'http://localhost').pathname;
  const allowed=['/bubbles-live-iteration-feed.mjs','/bubbles-live-iteration-feed.css',
   '/bubbles-bit-session.mjs','/bubbles-iteration-bubbles.mjs','/bubbles-unified.css','/bubbles-product.css','/recordb-card.mjs','/robot-brain-owner.js','/bubbles.html','/bubbles-ai.js','/bubbles-ai.css','/bubbles-native-chat.css','/oracle-octaves.css','/bubbles-introduction.css'];
  if(!allowed.includes(pathname)){res.writeHead(404);return res.end();}
  res.setHeader('Content-Type',pathname.endsWith('js')?'text/javascript':pathname.endsWith('.css')?'text/css':'text/html');
  res.end(fs.readFileSync('.'+pathname));
 });
 await new Promise(r=>server.listen(0,'127.0.0.1',r));
 let browser;
 try{
  browser=await chromium.launch({headless:true});
  const page=await browser.newPage({viewport:{width:336,height:480},isMobile:true,hasTouch:true});
  const errors=[];page.on('pageerror',e=>errors.push(e.message));
  let aiCalls=0;const redeemed=[];
  await page.route('https://**/*',async route=>{
   const url=route.request().url();
   if(url.endsWith('/health'))return route.fulfill({status:404,json:{ok:false}});
   if(url.endsWith('/owner/pair/redeem')){
    const code=route.request().postDataJSON().code;redeemed.push(code);
    if(code==='f'.repeat(64))return route.fulfill({status:503,json:{ok:false}});
    return route.fulfill({json:{ok:true,token:'rd_'+'b'.repeat(64)}});
   }
   if(url.includes('/v1/assist')){aiCalls++;
    if(aiCalls===2)return route.fulfill({status:429,json:{ok:false,error:'ai_rate_limited',output:'Model temporarily limited. Try again later.'}});
    return route.fulfill({json:{ok:true,output:'Received your link.'}});}
   return route.fulfill({json:{ok:true,messages:[],capabilities:[],active:'android'}});
  });
  await page.addInitScript(()=>{
   localStorage.setItem('quantaphi:bubbles:history:v1',JSON.stringify(Array.from({length:45},(_,i)=>({role:i%2?'user':'assistant',text:'Message '+i+' '+('Readable conversation. '.repeat(12))}))));
   AbortSignal.timeout=undefined; // Older Android WebViews must still reach verification.
  });
  await page.goto(`http://127.0.0.1:${server.address().port}/bubbles.html?nativeOverlay=1`);
  await page.waitForFunction(()=>window.QuantaBubbles?.isNativeOverlay);
  await page.evaluate(()=>window.QuantaBubbles.useNativeMenu());
  const folders=page.locator('.ba-conversation-folders');
  assert.equal(await page.locator('.ba-native-menus').isVisible(),false);
  assert.equal(await page.evaluate(()=>window.QuantaBubbles.openHistory()),true);
  await folders.waitFor({state:'visible'});
  assert.equal(await folders.evaluate(el=>el.open),true);
  assert.equal(await page.locator('.ba-native-account').isVisible(),false);
  await page.evaluate(()=>window.QuantaBubbles.toggleNativeMenu());
  assert.equal(await folders.isVisible(),false);
  const menu=()=>page.evaluate(()=>window.QuantaBubbles.toggleNativeMenu());
  await page.waitForSelector('.ba-native-activity.ba-iteration-bubbles',{state:'attached',timeout:5000});
  await page.evaluate(()=>window.dispatchEvent(new CustomEvent('bubbles:iteration',{detail:{type:'turn_started'}})));
  const activityLine=page.locator('.ba-current-iteration');
  assert.match(await activityLine.textContent(),/checking the request/);
  assert.equal(await activityLine.isVisible(),false);
  assert.equal(await page.locator('.ba-composer .ba-current-iteration').count(),0);
  assert.equal(await page.locator('.ba-iteration-bubbles').isVisible(),false);
  await menu();
  await page.locator('.ba-native-activity > summary').click();
  await activityLine.waitFor({state:'visible',timeout:4000});
  assert.ok((await activityLine.boundingBox()).width>220);
  await page.evaluate(()=>{
   for(const type of ['turn_finished','session_changed'])window.dispatchEvent(new CustomEvent('bubbles:iteration',{detail:{type}}));
  });
  await menu();
  const login=page.locator('#nativeStarQuestSignIn');
  const options=page.locator('.ba-tools > summary');
  assert.equal(await login.isVisible(),false);
  assert.equal(await page.locator('#chatBubblesConnectionSummary').isVisible(),false);
  await menu();
  await options.click();
  await login.waitFor({state:'visible',timeout:4000}).catch(async error=>{
   throw Error(JSON.stringify(await login.evaluate(e=>[e.hidden,e.closest('details')?.open,e.parentElement.className,e.getBoundingClientRect()]))+error);
  });
  await page.locator('.ba-tools .ba-recordb-card').waitFor({state:'visible',timeout:4000});
  await options.click();
  await page.waitForFunction(()=>!document.querySelector('.ba-tools').open);
  await menu();
  assert.equal(await login.getAttribute('href'),'/wallet-recovery.html?signin=starquest&returnTo=/bubbles.html');
  const field=page.getByRole('textbox',{name:'Message Bubbles',exact:true});
  const send=page.getByRole('button',{name:'Send',exact:true});
  const metrics=()=>page.evaluate(()=>{
   const thread=document.querySelector('.ba-thread'),composer=document.querySelector('.ba-composer');
   const scrollables=[...document.querySelectorAll('.ba-panel *')].filter(e=>!['TEXTAREA','INPUT','SELECT'].includes(e.tagName)&&e.getClientRects().length&&e.clientHeight>0&&getComputedStyle(e).display!=='none'&&['auto','scroll'].includes(getComputedStyle(e).overflowY)&&e.scrollHeight>e.clientHeight+1);
   return {scrollables:scrollables.map(e=>e.className),height:thread.clientHeight,overflow:thread.scrollHeight>thread.clientHeight,composerBottom:composer.getBoundingClientRect().bottom,viewport:visualViewport.height};
  });
  assert.equal(await page.locator('.ba-native-menus').isVisible(),false);
  assert.equal(await page.locator('.ba-recordb-card').isVisible(),false);
  if(!await page.locator('.ba-line').count())assert.equal(await page.locator('.ba-native-welcome').isVisible(),true);
  const boxHeight=await field.evaluate(e=>e.getBoundingClientRect().height);
  assert.ok(boxHeight<=80);
  let m=await metrics();assert.ok(m.scrollables.every(name=>['ba-thread','ba-composer'].includes(name)),JSON.stringify(m));assert.ok(m.height>320,JSON.stringify(m));assert.ok(m.composerBottom<=m.viewport);
  const sendBox=await send.boundingBox(),fieldBox=await field.boundingBox();
  assert.ok(sendBox.y>=fieldBox.y+fieldBox.height-1);
  assert.ok(sendBox.x>fieldBox.x);
  // Long transcripts must scroll even when a fresh start ignores local history.
  await page.locator('.ba-messages').evaluate(e=>{
    for(let i=0;i<24;i++){const p=document.createElement('p');p.textContent='Conversation line '+i;e.append(p);}
  });
  m=await metrics();
  assert.ok(m.overflow&&m.scrollables.includes('ba-thread'),JSON.stringify(m));
  await page.locator('.ba-thread').evaluate(e=>e.scrollTop=0);
  await page.locator('.ba-thread').hover();await page.mouse.wheel(0,600);
  await page.waitForFunction(()=>document.querySelector('.ba-thread').scrollTop>0);
  await page.locator('.ba-thread').evaluate(e=>e.scrollTop=0);
  await field.fill('pairing code: short');await send.click();
  assert.match(await page.locator('.ba-status').innerText(),/exactly 64/);
  assert.equal(await page.locator('.ba-status').isVisible(),true);assert.equal(aiCalls,0);
  await field.fill('f'.repeat(64));await send.click();
  await page.waitForFunction(()=>document.querySelector('.ba-status').textContent.includes('Pairing not completed'));
  assert.equal(await page.locator('.ba-status').isVisible(),true);
  const code='a1'.repeat(32);await field.fill(code.toUpperCase());await send.click();
  await page.waitForFunction(()=>document.querySelector('.ba-messages').textContent.includes('Robot Brain connected'));
  assert.deepEqual(redeemed,['f'.repeat(64),code]);
  assert.equal(await page.evaluate(()=>localStorage.getItem('infinity-work-ticket-owner-v1')),'rd_'+'b'.repeat(64));
  assert.equal(await page.locator('.ba-messages').innerText().then(s=>s.includes(code)),false);
  assert.equal(await page.evaluate(c=>JSON.stringify(localStorage).includes(c),code),false);
  assert.equal(aiCalls,0);
  await field.fill('https://example.org/Bubbles.apk');await send.click();
  await page.waitForFunction(()=>document.querySelector('.ba-messages').textContent.includes('Received your link.'));
  assert.equal(aiCalls,1);
  assert.equal(await page.locator('.ba-messages .ba-live-bit-feed').count(),0);
  assert.equal(await activityLine.isVisible(),false);
  assert.equal(await page.locator('.ba-iteration-bubbles').isVisible(),false);
  await page.setViewportSize({width:320,height:300});
  await field.fill('Explain why the sky is blue.');await send.click();
  await page.locator('.ba-message').filter({hasText:'Model temporarily limited'}).waitFor({timeout:5000});
  assert.equal(await page.locator('.ba-status').isVisible(),false);
  await field.fill('hi');await send.click();
  const greeting=page.locator('.ba-assistant').last();
  await page.waitForFunction(()=>Array.from(document.querySelectorAll('.ba-assistant')).at(-1)?.textContent==='Hi! What are we working on?',null,{timeout:4000});
  assert.equal(aiCalls,2);
  await page.waitForFunction(()=>document.querySelector('.ba-assistant:last-of-type')&&Array.from(document.querySelectorAll('.ba-assistant')).at(-1).getBoundingClientRect().bottom<=document.querySelector('.ba-composer').getBoundingClientRect().top+1,null,{timeout:4000});
  assert.ok((await greeting.boundingBox()).y>=0);
  await page.waitForFunction(()=>document.querySelector('.ba-composer').getBoundingClientRect().bottom<=visualViewport.height+1);
  m=await metrics();assert.ok(m.height>=165,JSON.stringify(m));assert.ok(m.composerBottom<=m.viewport+1,JSON.stringify(m));
  assert.equal(await page.locator('.ba-native-welcome').isVisible(),false);
  assert.equal(await page.locator('.ba-message').last().isVisible(),true);
  const ink=await page.locator('.ba-assistant').last().evaluate(e=>getComputedStyle(e).color);
  assert.equal(ink,'rgb(23, 33, 43)');
  await menu();
  await page.getByText('Options',{exact:true}).click();
  m=await metrics();assert.ok(m.height>=64);assert.ok(m.scrollables.includes('ba-thread'));
  assert.ok(m.scrollables.every(name=>['ba-thread','ba-composer'].includes(name)),JSON.stringify(m));
  await send.scrollIntoViewIfNeeded();assert.equal(await send.isVisible(),true);
  assert.ok((await send.boundingBox()).y+(await send.boundingBox()).height<=m.viewport+1);
  await page.screenshot({path:'/tmp/bubbles-native-chat20.png'});
  assert.deepEqual(errors,[]);
 }finally{await browser?.close();await new Promise(r=>server.close(r));}
});
