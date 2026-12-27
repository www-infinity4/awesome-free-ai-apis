#!/data/data/com.termux/files/usr/bin/bash
# finish_bubbles2.sh - why is the APK fix not on the phone yet?
# One paste answers it: QuantaPhi state -> phone_sync (fast-forward pull
# only, dirty work never touched) -> apk_accept again.
# Never pushes, never deletes, never overwrites, asks for no secrets.
# Read the last NEXT line: it names which of the three causes it is.
set -u
KERNEL="$HOME/BubblesOS/kernel"
QP="$HOME/QuantaPhi"
GRADLE="$QP/android/bubbles-overlay/app/build.gradle"

version_code() {
  grep -oE 'versionCode[[:space:]]+[0-9]+' "$GRADLE" 2>/dev/null \
    | grep -oE '[0-9]+' | head -1
}

echo "=== 1 QUANTAPHI BEFORE SYNC ==="
if [ -d "$QP/.git" ]; then
  echo "branch=$(git -C "$QP" branch --show-current 2>/dev/null)"
  echo "head=$(git -C "$QP" rev-parse --short HEAD 2>/dev/null)"
  DIRTY="$(git -C "$QP" status --porcelain 2>/dev/null)"
  if [ -n "$DIRTY" ]; then
    echo "dirty_files=$(printf '%s\n' "$DIRTY" | wc -l | tr -d ' ')"
    printf '%s\n' "$DIRTY" | head -20
    echo "NOTE dirty repo = phone_sync will SKIP it, fix cannot pull in"
  else
    echo "dirty_files=0"
  fi
else
  echo "FAIL no git repo at $QP"
fi
VC_BEFORE="$(version_code)"; echo "versionCode_before=${VC_BEFORE:-MISSING}"

echo "=== 2 PHONE SYNC (pull fast-forward only) ==="
if [ -f "$KERNEL/phone_sync.sh" ]; then
  bash "$KERNEL/phone_sync.sh"
else
  echo "MISSING $KERNEL/phone_sync.sh"
fi

echo "=== 3 APK ACCEPT AFTER SYNC ==="
VC_AFTER="$(version_code)"; echo "versionCode_after=${VC_AFTER:-MISSING}"
if [ -f "$KERNEL/apk_accept.sh" ]; then
  bash "$KERNEL/apk_accept.sh"
else
  echo "MISSING $KERNEL/apk_accept.sh"
fi

echo "=== NEXT ==="
if [ -n "${VC_AFTER:-}" ] && [ "$VC_AFTER" -gt 69 ] 2>/dev/null; then
  echo "NEXT version moved past 69: install the newest APK above, tap chat, keyboard up, composer must stay visible, paste receipt"
elif [ -n "${DIRTY:-}" ]; then
  echo "NEXT QuantaPhi is dirty, so sync skipped it and v69 stayed. Paste this whole output: Bubbles names exactly which dirty files block the pull, nothing gets overwritten"
else
  echo "NEXT version still 69 after the sync attempt and QuantaPhi was not dirty: check the sync lines above (CURRENT/LOCAL-ONLY/FAIL), paste this whole output, Bubbles takes branch+head to Codex for the missing merge receipt"
fi
