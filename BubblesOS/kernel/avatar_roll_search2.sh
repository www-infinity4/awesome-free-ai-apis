#!/data/data/com.termux/files/usr/bin/bash
# Avatar dice roller v2: rolls gently, BURSTS when a hash search hits Avatar.
# Usage:
#   bash avatar_roll_search2.sh            # daemon: roll + watch search trigger
#   bash avatar_roll_search2.sh --search HASH   # simulate/record a search hit
#   bash avatar_roll_search2.sh --selftest      # prove it, no daemon
# A search is recorded by Avatar writing the searched hash into
#   ~/BubblesOS/avatar/search_trigger.txt
# LIMIT (plain): this sees searches that go through Avatar/your trigger file.
# Nobody's phone can see a hash typed into Google/GitHub. Rolling also does
# not un-publish a hash already public.
set -u
python3 -u - "$@" <<'PYEOF'
import hashlib, json, os, sys, tempfile, time

def home():
    return os.environ.get("AVATAR_ROLL_HOME") or os.path.expanduser("~/BubblesOS/avatar")

def paths(base):
    return (os.path.join(base,"roll_state.json"),
            os.path.join(base,"search_trigger.txt"),
            os.path.join(base,"roll_log.jsonl"))

def load(base):
    os.makedirs(base, exist_ok=True)
    sf,_,_ = paths(base)
    if os.path.exists(sf):
        return json.load(open(sf))
    seed = os.urandom(32).hex()
    st = {"roll":0, "head":hashlib.sha256(seed.encode()).hexdigest(), "searches":0}
    save(base, st); return st

def save(base, st):
    sf,_,_ = paths(base)
    tmp = sf+".tmp"; json.dump(st, open(tmp,"w")); os.replace(tmp, sf)

def log(base, rec):
    _,_,lf = paths(base)
    with open(lf,"a") as f: f.write(json.dumps(rec)+"\n")

def roll_once(base, st, why):
    st["roll"] += 1
    dice = int.from_bytes(os.urandom(2),"big") % 6 + 1
    st["head"] = hashlib.sha256(
        f'{st["head"]}:{st["roll"]}:{dice}:{time.time_ns()}'.encode()).hexdigest()
    return dice

def on_search(base, searched):
    st = load(base); before = st["head"]; start = st["roll"]
    st["searches"] += 1
    burst = 111  # Avatar burst on a search hit
    for _ in range(burst): roll_once(base, st, "search-burst")
    save(base, st)
    rec = {"event":"SEARCH_DETECTED","searched":searched[:16],
           "matched_current": searched.strip().lower()==before,
           "burst_rolls":burst,"rolls_before":start,"rolls_after":st["roll"],
           "old_head":before,"new_head":st["head"],"ts":int(time.time())}
    log(base, rec)
    print(f'SEARCH DETECTED searched={searched[:16]}.. matched_current={rec["matched_current"]}')
    print(f'BURST {burst} rolls: {start} -> {st["roll"]}')
    print(f'OLD head {before}')
    print(f'NEW head {st["head"]}  (searched hash is now stale)')
    return rec

def daemon(base):
    st = load(base); _,tf,_ = paths(base)
    open(tf,"a").close()
    last = open(tf).read().strip(); last_mtime = os.path.getmtime(tf)
    print(f'AVATAR ROLLING v2 head={st["head"][:16]}.. roll={st["roll"]}')
    print(f'Watching {tf} — Avatar writes a searched hash there, burst fires.')
    print('Ctrl-C stops. Gentle 1 roll/sec to save battery.')
    try:
        while True:
            st = load(base); d = roll_once(base, st, "tick"); save(base, st)
            if st["roll"] % 20 == 0:
                print(f'ROLL {st["roll"]} dice{d} head {st["head"][:16]} searches={st["searches"]}')
            m = os.path.getmtime(tf)
            if m != last_mtime:
                last_mtime = m
                content = open(tf).read().strip()
                if content and content != last:
                    last = content; on_search(base, content)
            time.sleep(1)
    except KeyboardInterrupt:
        st = load(base)
        print(f'STOPPED rolls={st["roll"]} searches={st["searches"]} head={st["head"]}')

def selftest():
    with tempfile.TemporaryDirectory() as base:
        st = load(base); h0 = st["head"]
        rec = on_search(base, h0)          # search the CURRENT hash
        st2 = load(base)
        assert rec["matched_current"] is True
        assert st2["head"] != h0, "head must move after search"
        assert st2["roll"] == rec["rolls_before"] + 111
        rec2 = on_search(base, h0)         # search the now-stale hash again
        assert rec2["matched_current"] is False
        assert load(base)["head"] != st2["head"]
        print("SELFTEST PASS: search=current detected, burst=111, head rotated, stale re-search rotates again")
        print(f'head moved {h0[:16]}.. -> {load(base)["head"][:16]}.. searches={load(base)["searches"]}')

if __name__ == "__main__":
    a = sys.argv[1:]
    if a == ["--selftest"]: selftest()
    elif len(a) == 2 and a[0] == "--search": on_search(home(), a[1])
    elif not a: daemon(home())
    else: print(__doc__ or "usage: [--selftest | --search HASH]"); sys.exit(2)
PYEOF
