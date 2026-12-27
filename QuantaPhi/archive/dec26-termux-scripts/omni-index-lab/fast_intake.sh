#!/data/data/com.termux/files/usr/bin/bash

cd "$HOME/omni-index-lab" || exit

while true; do
    python -u knowledge_intake.py
    sleep 5
done
