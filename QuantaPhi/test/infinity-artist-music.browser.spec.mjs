import {test,expect} from '@playwright/test';

test.use({isMobile:true,hasTouch:true});

test.beforeEach(async({page})=>{
 await page.route('https://www.youtube.com/embed/**',route=>route.fulfill({
  contentType:'text/html',body:'<!doctype html><title>Synthetic provider UI fixture</title>'
 }));
 await page.addInitScript(()=>{
  window.YT={PlayerState:{PLAYING:1,PAUSED:2,ENDED:0},Player:class{
   constructor(host,options){
    this.events=options.events;this.index=0;
    this.frame=document.createElement('iframe');
    this.frame.title='Synthetic official-player fixture';
    document.getElementById(host).append(this.frame);
    setTimeout(()=>this.events.onReady(),0);
   }
   getIframe(){return this.frame}
   getPlaylistIndex(){return this.index}
   loadPlaylist(ids,index){this.index=index;this.loadVideoById(ids[index])}
   cuePlaylist(ids,index){this.index=index;this.cueVideoById(ids[index])}
   cueVideoById(id){this.frame.src='https://www.youtube.com/embed/'+id}
   loadVideoById(id){this.cueVideoById(id);this.playVideo()}
   playVideo(){this.events.onStateChange({data:1})}
   pauseVideo(){this.events.onStateChange({data:2})}
   stopVideo(){this.frame.removeAttribute('src');this.events.onStateChange({data:0})}
  }};
 });
});

for(const width of [320,360,393]){
 test(`shared artist controls, Next and carousel continuity at ${width}px`,async({page})=>{
  await page.setViewportSize({width,height:844});
  await page.goto('http://127.0.0.1:8799/?card=classicRockOfficialMusicCard',{waitUntil:'domcontentloaded'});
  const card=page.locator('#oracleCardStage #classicRockOfficialMusicCard');
  await expect(card).toBeVisible({timeout:18000});
  await expect(page.locator('#infinityArtistDock')).toHaveCount(0);
  const address=page.url();
  await card.getByRole('button',{name:'Play Pink Floyd while shopping'}).click();
  const dock=page.locator('#infinityArtistDock'),frame=dock.locator('iframe');
  await expect(frame).toHaveAttribute('src',/\/K6qj09OHvjw$/);
  const size=await frame.boundingBox();
  expect(size.width).toBeGreaterThanOrEqual(200);
  expect(size.height).toBeGreaterThanOrEqual(200);
  await dock.getByRole('button',{name:'Next artist track'}).click();
  await expect(frame).toHaveAttribute('src',/\/HrxX9TBj2zY$/);
  await dock.getByRole('button',{name:'Pause selected artist'}).click();
  await expect(card.getByRole('button',{name:'Play Pink Floyd while shopping'})).toHaveAttribute('aria-pressed','false');
  await dock.getByRole('button',{name:'Next artist track'}).click();
  await expect(frame).toHaveAttribute('src',/\/sZCkb0F51qw$/);
  expect(await page.evaluate(()=>window.InfinityArtistMusic.isPlaying())).toBe(false);
  await dock.getByRole('button',{name:'Play selected artist'}).click();
  await frame.evaluate(el=>{el.dataset.continuity='original'});
  await page.locator('#oracleCardNext').evaluate(button=>button.click());
  await expect(frame).toHaveAttribute('data-continuity','original');
  expect(await page.evaluate(()=>window.InfinityArtistMusic.isPlaying())).toBe(true);
  expect(page.url()).toBe(address);
  expect(await page.evaluate(()=>document.documentElement.scrollWidth<=innerWidth+1)).toBeTruthy();
  await dock.getByRole('button',{name:'Stop and close music'}).click();
  await expect(dock).toBeHidden();
  await expect(frame).not.toHaveAttribute('src');
 });
}

test('Steve Miller uses the verified queue and yields to Infinity Radio',async({page})=>{
 await page.setViewportSize({width:360,height:844});
 await page.goto('http://127.0.0.1:8799/?card=steveMillerBookOfDreamsCard',{waitUntil:'domcontentloaded'});
 await expect(page.locator('#oracleCardStage #smbAlbumPlay')).toBeVisible({timeout:18000});
 await page.locator('#smbAlbumPlay').click();
 const dock=page.locator('#infinityArtistDock'),frame=dock.locator('iframe');
 await expect(frame).toHaveAttribute('src',/\/JHa1hiFYbFQ$/);
 await dock.getByRole('button',{name:'Next artist track'}).click();
 await expect(frame).toHaveAttribute('src',/\/HUv7pXgZ9NA$/);
 await page.evaluate(()=>window.dispatchEvent(new CustomEvent('infinity:music-focus',{detail:{player:'radio'}})));
 await expect(page.locator('#smbAlbumPlay')).toHaveAttribute('aria-pressed','false');
 await expect(dock.getByRole('button',{name:'Play selected artist'})).toHaveAttribute('aria-pressed','false');
});
