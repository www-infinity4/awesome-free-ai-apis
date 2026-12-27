// FlexSearch local discovery for Quick Cards (Kris integration #1, Dec 23).
// Phone-local: vendored Apache-2.0 bundle from www-infinity4/flexsearch fork
// (upstream nextapps-de/flexsearch v0.8.214 bundle). No network, no CDN.
// Exact search stays first; FlexSearch adds prefix/fuzzy discovery after it.
// Reversible: remove this file + vendor bundle and callers fall back cleanly.
import {Document} from './vendor/flexsearch.bundle.module.min.mjs';
import {searchQuickCards, lookupQuickCard} from './quick-card-search-core.mjs';

let index = null;
let cardsById = new Map();

export function buildFlexIndex(cards) {
  cardsById = new Map();
  index = new Document({
    tokenize: 'forward',
    document: {id: 'id', index: ['name', 'description', 'kind'], store: ['name']},
  });
  for (const card of cards || []) {
    if (!card || typeof card.id !== 'string' || !card.name) continue;
    if (cardsById.has(card.id)) continue;
    cardsById.set(card.id, card);
    index.add({id: card.id, name: card.name, description: card.description || '', kind: card.kind || ''});
  }
  return cardsById.size;
}

export function flexSearchCards(query, {limit = 4} = {}) {
  const q = String(query || '').trim().slice(0, 200);
  if (!q || !index) return [];
  const cap = Math.max(1, Math.min(8, Number(limit) || 4));
  const seen = new Set();
  const out = [];
  try {
    for (const field of index.search(q, {limit: cap * 2})) {
      for (const id of field.result || []) {
        if (seen.has(id)) continue;
        seen.add(id);
        const card = cardsById.get(id) || lookupQuickCard(id);
        if (card) out.push(card);
        if (out.length >= cap) return out;
      }
    }
  } catch { return []; }
  return out;
}

// Exact results first (existing behavior preserved), then FlexSearch discovery.
export function searchQuickCardsLocal(query, {limit = 4} = {}) {
  const cap = Math.max(1, Math.min(8, Number(limit) || 4));
  const exact = searchQuickCards(query, {limit: cap});
  if (exact.length >= cap) return exact;
  const seen = new Set(exact.map(c => c.id));
  const extra = flexSearchCards(query, {limit: cap}).filter(c => !seen.has(c.id));
  return [...exact, ...extra].slice(0, cap);
}

export const FLEXSEARCH_LOCAL = true;
