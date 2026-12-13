# Omni Grow

A push to main, a manual workflow run or an omni-refresh repository dispatch starts the build. There is no sleep or polling interval. Independent QuantaPhi changes are picked up on the next trigger here. A manual run must select main. Pending triggers may coalesce. The job reads the current branch tip and never force-pushes. GitHub Actions must have contents write permission and branch rules must permit the push.

The job builds a local candidate and fast-forwards main only for omni/index.json. A push with the job token avoids a recursive run. A competing push rejects a stale update. A later trigger retries from current main. Workflow logs explain failed checks. A broken or missing derived index is rebuilt. Invalid inputs, unrelated code errors and failed tests block publication. No arbitrary source rewrites, provider calls, or deployments.

To reproduce, check out QuantaPhi as a sibling directory and run from the repository root with Python 3.11 or newer.

    python scripts/validate.py
    python scripts/build.py --check
    python -m py_compile examples/python/*.py scripts/*.py
    python scripts/omni/test_grow.py
    python scripts/omni/grow.py ../QuantaPhi
    python scripts/omni/grow.py ../QuantaPhi --check

The output hashes tracked regular files except itself, joins the two Bubbles capability IDs to read-only checks, and ranks three candidates per task. Model type is mandatory (45 points). Task keywords in name or ID contribute 30, context contributes up to 15 at 128k, and renewable, permanent or local availability contributes 10. Ties use provider and model IDs. Scores are heuristics, not provider health, benchmark results or consent to spend. Change the constants in grow.py to tune weighting. Cloudflare checks inspect the Bubbles Tools manifest and entry file only. The phone's separate SQLite watcher is unchanged.

## Local work orders

From a checkout, select up to four current files by goal words and show matching excerpts and weighted candidates.

    python scripts/omni/work.py repair "failover cooldown retry"
    python scripts/omni/work.py build "vortex pressure" --draft

The optional draft flag requires a locally installed Ollama model matching a catalog ID. It ranks only installed matches, sends selected excerpts to the loopback server, and prints a JSON proposal for review. Without the flag, no server is contacted. The GitHub job never runs generated text. Stale file hashes are skipped. Run the adapter tests with python scripts/omni/test_work.py.
