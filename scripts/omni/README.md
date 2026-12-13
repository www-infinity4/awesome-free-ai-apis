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

## Live Termux monitor

Run in a second session with Python 3 and an authenticated GitHub CLI.

    python scripts/omni/watch.py --interval 3

This read-only monitor checks main every 5 seconds by default (minimum 3), checks Actions every 15 seconds when idle or at the selected interval when busy, and reads ~/OmniGrow/current/body.db when it changes. It backs off on errors. Use --once for a snapshot. Stop with q or Ctrl+C. Running continuously consumes mobile data and battery.

Events are observed changes. Browse rotates saved rows independently of GitHub activity. The first index read establishes a baseline. The delta view shows additions (+), edits (~) and removals (-) since the preceding changed index. Fast pushes may be grouped. Picks are catalog scores, not inference calls. This monitor never writes to the phone database or triggers builds.

- f files, m model picks, b builds, l local database, d last delta
- Space pauses row movement, j and k step, + and - adjust speed
- r requests an early check subject to cooldown, q quits

## Build offline programs

Run the watcher with --build to also create versioned tools from the published index. The dashboard reports source changes separately from changed tool contents. The first build writes three tools and unchanged runs reuse the existing version. This mode writes under ~/OmniGrow/tools only. It uses fixed program templates. Source names and catalog records are JSON data.

    python scripts/omni/watch.py --build --interval 3
    python ~/OmniGrow/tools/current/find.py vortex
    python ~/OmniGrow/tools/current/route.py repair
    python ~/OmniGrow/tools/current/ticket.py repair vortex > vortex-ticket.json

The finder searches paths, the router reports ranked options, and the ticket combines path hits, adapters and candidates as a local review proposal. It does not open a GitHub issue, run model calls or edit the matched files. Each successful build also uploads the three tested programs as the omni-tools Actions artifact for seven days.
