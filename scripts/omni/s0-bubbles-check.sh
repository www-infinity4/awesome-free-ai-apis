#!/usr/bin/env bash
# S0 connection check using the existing owner-approved Moltnook workflow.
# No browser secrets, new grants, token extraction, arbitrary commands or writes.
set -euo pipefail
umask 077
repo=www-infinity4/Moltnook
workflow=bubbles-owner-message.yml
mode="${1:-status}"
case "$mode" in
 status) task=five_day_status ;;
 chat) task=chat_acceptance ;;
 *) echo "Usage: bash s0-bubbles-check.sh [status|chat]" >&2; exit 2 ;;
esac
export GH_PROMPT_DISABLED=1
gh auth status >/dev/null 2>&1 || { echo "Use your authorized GitHub CLI sign-in first."; exit 1; }
echo "S0 | Requesting existing Moltnook workflow: $task"
gh workflow run "$workflow" --repo "$repo" --ref main -f "task=$task"
echo "Request accepted by GitHub; not proof of Bubbles connectivity."
echo "Open the new matching run, inspect the selected job and actual receipt:"
echo "https://github.com/$repo/actions/workflows/$workflow"
echo "Or list recent runs: gh run list -R $repo -w $workflow -e workflow_dispatch -L 5"
echo "Stop on denied/expired approval. Do not retry through public routes."
