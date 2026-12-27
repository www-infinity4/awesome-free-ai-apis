#!/data/data/com.termux/files/usr/bin/bash
# apk_v70_get.sh - find the Bubbles v70 APK release asset, download it,
# hash-check it, and open the Android installer. No secrets, no tokens.
# Code checks already PASSed on phone (versionCode 70, adjustResize, IME,
# fixer). This only gets the actual .apk file onto the phone.
set -u
REPO="${REPO:-www-infinity4/QuantaPhi}"
if [ -n "${OUTDIR:-}" ]; then
  OUT="$OUTDIR"
elif [ -d "$HOME/storage/downloads" ]; then
  OUT="$HOME/storage/downloads"
else
  OUT="$HOME/BubblesOS/downloads"
fi
mkdir -p "$OUT" || { echo "FAIL cannot make $OUT"; exit 1; }
echo "APK V70 GET repo=$REPO out=$OUT"

# 1) Ask GitHub (public releases, no login) what APK assets exist.
#    API_JSON_FILE is only for offline staging tests.
PICK="$(REPO="$REPO" API_JSON_FILE="${API_JSON_FILE:-}" python3 - <<'PY'
import json, os, sys, urllib.request
repo = os.environ["REPO"]
src = os.environ.get("API_JSON_FILE") or ""
try:
    if src:
        data = json.load(open(src))
    else:
        req = urllib.request.Request(
            f"https://api.github.com/repos/{repo}/releases?per_page=20",
            headers={"Accept": "application/vnd.github+json",
                     "User-Agent": "bubbles-apk-get"})
        data = json.load(urllib.request.urlopen(req, timeout=30))
except Exception as e:
    print(f"ERR {e}"); sys.exit(0)
cands = []
for rel in data if isinstance(data, list) else []:
    for a in rel.get("assets") or []:
        name = a.get("name") or ""
        if name.lower().endswith(".apk"):
            score = 0
            low = (name + " " + (rel.get("tag_name") or "")).lower()
            if "70" in low: score += 10
            if "preview5" in low or "69" in low: score -= 10
            cands.append((score, rel.get("published_at") or "",
                          name, a.get("browser_download_url") or "",
                          a.get("size") or 0, a.get("digest") or "",
                          rel.get("tag_name") or ""))
if not cands:
    print("NONE"); sys.exit(0)
cands.sort(reverse=True)
score, pub, name, url, size, digest, tag = cands[0]
print("\t".join([str(score), tag, name, url, str(size), digest]))
PY
)"
echo "PICK $PICK"
case "$PICK" in
  ERR*)  echo "FAIL GitHub releases unreachable - paste this whole output to Bubbles"; exit 1;;
  NONE)  echo "FAIL no .apk release asset found in $REPO - paste this whole output to Bubbles"; exit 1;;
esac
IFS="$(printf '\t')" read -r SCORE TAG NAME URL SIZE DIGEST <<EOF
$PICK
EOF
if [ "${SCORE:-0}" -lt 10 ]; then
  echo "FAIL newest APK asset '$NAME' (tag $TAG) does not look like v70 - not downloading a maybe-old build"
  echo "NEXT paste this whole output to Bubbles; Codex must name the v70 asset"
  exit 1
fi
echo "ASSET tag=$TAG name=$NAME size=$SIZE"

# 2) Download (skip if the exact file is already here and size matches).
DEST="$OUT/$NAME"
if [ -f "$DEST" ] && [ "$(wc -c < "$DEST" | tr -d ' ')" = "$SIZE" ]; then
  echo "ALREADY HERE $DEST"
else
  echo "DOWNLOADING $NAME ..."
  curl -L --fail --progress-bar -o "$DEST.part" "$URL" || {
    echo "FAIL download failed - paste this whole output to Bubbles"; exit 1; }
  mv "$DEST.part" "$DEST"
fi

# 3) Verify: size must match the release record; sha256 must match the
#    release digest when GitHub published one.
GOT_SIZE="$(wc -c < "$DEST" | tr -d ' ')"
SHA="$(sha256sum "$DEST" | awk '{print $1}')"
echo "FILE $DEST"
echo "SIZE got=$GOT_SIZE want=$SIZE"
echo "SHA256 $SHA"
if [ "$GOT_SIZE" != "$SIZE" ]; then
  echo "FAIL size mismatch - do not install, paste this whole output to Bubbles"; exit 1
fi
case "$DIGEST" in
  sha256:*)
    if [ "$SHA" != "${DIGEST#sha256:}" ]; then
      echo "FAIL sha256 mismatch vs release digest - do not install, paste this whole output to Bubbles"
      exit 1
    fi
    echo "OK sha256 matches release digest";;
  *) echo "NOTE no release digest published; size matches, sha256 above is the receipt";;
esac

echo "VERDICT PASS v70 APK on phone and hash-checked"
echo "NEXT install it, open Bubbles, tap chat, keyboard up - composer must stay visible above keyboard"
if command -v termux-open >/dev/null 2>&1; then
  echo "Opening installer..."
  termux-open "$DEST" || echo "NOTE installer did not open - tap $NAME in Downloads yourself"
fi
