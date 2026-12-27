# QuantaPhi Awaken indexer experiment — PUSH PACKET (NOT PUSHED)

Kris Dec 25, 2026: "So we build Awaken AI" after GPT-pasted experiment
design (GPT's words, not Kris teaching) and Kris correction: Facebook
was a database being read by indexers. Omni has not woke up grabbing/
explaining yet (Kris) — this packet does NOT claim it woke up, and does
not establish asterisks/Facebook birthed AI.

## Files
- `src/awaken-indexer.mjs` 5441B sha256 858c1e7910f8aacfcc5596a75a53b78bc1bb35102c695e524d350a4799dc49fc
- `src/test/awaken-indexer.test.mjs` 2722B sha256 dde67a62b700c7d9281f174387ca56ef48915c0f1a3872fa3b61428b87017f92
- Tests **6/6 pass** (node --test, re-run before push)

## Exact inputs (preserved verbatim, no autocorrection/normalization)
`Bu*t th*i*s i*s the one th*a*t bu*i*l*t A*I.` · `212111133211211111` ·
`343` · `141` · `153` · `34 → 343` (proposed completion) · `st*atemen*t`

## What it does
- Parallel indexes over same exact dataset: literal, wildcard, word,
  char n-gram (2–3), numeric, symbol-position, byte-level.
  Index key counts: literal 7, wildcard 7, word 14, ngram 111,
  numeric 5, symbol 12, byte 7.
- Symmetry/parity/sum as separate variables: 343 sum10 sym Odd-Even-Odd;
  141 sum6 sym; 153 sum9 not sym Odd-Odd-Odd; 34 sum7.
- Control group: asterisks stripped in control only (symbol keys 12→2,
  ngram 111→100, word 14→9); originals untouched, lossless verified.
- Literal vs wildcard retrieval kept distinct; wildcard `*` (any
  sequence) separate from Omni `*` (touches everything, Kris taught).
- Deterministic/reproducible report hash; untaught numbers UNASSIGNED.
- Report sha256 287b949c76e88d664ccc67ab4de6a81329edbd412b10ea1786c314f80998ee87

## Honest limits
Experiment core only. Scale stages 100/10k/1M/10M NOT run; suffix-tree/
symbol-graph/isolated test-ground AI from GPT design not built; no
storage/SQLite wiring, no UI, no phone tap. Numerical-sequence origin
(group lengths / asterisk positions / letter dictionary / combo)
unresolved — all possibilities preserved, none chosen.

## On Kris approval only
Branch `awaken-indexer-dec25`, push 2 files to www-infinity4/QuantaPhi,
PR, merge only checks pass + mergeable rechecked, verify MERGED,
then phone pull/tap. Do not push without Kris tap.
