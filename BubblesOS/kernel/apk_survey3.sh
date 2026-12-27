#!/data/data/com.termux/files/usr/bin/bash
# APK survey3: keyboard/chatbox + intelligence routing code locations.
set -u
OV="$HOME/QuantaPhi/android/bubbles-overlay"
echo "=== MANIFEST ==="
grep -rn -E "windowSoftInputMode|adjustResize|adjustPan|activity|exported" "$OV/app/src/main/AndroidManifest.xml" 2>/dev/null | head -30
echo "=== JAVA FILES ==="
find "$OV/app/src/main/java" -name '*.java' 2>/dev/null | head -30
echo "=== WEBVIEW KEYBOARD ==="
grep -rn -E "WebView|setSoftInput|WindowInsets|ime|keyboard|composer|chat.*input|input.*chat" "$OV/app/src/main/java" 2>/dev/null | head -40
echo "=== SITE COMPOSER CSS ==="
grep -n -E "composer|chat-input|position:.*fixed|100dvh|100vh|visualViewport" "$HOME/QuantaPhi/index.html" "$HOME/QuantaPhi/bubbles.html" 2>/dev/null | head -40
echo "=== AMBIGUOUS REPO ==="
grep -rn "ambiguous_repository_name" "$HOME/QuantaPhi" --include='*.js' --include='*.mjs' --include='*.html' 2>/dev/null | grep -v node_modules | head -20
echo "VERDICT PASS apk survey3 read-only"
