#!/data/data/com.termux/files/usr/bin/bash
# Cart survey: specialty carts, nuance, threader across repos.
set -u
echo "=== CART FILES ==="
find "$HOME" -maxdepth 6 \( -iname '*cart*' -o -iname '*nuance*' -o -iname '*threader*' -o -iname '*thread*' \) \
  \( -name '*.py' -o -name '*.js' -o -name '*.mjs' -o -name '*.sh' -o -name '*.md' -o -name '*.json' \) 2>/dev/null \
  | grep -v node_modules | head -150
echo "=== COUNT ==="
find "$HOME" -maxdepth 6 -iname '*cart*' \( -name '*.py' -o -name '*.js' -o -name '*.mjs' -o -name '*.sh' \) 2>/dev/null | grep -v node_modules | wc -l
echo "=== NUANCE THREADER GREP ==="
grep -Ril -E "nuance|threader|specialty cart|cart.*thread|thread.*cart" \
  "$HOME/QuantaPhi" "$HOME/Infinity-Carts" "$HOME/C13B0" "$HOME/OmniGrow" "$HOME/BubblesOS" 2>/dev/null \
  | grep -v node_modules | head -50
echo "=== INFINITY CARTS ==="
ls "$HOME/Infinity-Carts" 2>/dev/null | head -50
echo "VERDICT PASS cart survey read-only"
