# Carousel #2383 — afternoon check, Sat Dec 26 2026 ~13:02 CST

Plain verdict: **BLOCKED on 1 check, everything else green. Not merged, site still shows the test buttons.**

## Enumerated checks (rechecked this afternoon, perPage=100)
- PR #2383 open, head `47c85fed`, base `e435b145` (lab merge; main has since
  moved to `233cee00` Lush merge, so the branch is behind main).
- 74 check runs: **72 success, 1 skipped, 1 failure**.
- The `test` job that was still running this morning finished **success**.
- Only failure: `developer-browser`
  (https://github.com/www-infinity4/QuantaPhi/actions/runs/51966522236/job/160671432259),
  failed 15:16 UTC in 2m9s, exit code 1. Public annotations show only
  "Process completed with exit code 1" + a Node 20 deprecation warning —
  no failing assertion text is readable without log access.

## What developer-browser runs
Playwright, 5 specs: developer-carousel, quick-card-one-link,
developer-discovery, developer-indexed-search, infinity-affiliates
(workflow `.github/workflows/developer-carousel-checks.yml`).
Previous run of this workflow (PR #2379 wallet retry, today 02:31 UTC)
was **success**; the two runs before that (Dec 23) also success.

## Pink read of the #2383 diff (7 files, +230/−62)
- Removes Blue Star/Neosporin jump buttons, hidden `#essentialsQuickCards`
  section, essentials css/mjs script tags; oracle deck selector drops
  `#essentialsQuickCards`; music pinned to `#quantaEntranceVideo` with
  `e.source` check; adds `src/homepage-cards-wiring.mjs` + tests
  (homepage does not reference it yet).
- Nothing in the 5 developer specs references Neosporin/Blue Star/
  essentials (checked developer-carousel + infinity-affiliates specs).
- So: either a timing flake in a homepage-load spec, or an indirect
  homepage regression. Cannot tell which without the job log.

## Next step prepared (needs Kris tap in main chat — system approval gate)
Update the #2383 branch from current main (`update_pull_request_branch`):
branch is behind main anyway, and the new head retriggers all checks.
Then merge ONLY if every enumerated check passes + mergeable rechecked,
verify MERGED — same gate Kris approved this morning. If
developer-browser fails again on the new head, it is not a flake:
get the log / reproduce locally before any merge. Do not weaken the check.

## Phone verify ready
`pull16_dec26.sh` (sha256 47427024…6013): pulls main on the phone and runs
wallet 11 + Awaken 10 + Lush 5 + lab python 17 tests; fixture-tested here
all pass, BLOCKED path tested. Buttons expected still present until #2383
merges. Run: `bash ~/storage/downloads/pull16_dec26.sh`, paste receipt.

Limits: merged ≠ live. Homepage wiring render, PAGE-UP, Kris phone tap
still owed after any merge. Wallet diagnostic merged ≠ Bits/GITs fixed.
