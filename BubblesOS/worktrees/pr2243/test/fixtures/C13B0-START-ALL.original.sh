#!/data/data/com.termux/files/usr/bin/bash
set -eu
set +x
umask 077
cd "$HOME"
ROOT="$HOME/.infinity"
STATE="$ROOT/start-all"
SELF="$HOME/C13B0-START-ALL.sh"
PRIVATE="$ROOT/mesh-private"
RUNTIME="$ROOT/runtime/20f1f3b3b1b5b72dafec4315ca72b018ff159e8b"
ENTRY="$RUNTIME/distributed-vault/mesh-runner.mjs"
TOKEN="$ROOT/termux-brain/tunnel.token"
mkdir -p "$STATE"

scan() {
  echo 'YELLOW: STARTUP CANDIDATES (not executed)'
  find "$HOME" -maxdepth 6 \
    \( -type d \( -name .git -o -name node_modules -o -name .cache -o -name storage \) -prune \) -o \
    \( -type f \( -iname '*start*.sh' -o -iname '*server*.sh' -o -name control.sh -o -name mesh-runner.mjs -o -name server.py -o -name server.js -o -name '*watchdog*.sh' \) -print \) \
    2>/dev/null | sort -u > "$STATE/startup-files.txt"
  head -80 "$STATE/startup-files.txt"
  echo "Full inventory: $STATE/startup-files.txt"
  df -h "$HOME" | tail -1
}
health() {
  curl -fsS --max-time 3 http://127.0.0.1:18789/health 2>/dev/null | grep -q 'infinity-mesh-local-v1'
}
local_start() {
  if health; then echo 'GREEN: LOCAL BRAIN ONLINE'; return 0; fi
  if [ ! -s "$ENTRY" ] || [ ! -s "$PRIVATE/mesh.sqlite" ] || [ ! -s "$PRIVATE/owner.token" ]; then
    echo 'RED: LOCAL RUNTIME MISSING; inventory saved; no substitute database created'
    return 1
  fi
  if ! command -v node >/dev/null || ! command -v pgrep >/dev/null; then
    echo 'RED: node or pgrep missing'; return 1
  fi
  if pgrep -f '[m]esh-runner.mjs' >/dev/null; then
    echo 'RED: EXISTING MESH PROCESS UNHEALTHY; not duplicating or killing it'
    return 1
  fi
  (cd "$RUNTIME"; export MESH_HOST=127.0.0.1 MESH_PORT=18789 MESH_DB="$PRIVATE/mesh.sqlite"; export MESH_OWNER_TOKEN="$(cat "$PRIVATE/owner.token")"; exec nohup node "$ENTRY") >> "$PRIVATE/server.log" 2>&1 </dev/null 9>&- 8>&- &
  for i in $(seq 1 10); do
    if health; then echo 'GREEN: LOCAL BRAIN ONLINE'; return 0; fi
    sleep 1
  done
  echo 'RED: LOCAL BRAIN START UNVERIFIED'; return 1
}
tunnel_start() {
  if ! command -v cloudflared >/dev/null || [ ! -s "$TOKEN" ]; then
    echo 'YELLOW: EXISTING TUNNEL CREDENTIAL OR BINARY UNAVAILABLE'; return 0
  fi
  if ! command -v pgrep >/dev/null; then echo 'YELLOW: CANNOT CHECK DUPLICATE TUNNEL'; return 0; fi
  if pgrep -x cloudflared >/dev/null; then
    echo 'BLUE: CLOUDFLARED PROCESS EXISTS; route not verified'; return 0
  fi
  nohup cloudflared tunnel run --token-file "$TOKEN" >> "$STATE/tunnel.log" 2>&1 </dev/null 9>&- 8>&- &
  echo 'BLUE: TUNNEL START REQUESTED; route not verified'
}
mode="${1:---all}"
case "$mode" in --scan) scan; exit 0;; --local|--all|--watch) ;; *) echo 'Usage: --all | --local | --scan | --watch'; exit 2;; esac
command -v flock >/dev/null || { echo 'RED: flock missing; duplicate protection unavailable'; exit 1; }
exec 9>"$STATE/start.lock"
if [ "$mode" = --watch ]; then
  exec 8>"$STATE/watch.lock"
  flock -n 8 || exit 0
  failures=0
  while :; do
    sleep 60
    flock -n 9 || continue
    if health; then
      failures=0
      flock -u 9
      continue
    fi
    if local_start; then
      failures=0
      flock -u 9
    else
      flock -u 9
      failures=$((failures+1))
      if [ "$failures" -ge 3 ]; then echo 'RED: LOCAL WATCHDOG STOPPED AFTER 3 FAILURES'; exit 1; fi
      sleep 240
    fi
  done
fi
flock -n 9 || { echo 'BLUE: STARTUP ALREADY RUNNING'; exit 0; }
scan
if [ "$mode" = --all ] && command -v termux-wake-lock >/dev/null; then termux-wake-lock >/dev/null 2>&1 || true; fi
local_start || exit 1
if [ "$mode" = --all ]; then
  tunnel_start
  flock -u 9
  if (flock -n 7) 7>"$STATE/watch.lock"; then
    nohup bash "$SELF" --watch >> "$STATE/watch.log" 2>&1 </dev/null 9>&- 8>&- &
    echo 'GREEN: LOCAL WATCHDOG LAUNCH REQUESTED'
  else
    echo 'BLUE: LOCAL WATCHDOG ALREADY RUNNING'
  fi
fi
echo 'BLACK: NO NEW ROUTES, REMOTE JOBS OR PAID AI REQUESTS ISSUED BY LAUNCHER'
