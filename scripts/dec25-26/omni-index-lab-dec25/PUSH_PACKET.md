# Omni Index Lab upgrade packet — Kris Dec 25, NOT pushed

Upgrades pasted `~/omni-index-lab/worker.py` concept (continual fast output)
into bounded, checkpointed, deduped form. Original was `while True` infinite,
lowercased exact text away, no checkpoint/resume, unbounded files/tokens.

## Files
- `src/omni_index_lab.py` 8337B sha256 `3c2995b3bff53bc17828f4a2dbe3162d972c6b29ea17019c18670c29ae3c47af`
- `src/test/test_omni_index_lab.py` 2434B sha256 `494d3c8920c9b200981fee97fa7379c2d8532ba5f6e6d21cb9b0438250bd1d6b`

## Built
- Bounded continual: `--cycles` finite (default 10, 0 rejected), interval,
  max files/cycle 100, max file 2MB, max tokens/file 200k, gen length 80.
- Checkpoint every cycle in SQLite meta (cycle, total_tokens); rerun resumes
  numbering; Ctrl-C prints STOPPED progress saved.
- Dedupe documents SHA-256 exact bytes; experiments UNIQUE.
- Exact case preserved (no lowercasing); tracks alphabet/numeric/reverse/
  length/frequency/sequence/position/symbols; transitions depth 1–4.
- Fast flushed CYCLE line each cycle + GENERATED line; `--seed` reproducible.
- Corpus `~/omni-index-lab/corpus` .txt/.md/.json/.csv, WAL SQLite.

## Tests
`python3 -m unittest discover -s src/test -v` — **7/7 pass**
(ingest+dedupe, exact case, tracks, bounded+checkpoint resume 3→5,
unbounded rejected, experiment, oversize skipped).
Smoke: 3 cycles seed 43, CYCLE lines + GENERATED, counts verified.

## Honest limits
Markov generation only — no AI/awake claim, generated text loops on small
corpus. No corpus seeding from Kris files, no phone run/tap yet, no UI,
no novelty/utility gate (containment lab is separate proposal).
Phone: `python3 src/omni_index_lab.py --cycles 10 --interval 1` after pull.

## Next (Kris approval only)
Branch `omni-index-lab-dec25`, push/PR, merge only checks enumerated pass +
mergeable rechecked, verify MERGED, phone pull/run receipt.
