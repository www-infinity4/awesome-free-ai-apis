#!/data/data/com.termux/files/usr/bin/bash
set -eu
OUT="$HOME/storage/downloads/Bubbles-v70.apk"
URL="https://github.com/www-infinity4/QuantaPhi/releases/download/bubbles-preview-current/Bubbles-Preview5-Android12.apk"
echo "Downloading v70 exact asset"
curl -L "$URL" -o "$OUT"
ls -l "$OUT"
sha256sum "$OUT"
echo "EXPECTED size 85254468 sha256 2001c512890a582f445483da9ac21538fad9b37979af17283cd4646b45d73300"
termux-open "$OUT" || true
echo "NEXT tap Update, chat keyboard box/Send visible"
