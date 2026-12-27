# Combined carousel + music + wiring push packet — Dec 26, NOT pushed

Gate: Kris approval tap first. No merge/spend done by this packet.

## One PR, in this order (same files — do not split)
Branch suggestion: `carousel-wiring-dec26` (repo www-infinity4/QuantaPhi)
1. Carousel test-ad removal: 5 files from
   `~/workspace/proactivity/carousel-test-ads-dec25/files/`
   (index.html, oracle-card-deck.js, essentials-quick-cards.css,
   test/essentials-live-cards.test.mjs, test/essentials-cards.browser.spec.mjs)
   — AFTER stale-base check vs current main (see BLOCKERS_AND_PACKET.md #2).
2. Music fix in index.html radio script: pin `frame()` to
   `#quantaEntranceVideo` + `e.source` check (exact diff in blockers file).
3. Wiring: add `src/homepage-cards-wiring.mjs` + its test (imports repointed
   to merged `src/*.mjs`), homepage module script tag importing the five
   merged data modules, `renderCards(unifyCards({...}))`, and bank choice
   (deck selector `#homepageWiringCards` OR verified `#siteQuickCards`).
4. Update Quick Cards count test for +26 cards, in the open.

## Proof required before "done" is claimed
- node --test: essentials 6/6 (in repo, batch module present),
  homepage-cards-wiring 6/6, entrance 5/5, coin 5/5, featured 6/6,
  grocery 7/7, Quant 7/7.
- Playwright essentials browser spec green in CI.
- PR checks enumerated pass + mergeable rechecked → merge → MERGED verified.
- Live PAGE-UP: Neosporin/Blue Star buttons + cards gone, carousel rotates,
  entrance music keeps playing across card flips and a card video ending.
- Kris phone tap/play. Until then: prepared, not live.
