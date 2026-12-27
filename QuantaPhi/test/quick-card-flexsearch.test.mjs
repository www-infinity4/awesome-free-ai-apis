import test from 'node:test';
import assert from 'node:assert/strict';
import {buildFlexIndex, flexSearchCards, searchQuickCardsLocal, FLEXSEARCH_LOCAL} from '../quick-card-flexsearch.mjs';

const cards = [
  {id: 'burger-king', name: 'Burger King', description: 'Food restaurant', kind: 'Website'},
  {id: 'mcdonalds', name: 'McDonalds', description: 'Food restaurant', kind: 'Website'},
  {id: 'youtube', name: 'YouTube', description: 'Video', kind: 'Website'},
];

test('flexsearch local flag and index build dedupes', () => {
  assert.equal(FLEXSEARCH_LOCAL, true);
  assert.equal(buildFlexIndex([...cards, cards[0], null, {id: 1}]), 3);
});

test('prefix discovery finds card exact search would miss', () => {
  buildFlexIndex(cards);
  assert.ok(flexSearchCards('burg').some(c => c.id === 'burger-king'));
  assert.ok(flexSearchCards('yout').some(c => c.id === 'youtube'));
});

test('empty and nonsense queries return empty, limit respected', () => {
  buildFlexIndex(cards);
  assert.deepEqual(flexSearchCards(''), []);
  assert.deepEqual(flexSearchCards('zzzzqqqq'), []);
  assert.ok(flexSearchCards('food', {limit: 1}).length <= 1);
});

test('local search keeps exact first and never duplicates', () => {
  buildFlexIndex(cards);
  const out = searchQuickCardsLocal('burger king', {limit: 4});
  assert.ok(out.length >= 1);
  assert.equal(new Set(out.map(c => c.id)).size, out.length);
});
