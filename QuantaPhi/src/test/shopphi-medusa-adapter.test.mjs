import { test } from 'node:test';
import assert from 'node:assert/strict';
import { createShopPhi } from '../shopphi-medusa-adapter.mjs';
test('offline local by default', () => assert.equal(createShopPhi().status(), 'offline-local'));
test('rights gate', () => assert.equal(createShopPhi().addItem({id:'a',title:'A'}).ok, false));
test('add + paid label + total', () => { const s=createShopPhi(); s.addItem({id:'a',title:'A',price:5,rightsCleared:true,paid:true}); assert.equal(s.listCart()[0].label,'Paid ad'); assert.equal(s.total(),5); });
test('no fake checkout', () => assert.equal(createShopPhi().checkout().ok, false));
test('clear', () => { const s=createShopPhi(); s.addItem({id:'a',title:'A',rightsCleared:true}); s.clear(); assert.equal(s.listCart().length,0); });
