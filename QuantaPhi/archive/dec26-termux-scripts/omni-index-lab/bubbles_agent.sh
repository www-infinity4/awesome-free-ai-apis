#!/data/data/com.termux/files/usr/bin/bash

export GIT_PAGER=cat
export GH_PAGER=cat

cd "$HOME/omni-index-lab" || exit 1

mkdir -p agent-state

exec 9>agent-state/supervisor.lock
flock -n 9 || {
    echo "Bubbles supervisor already running"
    exit 1
}

END=$(( $(date +%s) + 28800 ))
CYCLE=0

run_component() {
    FILE="$1"
    shift

    if [ ! -f "$FILE" ]; then
        echo "UNAVAILABLE: $FILE"
        return
    fi

    echo "START: $FILE"

    timeout 300s python -u "$FILE" "$@"
    RC=$?

    echo "EXIT: $FILE = $RC"
}

echo "BUBBLES AGENT ONLINE"

while [ "$(date +%s)" -lt "$END" ]; do

    FREE=$(df -Pk "$HOME" | awk 'END{print $4}')

    if [ "$FREE" -lt 2097152 ]; then
        echo "STOP: storage below 2 GB"
        break
    fi

    CYCLE=$((CYCLE+1))

    echo "================================"
    echo "BUBBLES CYCLE $CYCLE"
    date
    echo "================================"

    echo "=== RESEARCH ==="
    run_component continual_research.py 180

    echo "=== KNOWLEDGE ==="
    run_component brain_memory_reader.py
    run_component reading_explorer.py
    run_component semantic_learning.py
    run_component knowledge_awareness.py

    echo "=== REASONING ==="
    run_component unified_learning.py
    run_component proof_engine.py

    echo "=== ENGINEERING ANALYSIS ==="
    run_component brain_material_indexxer.py
    run_component material_differentiation.py
    run_component engineering_worker.py
    run_component structural_investigator.py

    echo "=== LOCAL BRAIN REGRESSION ==="

    (
        cd "$HOME/QuantaPhi" || exit 1
        timeout 60s node --test \
          src/test/brain-unified-adapter.test.mjs
    )

    echo "=== CHECKPOINT ==="

    printf 'cycle=%s\nupdated=%s\n' \
      "$CYCLE" "$(date -Iseconds)" \
      > agent-state/checkpoint.tmp

    mv agent-state/checkpoint.tmp \
       agent-state/checkpoint.txt

    echo "CYCLE $CYCLE FINISHED"

    sleep 120
done

echo "BUBBLES SESSION ENDED"
