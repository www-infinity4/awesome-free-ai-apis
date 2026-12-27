import test from 'node:test';
import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';
import { unifyCards, orderCards, facadeEmbedUrl } from '../src/homepage-cards-wiring.mjs';
// Local packets (in repo these import from src/*.mjs — same arrays).
import { ENTRANCE_CARDS } from '../../../entrance-cards-dec24/src/entrance-quick-cards.mjs';
import { COIN_CARD_SHOW_CARDS } from '../../../coin-card-shows-dec24/src/coin-card-shows.mjs';
import { FEATURED_VIDEOS_DEC24 } from '../../../featured-videos-dec24/src/featured-videos-dec24.mjs';
import { GROCERY_QUICK_CARDS } from '../../../grocery-quick-cards-dec24/src/grocery-quick-cards.mjs';
import { createQuantProfile, recordSignal, rankVideos } from '../../../quant-video-dec24/src/quant-video-lineup.mjs';

const cards = unifyCards({ entrance: ENTRANCE_CARDS, coin: COIN_CARD_SHOW_CARDS,
  featured: FEATURED_VIDEOS_DEC24, grocery: GROCERY_QUICK_CARDS });

test('all merged modules unify: 6 entrance + 6 coin + 3 featured + 11 grocery = 26, unique deck ids', () => {
  assert.equal(cards.length, 26);
  assert.equal(new Set(cards.map(c => c.id)).size, 26);
  assert.ok(cards.every(c => /^[a-z0-9-]+$/.test(c.deck.sourceId) && c.deck.sourceReady === 'true'));
  assert.deepEqual([...new Set(cards.map(c => c.source))].sort(),
    ['coin-card-shows', 'entrance', 'featured', 'grocery']);
});

test('music never stops: no autoplay embed is produced by unify/order; facade is tap-only and jsapi-free', () => {
  const blob = JSON.stringify(cards);
  assert.doesNotMatch(blob, /autoplay|youtube\.com\/embed|youtube-nocookie/);
  const url = facadeEmbedUrl('Oqafbyf_L3w');
  assert.match(url, /^https:\/\/www\.youtube-nocookie\.com\/embed\/Oqafbyf_L3w\?/);
  assert.doesNotMatch(url, /enablejsapi/); // card cannot post state into radio listener
  assert.throws(() => facadeEmbedUrl('bad'), /bad video id/);
});

test('grocery: ad labels + disclaimer kept, query-only cards get no invented URL, no price/stock claim', () => {
  const g = cards.filter(c => c.kind === 'grocery-ad');
  assert.equal(g.length, 11);
  assert.ok(g.every(c => c.adLabel && /check merchant/i.test(c.disclaimer)));
  assert.equal(g.filter(c => c.url).length, 2); // only the 2 productId cards
  assert.ok(g.filter(c => !c.url).every(c => c.query));
  assert.equal(g.filter(c => !c.deliverable).length, 5); // Safeway pickup-only
});

test('featured titles stay unverified; Bullet 45 keeps sold-out note, no buy claim', () => {
  assert.ok(cards.filter(c => c.source === 'featured').every(c => c.titleVerified === false));
  const bullet = cards.find(c => c.id === 'bullet-45-saint-marie');
  assert.match(bullet.note, /sold out/i);
});

test('Quant: no consent = shared order unchanged; consented profile re-ranks videos only', () => {
  assert.deepEqual(orderCards(cards).map(c => c.id), cards.map(c => c.id));
  const noConsent = createQuantProfile({ userId: 'u1' });
  assert.deepEqual(orderCards(cards, { profile: noConsent, rankVideos }).map(c => c.id),
    cards.map(c => c.id));
  let p = createQuantProfile({ userId: 'u1', consent: true });
  p = recordSignal(p, { type: 'star', video: { id: 'x', tags: ['coin'] } });
  const ordered = orderCards(cards, { profile: p, rankVideos });
  assert.equal(ordered.length, 26);
  assert.equal(new Set(ordered.map(c => c.id)).size, 26);
  assert.ok(ordered.slice(0, 14).every(c => c.kind === 'youtube')); // 5+6+3 videos first
});

test('carousel packet homepage/deck carry no test-ad wiring and no module wiring yet (blocker proof)', () => {
  const base = new URL('../../../carousel-test-ads-dec25/files/', import.meta.url);
  const html = readFileSync(new URL('index.html', base), 'utf8');
  const deck = readFileSync(new URL('oracle-card-deck.js', base), 'utf8');
  assert.doesNotMatch(html, /Neosporin Original|Blue Star Ointment|oracle-essentials-jumps|id="essentialsQuickCards"/);
  assert.doesNotMatch(deck, /#essentialsQuickCards/);
  assert.match(html, /id="oracleCardDeck"/); assert.match(html, /id="oracleCardStage"/);
  // Wiring owed, proven: none of the merged modules are referenced yet.
  assert.doesNotMatch(html + deck,
    /entrance-quick-cards|coin-card-shows|featured-videos-dec24|grocery-quick-cards|quant-video-lineup/);
  // Music risk, proven in current packet index: radio grabs FIRST youtube iframe.
  assert.match(html, /querySelector\('iframe\[src\*="youtube\.com\/embed"\]'\)/);
  assert.match(html, /id="quantaEntranceVideo"/);
});
