#!/data/data/com.termux/files/usr/bin/bash

cd "$HOME/omni-index-lab" || exit 1

exec 9>overnight.lock
flock -n 9 || exit 1

export PYTHONUNBUFFERED=1

END=$(( $(date +%s) + 28800 ))
CYCLE=0

run_component() {
    if [ -f "$1" ]; then
        echo "START: $*"
        timeout 900 python -u "$@"
        echo "EXIT: $? COMPONENT: $1"
    fi
}

while [ "$(date +%s)" -lt "$END" ]; do

    CYCLE=$((CYCLE + 1))

    echo "============================"
    echo "CYCLE: $CYCLE"
    date

    FREE=$(df -Pk "$HOME" | awk 'END {print $4}')

    if [ "$FREE" -lt 2097152 ]; then
        echo "STOP: less than 2 GB free"
        break
    fi

    run_component continual_research.py 300
    run_component brain_memory_reader.py
    run_component reading_explorer.py
    run_component semantic_learning.py
    run_component knowledge_awareness.py
    run_component brain_material_indexxer.py
    run_component material_differentiation.py
    run_component engineering_worker.py
    run_component structural_investigator.py

    if [ $((CYCLE % 6)) -eq 1 ]; then
        run_component github_intelligence.py
    fi

    echo "CHECKPOINT: $CYCLE"
    date

    sleep 300

done

echo "OVERNIGHT SESSION FINISHED"
date
