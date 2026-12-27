import {test,expect} from '@playwright/test';
const base='http://127.0.0.1:8799';
test.use({viewport:{width:360,height:780}});
test.beforeEach(async({page})=>{
 await page.route('**/*',route=>{
  const url=route.request().url();
  if(url.startsWith(base+'/'))return route.continue();
  return route.abort();
 });
});
test('homepage carousel has no Neosporin/Blue Star test-ad buttons or essentials cards',async({page})=>{
 await page.goto(base+'/?card=neosporin-original-1oz',{waitUntil:'domcontentloaded'});
 const deck=page.locator('#oracleCardDeck');
 await expect(deck).toHaveCount(1);
 await expect(deck.locator('#oracleCardStage')).toHaveCount(1);
 await expect(page.locator('.oracle-essentials-jumps')).toHaveCount(0);
 await expect(page.getByRole('button',{name:'Neosporin Original'})).toHaveCount(0);
 await expect(page.getByRole('button',{name:'Blue Star Ointment'})).toHaveCount(0);
 await expect(page.locator('#essentialsQuickCards')).toHaveCount(0);
 await expect(page.locator('[data-oracle-spotlight="source-neosporin-original-1oz"]')).toHaveCount(0);
 await expect(page.locator('[data-oracle-spotlight="source-blue-star-ointment"]')).toHaveCount(0);
 const horizontal=await page.evaluate(()=>document.documentElement.scrollWidth-window.innerWidth);
 expect(horizontal).toBeLessThanOrEqual(4);
});
