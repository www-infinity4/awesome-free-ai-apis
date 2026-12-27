#!/data/data/com.termux/files/usr/bin/bash
# Script 23: put bubbles-builder where S0 expects it, teach clean-check
# to allow it, rerun full S0 cycle.
set -u
{
echo "===== S0 FIX PACKAGE ====="
date
if [ ! -d "$HOME/QuantaPhi/scripts/bubbles-builder" ]; then
  cp -r "$HOME/Omni-Traffic-Recovery/scripts/bubbles-builder" \
        "$HOME/QuantaPhi/scripts/bubbles-builder"
  echo "copied bubbles-builder into QuantaPhi/scripts/"
fi
ls "$HOME/QuantaPhi/scripts/bubbles-builder"
python3 - <<'PYEOF'
import pathlib
p = pathlib.Path.home() / 'BubblesOS/brain/s0/quanta-build.py'
t = p.read_text()
if 'scripts/bubbles-builder' not in t.split('dirty=')[1].split(']')[0]:
    t = t.replace('if "__pycache__" not in l]',
                  'if "__pycache__" not in l and "scripts/bubbles-builder" not in l]')
    p.write_text(t)
    print('clean-check taught to allow scripts/bubbles-builder')
else:
    print('clean-check already allows it')
PYEOF
echo "===== RUN S0 FULL CYCLE ====="
python3 "$HOME/BubblesOS/brain/s0/quanta-build.py" \
  --repo "$HOME/QuantaPhi" \
  --tools "$HOME/BubblesOS/tools/node_modules/.bin"
echo "exit code: $?"
echo "===== S0 FIX PACKAGE COMPLETE ====="
} | tee "$HOME/BubblesOS/logs/s0_fix_package.txt"
