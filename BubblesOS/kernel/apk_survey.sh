#!/data/data/com.termux/files/usr/bin/bash
# APK survey read-only: find Bubbles APKs, versions, source, build tools.
set -u
echo "=== APK FILES ==="
find "$HOME" -maxdepth 5 -iname '*.apk' 2>/dev/null | head -50 | while read f; do
  echo "$f $(stat -c%s "$f" 2>/dev/null) bytes $(date -r "$f" '+%F %T' 2>/dev/null)"
done
echo "=== APK DIRS ==="
find "$HOME" -maxdepth 4 -type d \( -iname '*apk*' -o -iname '*android*' \) 2>/dev/null | head -30
echo "=== VERSION 69 / MANIFEST ==="
grep -Ril "versionName\|versionCode" "$HOME/.infinity" "$HOME/QuantaPhi" 2>/dev/null | head -20
grep -Rh "versionName\|versionCode" "$HOME/.infinity/bubbles-apk99" 2>/dev/null | head -20
echo "=== BUILD TOOLS ==="
for t in java javac gradle aapt aapt2 apksigner zipalign; do
  command -v $t >/dev/null && echo "$t $(command -v $t)" || echo "$t MISSING"
done
echo "=== INSTALLED ==="
command -v pm >/dev/null && pm list packages 2>/dev/null | grep -i -E "bubbles|quanta|infinity" || echo "pm unavailable in Termux"
echo "VERDICT PASS apk survey read-only, nothing changed"
