import test from 'node:test';
import assert from 'node:assert/strict';
import {readFile} from 'node:fs/promises';

const homepage=await readFile(new URL('../index.html',import.meta.url),'utf8');
const conceptPages=await Promise.all([
 readFile(new URL('../ads/lazercat/index.html',import.meta.url),'utf8'),
 readFile(new URL('../ads/illicit/index.html',import.meta.url),'utf8')
]);

test('pending sponsor concepts are not promoted or tracked from the homepage',()=>{
 assert.doesNotMatch(homepage,/\/ads\/(?:lazercat|illicit)\/|sponsor-client|data-ad-(?:click|view|campaign)/);
 assert.doesNotMatch(homepage,/<a\b[^>]*class="bodyArm (?:left|right)\b/i);
 assert.match(homepage,/<div class="bodyArm left"[^>]*inactive pending approval/);
 assert.match(homepage,/<div class="bodyArm right"[^>]*inactive pending approval/);
 assert.match(homepage,/id="mckeeCoinButton"/);
 assert.match(homepage,/id="shoplcShirtButton"/);
});

test('pending concept routes cannot activate advertisements',()=>{
 for(const page of conceptPages){
  assert.match(page,/<meta name="robots" content="noindex,nofollow">/);
  assert.match(page,/Sponsor concept inactive/);
  assert.match(page,/not active or publicly promoted/i);
  assert.match(page,/advertiser and issuer rights/);
  assert.doesNotMatch(page,/<(?:a|button|form|img|script|iframe)\b|https?:\/\/|data-ad-|gtag|sponsor-client/i);
 }
});
