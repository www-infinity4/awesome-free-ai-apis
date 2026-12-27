import {test,expect} from '@playwright/test';
const base='http://127.0.0.1:8799';
test.use({viewport:{width:360,height:800},reducedMotion:'reduce'});
async function prepare(page){
 await page.route('https://www.youtube-nocookie.com/**',route=>route.fulfill({contentType:'text/html',body:'<!doctype html><title>Video player fixture</title><p>This fixture does not establish live playback.</p>'}));
 await page.route('https://i.ytimg.com/**',route=>route.fulfill({contentType:'image/svg+xml',body:'<svg xmlns="http://www.w3.org/2000/svg" width="1280" height="720"><rect width="1280" height="720" fill="#123"/></svg>'}));
 await page.route('https://webpubcontent.gray.tv/**',route=>route.fulfill({contentType:'image/svg+xml',body:'<svg xmlns="http://www.w3.org/2000/svg" width="1280" height="720"><rect width="1280" height="720" fill="#123"/></svg>'}));
}
test('KYOU opens as one 16:9 image-ready watch screen, never a station website iframe',async({page})=>{
 await prepare(page);await page.goto(base+'/?card=kyou',{waitUntil:'domcontentloaded'});
 const station=page.locator('#liveFoxGameCard'),screen=station.locator('.ltv-poster');
 await expect(screen).toBeVisible();
 await expect(station.locator('iframe,video,.ltv-score,.ltv-station-window')).toHaveCount(0);
 await expect(screen).toHaveAttribute('href',/^https:\/\/www\.kyoutv\.com\/livestream\/\?utm_source=quantaphi/);
 await expect(station.locator('.ltv-poster-image')).toHaveAttribute('loading','eager');
 const ratio=await screen.evaluate(n=>n.getBoundingClientRect().width/n.getBoundingClientRect().height);
 expect(ratio).toBeGreaterThan(1.65);expect(ratio).toBeLessThan(1.9);
 await expect(page.locator('#oracleCardLive')).toHaveCount(0);
 await expect(page.locator('#oracleCardChooser optgroup[label="Live game · pinned first"]')).toHaveCount(0);
});
test('FOX news shows the source first, opts in to video, and restores the source on leaving',async({page})=>{
 await prepare(page);await page.goto(base+'/?card=fox-live-news',{waitUntil:'domcontentloaded'});
 const root=page.locator('#liveFoxNewsCard'),screen=root.locator('.ltv-screen');
 await expect(root.locator('.ltv-source-first')).toBeVisible();
 await expect(root.getByRole('link',{name:'Watch at LiveNOW from FOX'})).toHaveAttribute('href','https://www.livenowfox.com/live');
 await expect(root.getByRole('link',{name:'TV Guide'})).toHaveAttribute('href','/infinity-tv/guide.html#livenow');
 await expect(root.locator('iframe')).toHaveCount(0);
 await root.getByRole('button',{name:'Try in-card video'}).click();
 const frame=screen.locator('iframe');await expect(frame).toHaveCount(1);
 const src=new URL(await frame.getAttribute('src'));
 expect(src.origin).toBe('https://www.youtube-nocookie.com');
 expect(src.pathname).toBe('/embed/live_stream');
 expect(src.searchParams.get('controls')).toBe('1');
 expect(src.searchParams.get('autoplay')).toBe('1');
 expect(src.searchParams.get('mute')).toBe('1');
 await expect(root.locator('.ltv-playback')).toContainText('does not confirm video playback');
 await expect(root.getByRole('button',{name:'Video unavailable? Show source'})).toBeVisible();
 await page.locator('#oracleCardInventory').click();
 await page.locator('#oracleCardChooser').selectOption('liveFoxGameCard');
 await expect(root.locator('iframe')).toHaveCount(0);
 await expect(root.locator('.ltv-source-first')).not.toHaveAttribute('hidden');
 await page.locator('#oracleCardChooser').selectOption('liveFoxNewsCard');
 await expect(root.locator('.ltv-source-first')).toBeVisible();
 await expect(root.locator('iframe')).toHaveCount(0);
});
test('FOX news recovers from player failures and ignores unrelated messages',async({page})=>{
 await prepare(page);await page.goto(base+'/?card=fox-live-news',{waitUntil:'domcontentloaded'});
 const root=page.locator('#liveFoxNewsCard'),tryPlayer=root.getByRole('button',{name:'Try in-card video'});
 await tryPlayer.click();
 await expect(root.locator('.ltv-playback')).toContainText('does not confirm video playback');
 await page.evaluate(()=>window.postMessage(JSON.stringify({event:'onError'}),'*'));
 await expect(root.locator('iframe')).toHaveCount(1);
 await page.frameLocator('#liveFoxNewsCard iframe').locator('body').evaluate(()=>parent.postMessage(JSON.stringify({event:'onError'}),'*'));
 await expect(root.locator('iframe')).toHaveCount(0);
 await expect(root.locator('.ltv-source-first')).toBeVisible();
 await expect(root.locator('.ltv-playback')).toContainText('provider reported a playback error');
 await tryPlayer.click();
 await root.locator('iframe').dispatchEvent('error');
 await expect(root.locator('.ltv-source-first')).toBeVisible();
 await expect(root.locator('.ltv-playback')).toContainText('could not load');
 await tryPlayer.click();
 await root.getByRole('button',{name:'Video unavailable? Show source'}).click();
 await expect(root.locator('iframe')).toHaveCount(0);
 await expect(root.locator('.ltv-source-first')).toBeVisible();
});
test('FOX news stops when off screen, hidden, or another player takes over',async({page})=>{
 await prepare(page);await page.goto(base+'/?card=fox-live-news',{waitUntil:'domcontentloaded'});
 const root=page.locator('#liveFoxNewsCard'),tryPlayer=root.getByRole('button',{name:'Try in-card video'});
 await tryPlayer.click();await expect(root.locator('iframe')).toHaveCount(1);
 await page.evaluate(()=>window.scrollTo(0,document.documentElement.scrollHeight));
 await expect(root.locator('iframe')).toHaveCount(0);
 await tryPlayer.click();await expect(root.locator('iframe')).toHaveCount(1);
 await page.evaluate(()=>{
  Object.defineProperty(document,'hidden',{configurable:true,value:true});
  document.dispatchEvent(new Event('visibilitychange'));
 });
 await expect(root.locator('iframe')).toHaveCount(0);
 await page.evaluate(()=>{delete document.hidden;document.dispatchEvent(new Event('visibilitychange'))});
 await tryPlayer.click();await expect(root.locator('iframe')).toHaveCount(1);
 await page.evaluate(()=>document.dispatchEvent(new CustomEvent('quantaphi:tv-playback-request',{detail:{owner:'another-player'}})));
 await expect(root.locator('iframe')).toHaveCount(0);
 await expect(root.locator('.ltv-source-first')).toBeVisible();
});
for(const width of [320,360,393,430]){
 test(`FOX source and recovery fit at ${width}px`,async({page})=>{
  await page.setViewportSize({width,height:800});
  await prepare(page);await page.goto(base+'/?card=fox-live-news',{waitUntil:'domcontentloaded'});
  const root=page.locator('#liveFoxNewsCard');
  await expect(root.locator('.ltv-source-first')).toBeVisible();
  expect(await root.evaluate(n=>n.getBoundingClientRect().width<=innerWidth)).toBe(true);
  await root.getByRole('button',{name:'Try in-card video'}).click();
  await expect(root.getByRole('button',{name:'Video unavailable? Show source'})).toBeVisible();
 });
}
test('the KYOU TV wall has immediate publisher art and only plays actual in-card video for supported channels',async({page})=>{
 await prepare(page);await page.goto(base+'/infinity-tv/kyou.html',{waitUntil:'domcontentloaded'});
 const wall=page.locator('#phiChannelCards'),kyou=wall.locator('.channelphi-kyou');
 await expect(kyou.locator('.channelphi-screen')).toBeVisible();
 await expect(kyou.locator('.channelphi-art')).toHaveAttribute('loading','eager');
 await expect(kyou.locator('iframe,video')).toHaveCount(0);
 const star=wall.locator('.channelphi-starquest');
 await star.getByRole('button',{name:'Watch StarQuest video in this card'}).click();
 await expect(star.locator('iframe')).toHaveCount(1);
 expect(await star.locator('iframe').getAttribute('src')).toContain('youtube-nocookie.com/embed/');
 await expect(kyou.locator('iframe,video')).toHaveCount(0);
});
test('the separate FOX viewer never frames entire FOX website or shows an old game score',async({page})=>{
 await prepare(page);await page.goto(base+'/infinity-tv/fox.html',{waitUntil:'domcontentloaded'});
 const root=page.locator('#foxInfinityViewer');
 await expect(root.locator('.fit-fox-poster')).toBeVisible();
 await expect(root.locator('iframe,.fit-match')).toHaveCount(0);
 await root.getByRole('button',{name:'Play LiveNOW from FOX video'}).click();
 const player=root.locator('iframe');await expect(player).toHaveCount(1);
 expect(await player.getAttribute('src')).toContain('youtube-nocookie.com/embed/live_stream');
});

test('every Infinity player owns a separate carousel card and stops when another one is selected',async({page})=>{
 await prepare(page);
 await page.goto(base+'/?card=infinityStarQuestCard',{waitUntil:'domcontentloaded'});
 const star=page.locator('#infinityStarQuestCard'),chiller=page.locator('#infinityChillerCard');
 await expect(page.locator('#oracleCardStage #infinityStarQuestCard')).toBeVisible();
 await expect(star.locator('.channelphi-independent .channelphi-screen')).toBeVisible();
 await expect(star.locator('.channelphi-airing')).toContainText('Infinity selected:');
 await expect(star.locator('.channelphi-source-links a').first()).toHaveAttribute('href','/infinity-tv/guide.html#starquest');
 await expect(star.locator('.channelphi-art')).toHaveAttribute('src',/^https:\/\/i\.ytimg\.com\/vi\//);
 await expect(star.locator('iframe')).toHaveCount(0);
 await star.getByRole('button',{name:'Watch StarQuest video in this card'}).click();
 await expect(star.locator('iframe')).toHaveCount(1);
 await page.locator('#oracleCardInventory').click();
 await page.locator('#oracleCardChooser').selectOption('infinityChillerCard');
 await expect(star.locator('iframe')).toHaveCount(0);
 await expect(page.locator('#oracleCardStage #infinityChillerCard')).toBeVisible();
 await expect(chiller.locator('.channelphi-airing')).toContainText('Infinity selected:');
 await expect(chiller.locator('.channelphi-source-links a').first()).toHaveAttribute('href','/infinity-tv/guide.html#chiller');
 for(const id of ['infinityOmniTvCard','infinityShopLcCard']){
  await page.locator('#oracleCardChooser').selectOption(id);
  await expect(page.locator('#oracleCardStage #'+id+' .channelphi-screen')).toBeVisible();
  await expect(page.locator('#'+id+' .channelphi-art')).toHaveAttribute('src',/^https:/);
 }
 await expect(page.locator('#phiChannelCards .channelphi-grid')).toHaveCount(0);
});
test('TV Guide filters real Infinity program references by day, time and network',async({page})=>{
 await prepare(page);
 await page.goto(base+'/infinity-tv/guide.html#chiller',{waitUntil:'domcontentloaded'});
 await expect(page.locator('#tvGuideNetwork')).toHaveValue('chiller');
 await expect(page.locator('#tvGuidePrograms .itvg-item')).toHaveCount(10);
 await expect(page.locator('#tvGuidePrograms .itvg-poster').first()).toHaveAttribute('src',/^https:\/\/i\.ytimg\.com\/vi\//);
 await page.locator('#tvGuideMore').click();
 await expect(page.locator('#tvGuidePrograms .itvg-item')).toHaveCount(20);
 await page.locator('#tvGuideTime').selectOption('morning');
 await expect(page.locator('#tvGuideStatus')).toContainText('12 entries');
 await page.locator('#tvGuideDay').selectOption('1');
 await expect(page.locator('#tvGuidePrograms .itvg-item').first()).toBeVisible();
 await page.locator('#tvGuideNetwork').selectOption('kyou');
 await expect(page.locator('#tvGuidePrograms .itvg-title')).toHaveText('Check KYOU TV Guide');
 await expect(page.locator('#tvGuidePrograms')).toContainText('Broadcaster schedule not imported');
 await expect(page.locator('#tvGuidePrograms a[href="https://www.kyoutv.com/programming/schedule/"]')).toBeVisible();
 await page.locator('#tvGuideNetwork').selectOption('shoplc');
 await expect(page.locator('#tvGuidePrograms a[href="https://www.shoplc.com/pages/live-tv-program-guide"]')).toBeVisible();
});
