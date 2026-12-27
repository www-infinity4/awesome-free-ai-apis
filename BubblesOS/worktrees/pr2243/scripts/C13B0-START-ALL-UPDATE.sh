#!/usr/bin/env bash
set -euo pipefail
set +x
umask 077
cd ~
for command_name in python3 curl sha256sum mktemp; do
  command -v "$command_name" >/dev/null || { printf 'BLOCKED: existing %s is required\n' "$command_name"; exit 1; }
done
source_ref=fix/1907-termux-service-management-20261205
if [ -n "${C13B0_SOURCE_REF:-}" ]; then
  [[ "$C13B0_SOURCE_REF" =~ ^[0-9a-f]{40}$ ]] || { echo 'BLOCKED: source ref must be a full reviewed commit SHA'; exit 1; }
  source_ref="$C13B0_SOURCE_REF"
fi
update_directory=$(mktemp -d "$HOME/C13B0-start-all-update.XXXXXXXX")
trap 'rm -f "$update_directory/start-all.py" "$update_directory/local-workloads.py" "$update_directory/install-start-all.py"; rmdir "$update_directory" 2>/dev/null || true' EXIT
while read -r expected_digest file_name; do
  curl --fail --silent --show-error --location --proto '=https' --tlsv1.2 \
    --retry 1 --max-time 45 --max-filesize 262144 \
    "https://raw.githubusercontent.com/www-infinity4/QuantaPhi/$source_ref/distributed-vault/$file_name" \
    -o "$update_directory/$file_name"
  printf '%s  %s\n' "$expected_digest" "$update_directory/$file_name" | sha256sum -c -
done <<'C13B0_CHECKSUMS'
dff01e0ced42071a879f66560120fd007de2eae131dd92124bda1058ba04656d start-all.py
8f17f6d12fc101041afa904ea976533b0a28ce2a49e08ec16491099b6cb088a7 local-workloads.py
2782bc29a250d23e98eec935b644d78d699810a622a85d9feaf3926b3ca40ead install-start-all.py
C13B0_CHECKSUMS
python3 "$update_directory/install-start-all.py"
bash "$HOME/C13B0-START-ALL.sh" --status
echo 'Existing launcher updated; services were not restarted. Existing watch-lock adoption and start-all delegation require phone verification.'
