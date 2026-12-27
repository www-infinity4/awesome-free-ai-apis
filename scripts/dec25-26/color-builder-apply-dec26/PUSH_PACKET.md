# Color Builder --apply stage — packet (NOT pushed)

Found: `~/workspace/BubblesOS/brain/bubbles_color_builder.py` — `--apply`
help said "allow edits (not implemented: checks only)" and `work_job`
ignored the flag. Note: this file is the Dec 15 substitute queue-checker,
not proven to be Kris's original Omni S0; finishing its apply stage does
not make it S0.

## Files (packet `files/`, repo paths TBD on Kris approval)
- `brain/bubbles_color_builder.py` 13885B sha256 `a5477d90…a86a`
- `test/test_color_builder_apply.py` 4367B sha256 `469cfeef…458c81`
- Tests **13/13 pass**; end-to-end queue smoke: edit applied, test OK,
  checkpoint written, receipt sealed.

## What --apply now does
- Job must carry explicit `edit` (exact find→replace occurring once, or
  create-new never overwriting) + `test` argv. No edit spec = BLOCKED,
  code is never invented. No test = BLOCKED.
- Path must resolve inside an allowed root; `..`, absolute, and
  secret-named files refused. New Python syntax checked before write.
- Checkpoint backup before edit; regression test (allowlisted:
  unittest/pytest/node --test/python file, no shell, no `python -c`)
  failure or pink recheck failure rolls back automatically.
- Knowledge read-only: Omni Index Lab DB counts
  (`~/omni-index-lab/laboratory.db`, mode=ro) + Brain doc hits attached
  to receipt; never written.
- Advances immediately job-to-job (sleep removed); `--loop` bounded by
  `--max-cycles` (default 10), finished jobs not reworked.
- `--commit` commits applied change, refused on main/master/detached.
  `--push-branch NAME` pushes only if NAME == current branch and not
  main/master — Kris authorizes the branch by naming it. No merge here;
  CI/merge safeguards unchanged downstream.

## Honest limits
- Deterministic executor, not autonomous code generation: a human/AI
  seat must still author each job's edit+test. That authoring loop
  (indexer/Brain proposing edits) is not built here.
- Queue on Kris's phone (`~/.omni-builder/queue.json`) not inspected;
  existing jobs likely lack edit/test specs and will BLOCK plainly
  until specs are added — that is the next real work, not a failure.
- Not installed on phone, not pushed. Next only on Kris approval:
  copy into BubblesOS brain, phone run one fixture job, paste receipt.
