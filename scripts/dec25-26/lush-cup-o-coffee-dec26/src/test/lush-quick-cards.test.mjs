import test from 'node:test';import assert from 'node:assert';
import {LUSH_QUICK_CARDS,validCards,byTag} from '../lush-quick-cards.mjs';
test('1 card valid',()=>{assert.equal(LUSH_QUICK_CARDS.length,1);assert.ok(validCards());});
test('exact product identity',()=>{const c=LUSH_QUICK_CARDS[0];assert.equal(c.id,'lush-cup-o-coffee');assert.equal(c.merchant,'Lush');assert.match(c.title,/Cup O' Coffee Face and Body Mask/);});
test('canonical URL, tracking stripped',()=>{const c=LUSH_QUICK_CARDS[0];assert.equal(c.url,'https://www.lush.com/us/en_us/p/cup-o-coffee-face-and-body-mask');assert.ok(!c.url.includes('srsltid'));});
test('no price/stock guarantee',()=>assert.ok(LUSH_QUICK_CARDS.every(c=>c.price===null&&c.stock==='not-guaranteed'&&/check merchant/.test(c.disclaimer))));
test('ad labeled, tags findable',()=>{assert.match(LUSH_QUICK_CARDS[0].adLabel,/^Ad/);assert.equal(byTag('coffee').length,1);assert.equal(byTag('lush').length,1);assert.equal(byTag('nonexistent').length,0);});
