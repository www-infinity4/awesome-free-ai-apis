# Carousel + wiring blockers — verified Dec 26 (no merge, no spend, nothing pushed)

## Carousel packet: VERIFIED, ready, NOT pushed
`~/workspace/proactivity/carousel-test-ads-dec25/` — 5 files, hashes re-checked
Dec 26 and match PUSH_PACKET prefixes: index.html `4629f236…64618`,
oracle-card-deck.js `e6440b69…b7f`, essentials-quick-cards.css `498a0898…aab`,
test/essentials-live-cards.test.mjs `b7bfc5e9…400f`,
test/essentials-cards.browser.spec.mjs `39adf953…d85`.
(Note: packet text sizes are off — actual index.html 237214B not 236794B,
deck 54471B not 54371B. Hashes are the truth.)
- Homepage carries no Neosporin/Blue Star buttons, no `#essentialsQuickCards`,
  no essentials css/mjs link; deck harvest selector no longer includes
  `#essentialsQuickCards`; carousel deck/stage/reason remain. Re-proven by
  test 6 in `test/homepage-cards-wiring.test.mjs` (6/6 pass, Dec 26).
- `node --check` deck + both tests: OK.
- Full 6/6 essentials test could NOT be re-run from the packet alone:
  `ERR_MODULE_NOT_FOUND …/files/essentials-card-batch.mjs` — the unchanged
  data module is not in the packet (by design; it lives in repo root).
  The 5 data tests are unchanged; the 1 changed homepage test was re-run
  standalone here and passes. In repo/CI the full file should run 6/6 —
  that run is still owed, do not claim it from this packet alone.
- Browser spec syntax-checked only; needs Playwright + served site
  (CI `quanta-interactive-cards.yml`). Not run here.
- Site still shows the test buttons until push → merge (checks enumerated
  pass + mergeable rechecked) → live PAGE-UP → Kris phone tap.

## Wiring owed: PROVEN, all five modules unwired
Entrance #2368, coin #2369, grocery #2372, Quant #2373, featured #2375 are
merged data modules. Dec 26 grep of carousel-packet index.html + deck:
**zero references** to any of them. Data tests re-run Dec 26, all pass:
entrance 5/5, coin 5/5, featured 6/6, grocery 7/7, Quant 7/7.
Cards waiting: 6 + 6 + 11 + (Quant ranking) + 3 = **26 cards**
(14 video, 1 store, 11 grocery-ad).

## Music-never-stops: current code breaks it three ways (fix in packet)
In packet index.html Infinity Radio script (~line 2174-2207):
1. `frame()` = `document.querySelector('iframe[src*="youtube.com/embed"]')`
   — the FIRST YouTube iframe in the DOM. Any wired video card rendered
   above `#quantaEntranceVideo`, or moved into the deck stage above it,
   gets hijacked as "the radio": its src replaced with a shuffled track.
2. `window message` listener has no origin/source check: ANY iframe
   posting `onStateChange info=0` (ended) or `onError` calls `load(pick())`,
   restarting the music mid-track when a card video ends/errors.
3. Coin/featured data-module `embedUrl()` is `autoplay=1` — rendering
   those iframes on load steals audio / fights the entrance music.
Plus: visibility-resume `playVideo` also targets that first iframe.

### Exact music fix (apply in same PR as carousel — same file)
```diff
-  function frame(){ return document.querySelector('iframe[src*="youtube.com/embed"]'); }
+  function frame(){ return document.getElementById('quantaEntranceVideo'); }
   window.addEventListener('message',function(e){
+    var f0=frame(); if(!f0||e.source!==f0.contentWindow) return;
     try{ var d=JSON.parse(e.data);
```
And card videos render as tap-only facades with no `enablejsapi`
(see `src/homepage-cards-wiring.mjs` `facadeEmbedUrl`) so they can
never post state into the radio listener or autoplay over the music.
User tapping a card video still overlaps music by their choice —
nothing in wiring pauses/stops `#quantaEntranceVideo`.

## Combined wiring packet prepared here
- `src/homepage-cards-wiring.mjs` (6587B, `ea8a08c6…3110`) — injected-data
  unify/order/render core: 26 cards, deck harvest contract
  (`iqc-card` + `data-source-id` `/^[a-z0-9-]+$/` + `data-source-ready=true`
  + `quantaphi:source-cards-ready` event), facade-only video, grocery
  adLabel/disclaimer kept, query-only grocery cards get NO invented URL
  (only 2 productId cards link), featured `titleVerified:false` preserved,
  Bullet 45 sold-out note preserved, Quant consent-gated (no consent =
  shared order, nothing learned).
- `test/homepage-cards-wiring.test.mjs` (4459B, `2e2fff77…e057`) — **6/6 pass**
  Dec 26 against the real packet data modules + carousel files.
  In repo, change its imports from `../../../<packet>/src/…` to the
  merged `src/…` paths (same arrays) — one-line-per-import change.

## Precise blockers before this can go live (in order)
1. **Kris approval tap** — carousel packet + wiring are prepared, not pushed.
   One combined PR is recommended (carousel + music fix + wiring touch
   index.html/deck together; two PRs would conflict on the same files).
2. **Stale-base check** — carousel index/deck are a Dec 25 snapshot.
   Rebase/verify against current main before push; do not overwrite
   Dec 25-26 merges. If main's index moved, re-apply the 4 removals +
   music fix onto current main instead of pushing snapshot files whole.
3. **Bank choice** — deck harvests `#siteQuickCards .iqc-card[…]` etc.
   (deck line 212). Either (a) add `#homepageWiringCards` to that selector
   (deck edit, in combined PR), or (b) render into `#siteQuickCards` —
   only after checking `source-quick-cards.mjs` in repo does not
   overwrite/append-race that bank. Not determinable from packets.
4. **Are `src/*.mjs` web-served?** Wiring imports merged modules from
   `src/`; if the site does not serve `src/`, copy arrays or move modules
   to root like other `/*-quick-cards.mjs`. Verify in repo/Pages config.
5. **Quick Cards count tests** — adding 26 cards will break any count
   assertion (mall branch already had 112 vs 110). Find + update the
   count test in repo in the same PR; never weaken it silently.
6. **Live title/play verification owed** — entrance/coin titles generic,
   featured `titleVerified:false, publisherVerified:false`. Render as-is;
   no verified claim until live check + Kris phone tap/play.
7. **Grocery routing/disclosure** — 9 of 11 grocery cards are query-only
   (no merchant URL in data); Safeway pickup-only locality and
   delivery-to-50150 unconfirmed; merchant-rights/affiliate disclosure
   decision owed at wiring. Packet renders them link-less with disclaimer.
8. **Quant consent UI** — ranking core is consent-gated and stores
   nothing; no consent UI/storage exists yet, so live wiring ships in
   shared-order mode until Kris approves a consent surface.
9. **CI + live proof owed** — full essentials 6/6 in repo, Playwright
   browser spec, checks enumerated pass, mergeable rechecked, MERGED
   verified, live PAGE-UP (buttons gone, carousel rotates, music keeps
   playing across card flips/video end), Kris phone tap. None done yet.
