# Omni Index Lab restart fix + Awaken exact-key — Dec 26 packet, NOT pushed/merged

Fixes two regressions in merged work: Omni Index Lab (#2378, `853e3ae0`)
restart behavior, and Awaken indexer (#2376) taught-meaning lookup.
No merge performed; this packet is ready for Kris approval / PR.

## Files
- `src/omni_index_lab.py` 12545B sha256 `a8460d83bd99a7f115f4a65037079f4431fe6af1fc6b96420f88de6d33a3505e`
- `src/test/test_omni_index_lab.py` 10816B sha256 `306f7b20e3ceed137b8b09fe2f993a627f2aa3db0910bb5a27d5c390dcf4a9b8`
- `src/awaken-indexer.mjs` 6598B sha256 `6fd4418751e12ad23663452b21ad19c6b5bbabf041ca9b4111d69c21d8d7092d`
- `src/test/awaken-indexer.test.mjs` 4339B sha256 `7363d1fa955a8ecb17ba412ecfa36e6e2874ea5c4bcbca84c11b1d4c84d69969`
- `repro_lab.py`, `repro_awaken.mjs` — reproduction scripts (see below)

## Bug 1: Lab restart (reproduced against Dec 25 packet, then fixed)
Repro corpus 25 tokens, seed 43. Original code:
```
FAIL restart 2+2 experiments == 4 uninterrupted :: ref=4 experiments, split=2
FAIL restart 2+2 GENERATED output == 4 uninterrupted :: identical=False
FAIL interrupt mid-cycle keeps token total :: indexed=25 recorded=0
FAIL interrupt + resume == uninterrupted 4 cycles :: recorded=0 indexed=25
```
Root causes: (a) `total_tokens` was only written at the end-of-cycle
checkpoint, after ingest had already committed documents — a mid-cycle
interrupt stranded indexed tokens unrecorded, and dedupe meant the resume
never re-counted them. (b) The RNG was re-seeded from scratch on reopen,
replaying the same generated outputs, which the experiments UNIQUE dedupe
swallowed — 2+2 cycles produced 2 experiments, not 4, with different
GENERATED lines than an uninterrupted run.

Fix — restart/interrupt now equals uninterrupted over the same corpus:
- `total_tokens` updates inside the same transaction that commits each
  document; on open it is reconciled against `SUM(documents.tokens)`,
  healing databases already damaged (indexed-but-unrecorded).
- RNG state persists in meta, committed atomically with each experiment;
  reopening continues the generation sequence (seeded or not). Persisted
  state beats `--seed` on reopen — seed only starts a fresh DB.
- Each cycle's experiment result is recorded against its cycle number in
  the same transaction, so retrying a cycle interrupted after its
  experiment committed returns that output instead of generating an extra.
- Interrupt during generation rewinds the in-memory RNG to the last
  persisted state, so the retry regenerates the identical output.
- `run()` reports the last *completed* (checkpointed) cycle on interrupt;
  CYCLE line and `counts()` now include `TOTAL_TOKENS`/`total_tokens`.

Covered interrupt points (tests): between files during ingest, after
ingest before experiment, during generation, after experiment before
checkpoint, during interval sleep — each resumes to the exact
uninterrupted experiments, GENERATED lines, and totals.

## Bug 2: Awaken exact-key (reproduced, then fixed)
Original `analyzeSequence` used `TAUGHT[Number(seq)]`, so numeric
coercion made lookalikes inherit taught meanings:
```
FAIL '043' ... meaning="fights meth"   FAIL '4.3e1' ... meaning="fights meth"
FAIL '43.0', '+43', ' 43', '43 ', '0x2B' — all "fights meth"
```
Fix: taught meanings are exact-text keys only. New `taughtMeaning(exact)`
requires a string that is an own key of `TAUGHT` (`Object.hasOwn`, no
`Number()`/`String()` coercion, no trimming). `'43'` still = fights meth;
`'043'`, `'4.3e1'`, `'054'`, `43` (number), `'constructor'`, `'__proto__'`
are all UNASSIGNED. Indexes are now built in Maps and converted with
`Object.fromEntries`, so `'043'`/`'43'` stay distinct keys and
`'__proto__'`/`'constructor'` are ordinary exact keys.
Original-input behavior unchanged: report sha256 still
`287b949c76e88d664ccc67ab4de6a81329edbd412b10ea1786c314f80998ee87`,
index sizes identical (literal 7, wildcard 7, word 14, ngram 111,
numeric 5, symbol 12, byte 7).

## Reproduce / verify
```
python3 repro_lab.py            # vs original Dec 25 packet: 4 FAIL, exit 1
python3 repro_lab.py src        # vs this packet: ALL PASS, exit 0
node repro_awaken.mjs           # vs original: 7 FAIL, exit 1
node repro_awaken.mjs "$PWD/src/awaken-indexer.mjs"   # ALL PASS, exit 0
python3 -m unittest discover -s src/test -v   # 17/17 (7 original + 10 restart)
node --test src/test/awaken-indexer.test.mjs  # 10/10 (6 original + 4 exact-key)
```
CLI smoke: `--cycles 2` then rerun `--cycles 2` (seed 43) resumes at
cycle 3, EXPERIMENTS 2→4, TOTAL_TOKENS=25 throughout.

## Honest limits
- Equivalence assumes the same corpus across interrupt/resume; files added
  mid-cycle are picked up on the retried cycle (ingest dedupe makes this
  safe, but output then reflects the new corpus, as an uninterrupted run
  started later would).
- Pre-fix databases have no persisted RNG state, so the first experiment
  after upgrading may replay an old output and be deduped once; token
  totals heal automatically on open. Generation continues correctly after.
- One lab process per root assumed (unchanged); no locking added.
- Markov generation only — no AI/awake claim (unchanged). No phone
  run/tap yet; not pushed, no PR, no merge.

## Next (Kris approval only)
Branch, push 4 src/test files, PR, merge only checks enumerated pass +
mergeable rechecked, verify MERGED, phone pull/run receipt.
