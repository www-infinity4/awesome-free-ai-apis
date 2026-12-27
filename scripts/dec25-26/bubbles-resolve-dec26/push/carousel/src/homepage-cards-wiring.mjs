// Homepage wiring core — Dec 26 combined packet (NOT pushed).
// Unifies merged data modules (entrance #2368, coin #2369, grocery #2372,
// Quant #2373, featured #2375) into deck-harvestable Quick Cards.
// Data is INJECTED so this file tests locally against the proactivity
// packets and, in repo, imports the same arrays from src/*.mjs.
//
// Music-never-stops rules baked in:
//  - No video iframe exists until the user taps that card (facade only).
//    Coin/featured embedUrl() in the data modules is autoplay=1 — never
//    render it on load; use facadeEmbedUrl() below, on tap only.
//  - This module never touches #quantaEntranceVideo / the radio iframe.
//  - Quant ranking is consent-gated: no consent = shared order, no learning.
const YT = /^[A-Za-z0-9_-]{11}$/;
const DECK_ID = /^[a-z0-9-]+$/; // oracle-card-deck registerSourceCards gate

export function facadeEmbedUrl(videoId) {
  if (!YT.test(videoId || '')) throw new Error('bad video id');
  // Called ONLY from a tap handler. enablejsapi intentionally omitted so
  // card players cannot post onStateChange into the radio listener.
  return `https://www.youtube-nocookie.com/embed/${videoId}?autoplay=1&rel=0&playsinline=1`;
}

function videoCard(c, source) {
  const videoId = c.videoId || c.youtubeId;
  if (!YT.test(videoId || '') || !DECK_ID.test(c.id || '')) return null;
  return Object.freeze({
    id: c.id, source, kind: 'youtube', videoId, title: c.title,
    tags: Object.freeze([...(c.tags || [])]),
    titleVerified: c.titleVerified === true,
    // Deck harvest contract (oracle-card-deck.js registerSourceCards):
    deck: Object.freeze({ sourceId: c.id, sourceName: c.title, sourceReady: 'true' }),
  });
}

export function unifyCards({ entrance = [], coin = [], featured = [], grocery = [] } = {}) {
  const out = [], seen = new Set();
  const push = (card) => {
    if (!card || seen.has(card.id)) return;
    seen.add(card.id); out.push(card);
  };
  for (const c of entrance) {
    if (c.kind === 'youtube') push(videoCard(c, 'entrance'));
    else if (c.kind === 'store' && DECK_ID.test(c.id || '') && /^https:\/\//.test(c.url || '')) {
      // e.g. Bullet 45: sold-out note travels with the card; no buy claim.
      push(Object.freeze({ id: c.id, source: 'entrance', kind: 'store', title: c.title,
        url: c.url, note: c.note || '', tags: Object.freeze([...(c.tags || [])]),
        deck: Object.freeze({ sourceId: c.id, sourceName: c.title, sourceReady: 'true' }) }));
    }
  }
  for (const c of coin) push(videoCard(c, 'coin-card-shows'));
  for (const c of featured) push(videoCard(c, 'featured'));
  for (const c of grocery) {
    if (!DECK_ID.test(c.id || '') || c.price !== null || c.stock !== 'not-guaranteed') continue;
    push(Object.freeze({ id: c.id, source: 'grocery', kind: 'grocery-ad', title: c.title,
      merchant: c.merchant, adLabel: c.adLabel, disclaimer: c.disclaimer,
      deliverable: c.deliverable === true, fulfillment: c.fulfillment,
      // Query-only cards have NO url in the data: do not invent a merchant
      // search URL. Only productId cards carry a real url.
      url: c.url && /^https:\/\//.test(c.url) ? c.url : null,
      query: c.query || null, tags: Object.freeze([...(c.tags || [])]),
      deck: Object.freeze({ sourceId: c.id, sourceName: c.title, sourceReady: 'true' }) }));
  }
  return Object.freeze(out);
}

// Order video cards with Quant ranking when (and only when) a consented
// profile + rankVideos are supplied; non-video cards keep their places
// relative to each other after the ranked videos. No consent = input order.
export function orderCards(cards, { profile = null, rankVideos = null } = {}) {
  if (!profile?.consent || typeof rankVideos !== 'function') return [...cards];
  const videos = cards.filter(c => c.kind === 'youtube');
  const rest = cards.filter(c => c.kind !== 'youtube');
  return [...rankVideos(videos, profile), ...rest];
}

// DOM render (browser only; guarded so node tests import safely).
// Renders into a NEW hidden bank and tells the deck, following the
// existing quantaphi:source-cards-ready contract. The bank id must be
// added to the deck harvest selector (see BLOCKERS_AND_PACKET.md) OR
// pass bankId:'siteQuickCards' to reuse the existing bank — decide in
// repo after checking source-quick-cards.mjs does not overwrite it.
export function renderCards(cards, { document: doc, bankId = 'homepageWiringCards' } = {}) {
  if (!doc) throw new Error('document required');
  let bank = doc.getElementById(bankId);
  if (!bank) {
    bank = doc.createElement('section');
    bank.id = bankId; bank.hidden = true;
    bank.setAttribute('data-oracle-widget-bank', 'true');
    bank.setAttribute('aria-label', 'Entrance, featured and grocery Quick Cards');
    doc.body.appendChild(bank);
  }
  for (const c of cards) {
    if (bank.querySelector(`[data-source-id="${c.id}"]`)) continue; // idempotent
    const el = doc.createElement('article');
    el.className = 'iqc-card';
    el.dataset.sourceId = c.deck.sourceId;
    el.dataset.sourceName = c.deck.sourceName;
    el.dataset.sourceReady = c.deck.sourceReady;
    const kind = doc.createElement('p'); kind.className = 'iqc-kind';
    kind.textContent = c.kind === 'grocery-ad' ? c.adLabel : c.source;
    const h = doc.createElement('h3'); h.textContent = c.title;
    el.append(kind, h);
    if (c.kind === 'youtube') {
      const btn = doc.createElement('button');
      btn.type = 'button'; btn.textContent = '▶ Play video';
      btn.setAttribute('aria-label', `Play: ${c.title}`);
      btn.addEventListener('click', () => {
        const f = doc.createElement('iframe');
        f.src = facadeEmbedUrl(c.videoId); // tap-only; music iframe untouched
        f.title = c.title; f.allow = 'autoplay; encrypted-media; fullscreen; picture-in-picture';
        f.allowFullscreen = true; f.loading = 'lazy';
        f.style.cssText = 'display:block;width:100%;aspect-ratio:16/9;border:0;border-radius:9px';
        btn.replaceWith(f);
      }, { once: true });
      el.appendChild(btn);
    } else if (c.url) {
      const a = doc.createElement('a');
      a.href = c.url; a.target = '_blank'; a.rel = 'noopener noreferrer';
      a.textContent = c.kind === 'grocery-ad' ? `View at ${c.merchant} ↗` : 'View ↗';
      el.appendChild(a);
    }
    const note = c.disclaimer || c.note;
    if (note) { const p = doc.createElement('p'); p.textContent = note; el.appendChild(p); }
    bank.appendChild(el);
  }
  doc.defaultView?.dispatchEvent(new doc.defaultView.Event('quantaphi:source-cards-ready'));
  return bank;
}
