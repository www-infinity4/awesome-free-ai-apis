#!/data/data/com.termux/files/usr/bin/bash
# APK survey2 read-only: versionCode/name, workflow, modules.
set -u
for f in "$HOME/QuantaPhi/android/bubbles-one/app/build.gradle" \
         "$HOME/QuantaPhi/android/bubbles-overlay/app/build.gradle" \
         "$HOME/QuantaPhi/android/infinity-platinum/app/build.gradle" \
         "$HOME/QuantaPhi/.github/workflows/bubbles-android.yml"; do
  echo "=== $f ==="
  [ -f "$f" ] && grep -n -E "versionCode|versionName|applicationId|minSdk|targetSdk|compileSdk|runs-on|gradle|assemble|upload-artifact|release" "$f" | head -40 || echo MISSING
done
echo "=== MODULES ==="; ls "$HOME/QuantaPhi/android" 2>/dev/null
echo "=== APK99 ==="; ls -lh "$HOME/.infinity/bubbles-apk99" 2>/dev/null | head -20
echo "=== GIT ==="; git -C "$HOME/QuantaPhi" log --oneline -5 2>/dev/null; git -C "$HOME/QuantaPhi" status --porcelain 2>/dev/null | head
echo "VERDICT PASS apk survey2 read-only"
