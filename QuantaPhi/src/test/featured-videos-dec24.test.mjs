import test from 'node:test';import assert from 'node:assert';
import {FEATURED_VIDEOS_DEC24,validCards,byTag,embedUrl} from '../featured-videos-dec24.mjs';
test('3 cards',()=>assert.equal(FEATURED_VIDEOS_DEC24.length,3));
test('ids valid unique',()=>{assert.ok(validCards());assert.equal(new Set(FEATURED_VIDEOS_DEC24.map(c=>c.videoId)).size,3);});
test('exact ids in Kris order',()=>assert.deepEqual(FEATURED_VIDEOS_DEC24.map(c=>c.videoId),['Oqafbyf_L3w','xeBEAEWMbA8','FlTfL7w20zE']));
test('featured + trailer tags',()=>{assert.equal(byTag('featured').length,3);assert.equal(byTag('trailer').length,2);assert.equal(byTag('kris-pick').length,1);});
test('honest unverified flags',()=>assert.ok(FEATURED_VIDEOS_DEC24.every(c=>c.titleVerified===false&&c.publisherVerified===false&&c.observed==='2026-12-24')));
test('embed nocookie + bad id throws',()=>{assert.match(embedUrl(FEATURED_VIDEOS_DEC24[1]),/youtube-nocookie.*xeBEAEWMbA8/);assert.throws(()=>embedUrl({videoId:'bad'}));});
