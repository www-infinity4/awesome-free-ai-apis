# Omni Socket Builder

Run in the root of your Termux checkout. Requires Python 3.9+ and Git.

    python scripts/steer/omni.py --hours 8

It builds immediately, then checks for a changed local HEAD or notes every five minutes. A foreground session ends after the current cycle when time expires. Leave Termux running. Android may suspend it. Repeating the command reuses verified checkpoints. Without --hours it runs once. Use --interval 60 for minute checks or --force for a fresh pass.

## Second Termux session

    cd ~/Infinity-Carts
    python scripts/steer/omni.py status
    termux-open ~/.omni-builder/index.html
    python scripts/steer/omni.py rebuild
    python scripts/steer/omni.py stop

Stop requests take effect between stages or after the current pass. Ctrl+C interrupts immediately. A private Unix socket in ~/.omni-builder accepts status, rebuild and stop only. No TCP port. If sockets are unavailable the same commands use private files. Select --files to force this mode. One instance per Termux home.

## Inputs and results

    python scripts/steer/omni.py --task "finish the mobile layout and verify" --notes ~/approved-notes.txt

Use a selected UTF-8 text file up to 2 MB. Only matching line numbers are retained from notes. The default task uses the earlier layout example. The builder reads committed files from local Git, including hidden files. It never pulls, pushes or runs indexed code. Restart after updating the builder itself. No remote chat access, inference API or automated repairs.

The four stages write private local files under ~/.omni-builder. A different task replaces the previous report.

1. Avatar ranks potential sources by literal task terms and records paths, line numbers, Git blob IDs and Steer scores in context.json. These are candidates, not verified owner decisions.
2. Complete Me creates queue.json with syntax issues first, Steer handoffs and up to ten possible unchecked items per file.
3. Pretty builds the standalone searchable index.html dashboard. This changes the report only.
4. Continuity Doctor validates counts, consistency and the dashboard hash in checks.json. Syntax parsing covers UTF-8 Python and JSON, not runtime behavior. Binary files, symlinks, submodules and blobs over 2 MB receive no text analysis.

The checkpoint records a SHA-256 digest per completed stage. A changed input invalidates the pipeline. Damaged outputs rebuild from the first mismatch. Check for phase ready before opening files. An offline status shows the last completed checks even if a newer build was interrupted.

Run tests with python -B -m unittest discover -s scripts/steer.

## S · E · T

Open a standalone view from the most recent local index, even while the builder is running.

    python scripts/steer/omni.py view && termux-open ~/.omni-builder/socket.html

S centers a file at zero. Tap −3 through +3 to recenter, or use the arrows. The initial target is scripts/steer/omni.py when available. E shows counts in seven equal-range sections across the whole path list. Tap a section to jump to its middle. T searches the entire indexed path, check label and Git blob ID list. Match arrows skip unrelated entries. Relative offsets still refer to the original list. Tap the center to return to S. Keyboard shortcuts work with the search field unfocused.

This is an offline snapshot. No browser control starts a server or sends data. Rerun view to pick up a newer index. Restart the builder after an update to use the new code for future builds.
