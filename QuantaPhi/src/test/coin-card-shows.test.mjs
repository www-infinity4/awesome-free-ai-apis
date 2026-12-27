import test from 'node:test';import assert from 'node:assert';
import {COIN_CARD_SHOW_CARDS,validCards,byTag,embedUrl} from '../coin-card-shows.mjs';
test('6 cards',()=>assert.equal(COIN_CARD_SHOW_CARDS.length,6));
test('ids valid unique',()=>{assert.ok(validCards());assert.equal(new Set(COIN_CARD_SHOW_CARDS.map(c=>c.videoId)).size,6);});
test('3 coin 3 card',()=>{assert.equal(byTag('coin').length,3);assert.equal(byTag('card').length,3);});
test('exact ids',()=>assert.deepEqual(COIN_CARD_SHOW_CARDS.map(c=>c.videoId),['7T7TDVreZus','2JnBblhFkqc','KgVm4744vcM','31NBZYoQ2TM','tU2Y7xhVOt4','O9Jx5XH-yHY']));
test('embed nocookie + bad id throws',()=>{assert.match(embedUrl(COIN_CARD_SHOW_CARDS[0]),/youtube-nocookie/);assert.throws(()=>embedUrl({videoId:'bad'}));});
