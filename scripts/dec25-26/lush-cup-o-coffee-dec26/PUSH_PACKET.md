# Quick Card Lush Cup O' Coffee packet — Kris Dec 26
Status: prepared + tested, NOT pushed (needs Kris approval).
Kris ask: Quick Card for https://www.lush.com/us/en_us/p/cup-o-coffee-face-and-body-mask (tracking parameter stripped in card).
Verified Dec 26 2026 on merchant page: "Cup O' Coffee Face And Body Mask | LUSH"; exfoliating coffee balanced with organic agave/bentone gel, vanilla/cocoa; JSON-LD offer 18 USD, InStock at check time; made in Canada; organic fair trade coffee shade-grown in Peru, roasted in Toronto. Observed price/stock recorded here only — card itself price:null, stock:'not-guaranteed', disclaimer "Ad — check merchant for current price, stock, and delivery/pickup availability."
Tests: 5/5 pass (node --test src/test/lush-quick-cards.test.mjs).
Repo: www-infinity4/QuantaPhi. Proposed branch: lush-cup-o-coffee-dec26
Files:
- src/lush-quick-cards.mjs 215f02e7b02658e0233dbe4920147d859dd221f275dfe4b19212f4d89f058f67 1423
- src/test/lush-quick-cards.test.mjs b74d5b75bb6c8b8d822a88e6a2fa0b92d9061ea8abd4a9b69104a4e3bd27d716 993
Card (1): lush-cup-o-coffee, section 'beauty', kind 'product-ad', merchant Lush, adLabel "Ad — Lush", canonical URL, tags beauty/lush/coffee/mask/face/body/exfoliating. Data-only module, reversible delete 2 files.
Honest limit: module only — Quick Cards homepage/carousel wiring/count, live price/stock/delivery-to-50150 check, merchant rights/affiliate disclosure, Kris phone tap owed. No affiliate/paid placement claimed.
Next: Kris approval -> branch/push/PR, merge only checks enumerated pass + mergeable rechecked, verify MERGED, live check + Kris phone tap.
