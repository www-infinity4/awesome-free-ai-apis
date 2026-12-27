#!/usr/bin/env bash
set -eu
set +x
umask 077
source_dir=$(CDPATH= cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)
cd "$HOME"
exec python3 "$source_dir/start-all.py" "$@"
