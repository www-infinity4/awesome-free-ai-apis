import test from 'node:test';import assert from 'node:assert';
import {GROCERY_QUICK_CARDS,validCards,byFulfillment,deliverableCards,pickupCards,byTag} from '../grocery-quick-cards.mjs';
test('11 cards valid',()=>{assert.equal(GROCERY_QUICK_CARDS.length,11);assert.ok(validCards());});
test('unique ids',()=>assert.equal(new Set(GROCERY_QUICK_CARDS.map(c=>c.id)).size,11));
test('5 Safeway pickup-only not deliverable',()=>{const s=pickupCards();assert.equal(s.length,5);assert.ok(s.every(c=>c.merchant==='Safeway'&&c.fulfillment==='pickup-only'&&/Pickup only/.test(c.adLabel)));});
test('6 Walmart deliverable labeled',()=>{const w=deliverableCards();assert.equal(w.length,6);assert.ok(w.every(c=>c.merchant==='Walmart'&&c.fulfillment==='delivery'&&/Deliverable/.test(c.adLabel)));assert.equal(byFulfillment('delivery').length,6);});
test('exact Walmart product ids',()=>{assert.equal(GROCERY_QUICK_CARDS.find(c=>c.id==='walmart-ghana-chocolate').productId,'21429957272');assert.equal(GROCERY_QUICK_CARDS.find(c=>c.id==='walmart-pearls-olives').productId,'13404154304');});
test('no price/stock guarantee anywhere',()=>assert.ok(GROCERY_QUICK_CARDS.every(c=>c.price===null&&c.stock==='not-guaranteed'&&/check merchant/.test(c.disclaimer))));
test('Kris items present both sides',()=>{for(const t of ['morel','cheese','bread','olives','beet'])assert.equal(byTag(t).length,2,t);assert.equal(byTag('ghana').length,1);});
