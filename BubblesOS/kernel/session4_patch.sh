#!/data/data/com.termux/files/usr/bin/bash
# Script 88: Brain inventory 25 real tables (chunks/FTS/empty excluded).
set -u
{
echo "===== SESSION4 PATCH ====="
date
cd "$HOME/BubblesOS/session4-code"
cp rebuild.py rebuild.py.orig
sed -i "s/'rogers-consensus':28/'rogers-consensus':25/" rebuild.py
grep -n KINDS rebuild.py | head -1
python3 -m unittest 2>&1 | tail -4
echo "===== SESSION4 PATCH COMPLETE ====="
} | tee "$HOME/BubblesOS/logs/session4_patch.txt"
