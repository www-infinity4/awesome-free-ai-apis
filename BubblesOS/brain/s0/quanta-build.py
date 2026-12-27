#!/usr/bin/env python3
"""S0 build stage: actual QuantaPhi package, tests, bounded Bubbles draft."""
import argparse, hashlib, json, os, pathlib, shutil, subprocess, sys, time
import urllib.request, urllib.error
from datetime import datetime, timezone

API = "https://bubbles-tools.marvaseater.workers.dev/v1/assist"
SOURCES = (
    "workers/quantaphi-site/creator-uploads.mjs",
    "youtube-creator-mixed-card.mjs",
)
TESTS = (
    "test/youtube-creator-mixed.test.mjs",
    "test/bubbles-complete-me.test.mjs",
    "test/brain-owner-work-bridge.test.mjs",
    "test/bubbles-owner-inference.test.mjs",
)
def log(color, message):
    print(f"\033[38;5;{color}m{message}\033[0m", flush=True)

def run(repo, cmd, logpath, timeout=900):
    with logpath.open("w") as f:
        try:
            p = subprocess.run(cmd, cwd=repo, stdout=f, stderr=subprocess.STDOUT,
                               timeout=timeout, check=False)
            return p.returncode
        except (OSError, subprocess.TimeoutExpired) as exc:
            f.write(type(exc).__name__ + "\n")
            return 1

class NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, *args, **kwargs):
        return None

def draft(repo, out):
    # Only these public tracked source files; never send env, local databases,
    # credentials, private paths, logs, or model-selected files.
    sources = {}
    for path in SOURCES:
        raw = subprocess.check_output(["git", "show", "HEAD:" + path], cwd=repo)
        sources[path] = raw.decode("utf-8")[:18000]
    question = ("Review the supplied public QuantaPhi code for creator feed 503s. "
                "Suggest a minimal source diff and regression test. Preserve "
                "reviewed fallback videos, report real errors, and respect upstream limits. "
                "Do not claim execution or request secrets.")
    payload = dict(request=question, input=json.dumps(sources), mcp=False,
                   context=dict(application="QuantaPhi", task="s0-build-review",
                                requireCloudflare=True))
    req = urllib.request.Request(API, data=json.dumps(payload).encode(),
                                 headers={"Content-Type":"application/json",
                                          "Accept":"application/json"}, method="POST")
    try:
        with urllib.request.build_opener(NoRedirect()).open(req, timeout=90) as res:
            raw = res.read(1024*1024+1)
            if len(raw)>1024*1024:
                raise ValueError("oversize")
            data=json.loads(raw)
        answer = data.get("output") or data.get("answer") or data.get("reply")
        if data.get("ok") is False or not isinstance(answer,str) or not answer.strip():
            return "no usable draft"
        (out/"bubbles-proposal.txt").write_text(answer)
        return "draft saved; not executed"
    except urllib.error.HTTPError as exc:
        return "HTTP " + str(exc.code) + "; no retry"
    except (OSError, ValueError):
        return "unavailable"

def main():
    p=argparse.ArgumentParser()
    p.add_argument("--repo",type=pathlib.Path,required=True)
    p.add_argument("--tools",type=pathlib.Path,default=pathlib.Path("/nonexistent-tools"),
                   help="existing esbuild/prettier bin directory")
    p.add_argument("--bubbles-review",action="store_true")
    args=p.parse_args()
    repo=args.repo.resolve()
    tools=args.tools.resolve()
    os.umask(0o077)
    dirty=[l for l in subprocess.check_output(["git","status","--porcelain"],cwd=repo,text=True).splitlines() if "__pycache__" not in l and "scripts/bubbles-builder" not in l]
    if dirty:
        sys.exit("Use a clean QuantaPhi checkout; no local work will be overwritten.")
    origin=subprocess.check_output(["git","remote","get-url","origin"],cwd=repo,text=True).strip()
    if origin not in ("https://github.com/www-infinity4/QuantaPhi.git",
                      "https://github.com/www-infinity4/QuantaPhi",
                      "git@github.com:www-infinity4/QuantaPhi.git"):
        sys.exit("Expected the authorized QuantaPhi repository.")
    revision=subprocess.check_output(["git","rev-parse","HEAD"],cwd=repo,text=True).strip()
    out=pathlib.Path.home()/"OmniGrow"/"builds"/(
        datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%S")+"-"+revision[:10])
    out.mkdir(parents=True,exist_ok=False)
    files=subprocess.check_output(["git","ls-files","-z"],cwd=repo).split(b"\0")
    receipt=dict(revision=revision,tracked_files=sum(bool(x) for x in files),
                 tests="not run",package="not built",bubbles="not requested",
                 deployed=False)
    log(215,"ORANGE | S0 QuantaPhi " + revision[:12])
    log(81,"BLUE | Run focused source tests")
    receipt["tests"]="pass" if run(repo,["node","--test",*TESTS],out/"tests.log")==0 else "fail"
    log(84 if receipt["tests"]=="pass" else 203,"GREEN | Tests: "+receipt["tests"])
    if receipt["tests"]=="pass":
        if all((tools/name).is_file() for name in ("esbuild","prettier")):
            log(81,"BLUE | Compile original Bubbles builder package")
            rc=run(repo,["bash","scripts/bubbles-builder/build.sh",str(tools),str(out/"package")],
                   out/"build.log")
            receipt["package"]="built" if rc==0 else "failed"
            if rc==0:
                archive=shutil.make_archive(str(out/"bubbles-builder"),"zip",out/"package")
                receipt["archive_sha256"]=hashlib.sha256(pathlib.Path(archive).read_bytes()).hexdigest()
                receipt["artifact_files"]=sum(f.is_file() for f in (out/"package").rglob("*"))
        else:
            receipt["package"]="blocked: build tools missing"
    if args.bubbles_review:
        log(141,"PURPLE | Request one source-grounded Bubbles proposal")
        receipt["bubbles"]=draft(repo,out)
    (out/"receipt.json").write_text(json.dumps(receipt,indent=2)+"\n")
    log(221,json.dumps(receipt,indent=2))
    log(215,"Receipts: "+str(out))
    return 0 if receipt["tests"]=="pass" and receipt["package"]=="built" else 1

if __name__=="__main__":
    sys.exit(main())
