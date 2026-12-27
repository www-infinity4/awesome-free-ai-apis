#!/data/data/com.termux/files/usr/bin/bash
set -u
echo "=== INFINITY-CARTS ALL ==="
ls -1 "$HOME/Infinity-Carts" 2>/dev/null | wc -l
ls -1 "$HOME/Infinity-Carts" 2>/dev/null
echo "=== AI CART DIRS ==="
find "$HOME/Infinity-Carts" -maxdepth 2 -type d -iname '*AI*' 2>/dev/null | wc -l
find "$HOME/Infinity-Carts" -maxdepth 2 -type d -iname '*AI*' 2>/dev/null | head -120
echo "=== MONGOOSE LEGACY ==="
head -80 "$HOME/Bubbles-Memory-Scripts/catalog/legacy-mongoose-carts.md" 2>/dev/null
echo "=== C13B0 NUANCE ==="
ls -l "$HOME"/C13B0-NUANCE-*.sh 2>/dev/null; head -30 "$HOME/C13B0-NUANCE-35.sh" 2>/dev/null
echo "VERDICT PASS cart survey2"
