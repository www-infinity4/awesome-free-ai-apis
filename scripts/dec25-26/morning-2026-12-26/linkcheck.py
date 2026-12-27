import re, concurrent.futures, urllib.request, urllib.error, ssl, json, pathlib
src = pathlib.Path.home()/"workspace/proactivity/toy-api-brain-dec25/src/toy-api-brain-catalog.mjs"
text = src.read_text()
urls = re.findall(r'https?://[^"\' )]+', text)
print("urls found", len(urls), "unique", len(set(urls)))
def check(u):
    for method in ("HEAD","GET"):
        try:
            req = urllib.request.Request(u, method=method, headers={"User-Agent":"Mozilla/5.0 (compatible; link-check/1.0)"})
            with urllib.request.urlopen(req, timeout=12) as r:
                return u, r.status, r.geturl()
        except urllib.error.HTTPError as e:
            if method=="HEAD" and e.code in (403,405,501):
                continue
            return u, e.code, u
        except Exception as e:
            if method=="HEAD":
                continue
            return u, f"ERR:{type(e).__name__}:{e}", u
    return u, "ERR:unknown", u
results=[]
with concurrent.futures.ThreadPoolExecutor(max_workers=5) as ex:
    for r in ex.map(check, urls):
        results.append(r)
        print(r[1], r[0], "->", r[2] if r[2]!=r[0] else "")
pathlib.Path.home().joinpath("workspace/proactivity/morning-2026-12-26/linkcheck.json").write_text(json.dumps(results,indent=1))
ok=[r for r in results if isinstance(r[1],int) and 200<=r[1]<400]
blocked=[r for r in results if r[1] in (401,403,429)]
bad=[r for r in results if r not in ok and r not in blocked]
print(f"\nSUMMARY total={len(results)} ok={len(ok)} blocked_auth_bot={len(blocked)} bad={len(bad)}")
for r in blocked: print("BLOCKED",r)
for r in bad: print("BAD",r)
