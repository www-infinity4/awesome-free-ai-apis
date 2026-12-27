#!/usr/bin/env bash
# Termux / Node 24: bounded traffic recovery checks; no deploy or credential access.
set -euo pipefail
cd "$(git rev-parse --show-toplevel)"
command -v node >/dev/null
command -v curl >/dev/null
umask 077
out="$(mktemp -d "${TMPDIR:-/tmp}/omni-traffic.XXXXXXXX")"
echo "Receipts: $out"
git rev-parse HEAD > "$out/source-revision.txt"
git status --porcelain > "$out/worktree-status.txt"
failed=0
probe() {
  local name="$1" url="$2" code
  if code="$(curl --silent --show-error --connect-timeout 8 --max-time 18 --output /dev/null --write-out '%{http_code}' "$url" 2>>"$out/probe-errors.txt")"; then
    printf '%s %s\n' "$name" "$code" | tee -a "$out/http-status.txt"
    case "$code" in 2??) ;; *) failed=1;; esac
  else
    printf '%s transport_error\n' "$name" | tee -a "$out/http-status.txt"
    failed=1
  fi
}
suite() {
  local name="$1"; shift
  if node --test "$@" > "$out/$name.log" 2>&1; then
    printf '%s PASS\n' "$name" | tee -a "$out/tests.txt"
  else
    printf '%s FAIL (see log)\n' "$name" | tee -a "$out/tests.txt"
    failed=1
  fi
}
echo 'P0 | Creator feed and Infinity Phi'
probe creator 'https://quantaphi.org/api/creator-uploads?channel=UC6ySmwN_K8fGGD2EKLQdEGA'
probe phi 'https://quantaphi.org/infinity-phi/phi/'
probe phi-build 'https://quantaphi.org/infinity-phi/phi/build/'
probe studio-build 'https://quantaphi.org/infinity-phi/studio/build/'
suite creator test/youtube-creator-mixed.test.mjs
echo 'P1 | Bubbles project intake and Brain source tests'
probe home 'https://quantaphi.org/'
probe bubbles 'https://quantaphi.org/bubbles.html'
suite bubbles test/bubbles-complete-me.test.mjs test/brain-owner-work-bridge.test.mjs test/bubbles-owner-inference.test.mjs
echo 'P2 | Search discovery'
probe robots 'https://quantaphi.org/robots.txt'
probe sitemap 'https://quantaphi.org/sitemap.xml'
node scripts/bubbles-builder/brief.mjs 'Fix creator feed 503; verify Infinity Phi traffic and Bubbles Brain runner (ticket 2274).' > "$out/bubbles-brief.txt"
cat "$out/bubbles-brief.txt"
printf '\nReview the brief in signed-in Bubbles, select the existing repair issue and review the ordered jobs before starting.\n'
printf 'HTTP success alone is not a rendered-page, signed runner, or deployment verification.\n'
printf 'Receipts: %s\n' "$out"
exit "$failed"
