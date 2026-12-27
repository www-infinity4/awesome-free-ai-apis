import {test,expect} from '@playwright/test';
const base='http://127.0.0.1:8799';
test.use({viewport:{width:393,height:844},isMobile:true,hasTouch:true});
test('one website address sends safe draft through original moderated publisher',async({page})=>{
 let body=null,requests=0;
 await page.route('**/api/quick-cards',route=>{
   requests++;
   body=JSON.parse(route.request().postData());
   return route.fulfill({status:201,contentType:'application/json',
    body:JSON.stringify({ok:true,cardUrl:base+'/cards/bubbleyum-test-12345',status:'unlisted'})});
 });
 await page.goto(base+'/quick-card-builder.html');
 await expect(page.locator('details.qcp-advanced')).not.toHaveAttribute('open','');
 await page.locator('[name="website"]').fill('www.bubbleyum.com');
 await page.locator('#qcpPublish').click();
 await expect(page.locator('#qcpResult')).toContainText('Card published');
 expect(requests).toBe(1);
 expect(body.website).toBe('https://www.bubbleyum.com/');
 expect(body.title).toMatch(/Bubbleyum/);
 expect(body.kind).toBe('visit');
 expect(body.description.length).toBeGreaterThan(12);
 expect(body.image).toBe('');
});
test('insecure or local URL gives explicit failure without publishing',async({page})=>{
 let attempts=0;
 await page.route('**/api/quick-cards',route=>{attempts++;return route.abort();});
 await page.goto(base+'/quick-card-builder.html');
 await page.locator('[name="website"]').fill('http://127.0.0.1');
 await page.locator('#qcpPublish').click();
 await expect(page.locator('#qcpResult')).toContainText('valid public HTTPS website');
 expect(attempts).toBe(0);
 await expect(page.locator('#qcpPublish')).toBeEnabled();
});
test('approved source selection exposes advanced fields and requires image reuse confirmation',async({page})=>{
 const image='https://example.org/item.webp', bodies=[];
 await page.route('**/api/quick-cards?limit=24',route=>route.fulfill({contentType:'application/json',body:JSON.stringify({cards:[{
  slug:'source-fixture',status:'approved',title:'Fixture source',website:'https://example.org:8443/',
  image,createdAt:new Date().toISOString(),cardUrl:'https://quantaphi.org/cards/source-fixture'
 }]})}));
 await page.route('**/api/quick-cards',route=>{
  bodies.push(JSON.parse(route.request().postData()));
  return route.fulfill({status:201,contentType:'application/json',body:JSON.stringify({ok:true,cardUrl:base+'/cards/source-fixture'})});
 });
 await page.goto(base+'/quick-card-builder.html');
 await page.getByRole('button',{name:'Build a new card for this source'}).click();
 await expect(page.locator('details.qcp-advanced')).toHaveAttribute('open','');
 await expect(page.locator('[name="image"]')).toBeFocused();
 await expect(page.locator('[name="image"]')).toHaveValue('');
 await page.locator('[name="image"]').fill(image);
 await page.locator('#qcpPublish').click();
 await expect(page.locator('#qcpResult')).toContainText('Card published');
 expect(bodies[0].website).toBe('https://example.org:8443/');
 expect(bodies[0].image).toBe('');
 await page.locator('#qcpRights').check();
 await page.locator('#qcpPublish').click();
 await expect.poll(()=>bodies.length).toBe(2);
 expect(bodies[1].image).toBe(image);
});
test('bare website address suggests the existing verified search template',async({page})=>{
 await page.goto(base+'/quick-card-builder.html');
 await page.locator('[name="website"]').fill('www.google.com');
 await page.locator('details.qcp-advanced summary').click();
 await page.locator('#qcpKind').selectOption('search');
 await expect(page.locator('[name="searchTemplate"]')).toHaveValue('https://www.google.com/search?q={query}');
});
test('invalid optional URL reopens its collapsed details without publishing',async({page})=>{
 let attempts=0;
 await page.route('**/api/quick-cards',route=>{attempts++;return route.abort();});
 await page.goto(base+'/quick-card-builder.html');
 await page.locator('[name="website"]').fill('www.example.com');
 await page.locator('details.qcp-advanced summary').click();
 await page.locator('[name="image"]').fill('not-a-url');
 await page.locator('details.qcp-advanced summary').click();
 await page.locator('#qcpPublish').click();
 await expect(page.locator('details.qcp-advanced')).toHaveAttribute('open','');
 await expect(page.locator('[name="image"]')).toBeFocused();
 expect(attempts).toBe(0);
});