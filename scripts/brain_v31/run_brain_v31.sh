#!/data/data/com.termux/files/usr/bin/bash
set -euo pipefail
HERE="$(cd -- "$(dirname -- "$0")" && pwd)"
command -v python >/dev/null || { echo "Python required"; exit 2; }
echo "=== BRAIN V3.1 AUDIT ==="
python --version
python -I -B "$HERE/brain_audit.py" --selftest
if [ "$#" -eq 0 ]; then
  echo "Fixture only: no live database opened."
  echo "Usage: bash $0 TARGET_COPY.db [LEGACY_COPY.db]"
  exit 0
fi
if [ "$#" -gt 2 ]; then
  echo "Usage: bash $0 TARGET_COPY.db [LEGACY_COPY.db]" >&2
  exit 2
fi
if [ "$#" -eq 2 ]; then
  python -I -B "$HERE/brain_audit.py" --target "$1" --source "$2"
else
  python -I -B "$HERE/brain_audit.py" --target "$1"
fi
echo "AUDIT PASS: structural checks only; no database modified."
