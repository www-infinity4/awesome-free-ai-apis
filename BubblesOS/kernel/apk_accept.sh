#!/data/data/com.termux/files/usr/bin/bash
# APK accept: pink check for Codex APK fix (keyboard / fixer / version).
# Read-only. Run AFTER pulling the fix into ~/QuantaPhi and downloading new APK.
# PASS here = code checks only. Final proof is Kris tapping chat on the phone.
set -u
OV="$HOME/QuantaPhi/android/bubbles-overlay"
FAIL=0
echo "=== 1 VERSION (must be > 69) ==="
VC=$(grep -oE 'versionCode[[:space:]]+[0-9]+' "$OV/app/build.gradle" 2>/dev/null | grep -oE '[0-9]+' | head -1)
echo "versionCode=${VC:-MISSING}"
if [ -n "${VC:-}" ] && [ "$VC" -gt 69 ]; then echo "OK version"; else echo "FAIL version still 69 or missing - fix not pulled"; FAIL=1; fi
echo "=== 2 KEYBOARD MainActivity adjustResize ==="
if grep -A2 'MainActivity' "$OV/app/src/main/AndroidManifest.xml" 2>/dev/null | grep -q 'adjustResize'; then
  echo "OK MainActivity adjustResize"
else echo "FAIL MainActivity adjustResize missing"; FAIL=1; fi
echo "=== 3 IME INSETS in code ==="
if grep -rqiE 'WindowInsets|ime\(\)|setOnApplyWindowInsets|visualViewport' "$OV/app/src/main/java" "$HOME/QuantaPhi/bubbles.html" "$HOME/QuantaPhi/index.html" 2>/dev/null; then
  echo "OK insets handling present"
else echo "FAIL no IME insets handling found"; FAIL=1; fi
echo "=== 4 FIXER not a repo name ==="
if grep -rqiE 'fixer|stopword|repair.*verb|intent.*repair' "$HOME/QuantaPhi/workers/infinity-brain-clock/direct-github.mjs" "$HOME/QuantaPhi/test/bubbles-direct-github.test.mjs" 2>/dev/null; then
  echo "OK fixer/repair-intent handling present"
  grep -rniE 'fixer|stopword' "$HOME/QuantaPhi/workers/infinity-brain-clock/direct-github.mjs" "$HOME/QuantaPhi/test/bubbles-direct-github.test.mjs" 2>/dev/null | head -5
else echo "FAIL no fixer handling - ambiguous_repository_name bug still live"; FAIL=1; fi
echo "=== 5 NEWEST APK ON PHONE ==="
find "$HOME" -maxdepth 4 -name '*.apk' -printf '%T@ %s %p\n' 2>/dev/null | sort -rn | head -3 | while read -r t s p; do echo "$s bytes $p"; sha256sum "$p"; done
if [ "$FAIL" -eq 0 ]; then echo "VERDICT PASS apk code checks - now tap chat, keyboard up, composer must stay visible"
else echo "VERDICT FAIL apk not ready - paste this whole output to Bubbles"; fi
