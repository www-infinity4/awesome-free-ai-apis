# Carousel test-ad removal packet — Kris Dec 25 18:28 CST

Kris: "The Quantaphi site shouldn't still have Neosporin and the other button they are just adds the buttons were test buttons please correct the carousel."

## What was found (repo www-infinity4/QuantaPhi, main as searched)
- `index.html`: `.oracle-essentials-jumps` div with two test buttons — "Blue Star Ointment" (`source-blue-star-ointment`) and "Neosporin Original" (`source-neosporin-original-1oz`).
- Removing buttons alone would NOT correct the carousel: hidden `#essentialsQuickCards` section + `essentials-quick-cards.mjs/css` script/link fed 5 OTC cards into `oracle-card-deck.js` harvest selector, so Neosporin/Blue Star would still rotate.
- Generic `[data-oracle-spotlight]` handler in deck kept (other shortcuts may use it).

## Changes in `files/` (repo paths preserved, NOT pushed)
1. `index.html` (236794B, sha256 4629f236…64618) — jumps div, essentials section, essentials css link + script removed. No "neosporin"/"Blue Star Ointment"/essentialsQuickCards left in homepage. Carousel deck/stage/reason remain.
2. `oracle-card-deck.js` (54371B, e6440b69…b7f) — `#essentialsQuickCards .iqc-card[data-source-id],` removed from harvest selector; other sources untouched.
3. `essentials-quick-cards.css` (1963B, 498a0898…aab) — `.oracle-essentials-jumps` rules removed.
4. `test/essentials-live-cards.test.mjs` (3568B, b7bfc5e9…400f) — homepage test inverted to negative assertions + carousel-stays assertions. Data-module tests unchanged.
5. `test/essentials-cards.browser.spec.mjs` (1312B, 39adf953…d85) — replaced button-click/Follow tests with negative browser test (buttons/section/spotlights count 0, deck/stage count 1, no horizontal overflow), incl. `?card=neosporin-original-1oz` deep link.

Essentials data module (`essentials-card-batch.mjs`, seed cards) intentionally NOT deleted — only homepage/carousel wiring removed, reversible.

## Tests run locally (fixture tree, original batch module + packet files)
- `node --check` deck + both tests: OK.
- `node --test test/essentials-live-cards.test.mjs`: **6/6 pass**.
- Negative fixture: original `index.html` swapped in → new test FAILS on `oracle-essentials-jumps` as required. Test is not vacuous.
- Browser spec NOT run here (needs Playwright + served site, CI `quanta-interactive-cards.yml` runs it); syntax-checked only.

## Push gate (needs Kris approval tap)
Branch `carousel-test-ads-dec25`, push 5 files, PR, merge only checks enumerated pass + mergeable rechecked, verify MERGED, then live PAGE-UP check + Kris phone tap that buttons/cards gone and carousel still rotates. Until then: not pushed, not live, site still shows buttons.
