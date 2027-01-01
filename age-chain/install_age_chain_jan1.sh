#!/usr/bin/env bash
set -u
for p in age dte coreutils ne joe moreutils ncurses-utils plotutils texlive-bin p7zip 7zip; do echo "== $p"; pkg install -y "$p" 2>&1 | tail -2; done
for c in age dte tee ne joe pee toe ode tie 7z 7zz; do command -v "$c" || echo "MISSING $c"; done
echo "VERDICT check above - paste whole output"
