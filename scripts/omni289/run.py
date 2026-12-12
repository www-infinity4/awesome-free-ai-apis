"""Run reviewed programs in a disposable copy with offline API fixtures."""
import json
import os
from pathlib import Path
import re
import shutil
import site
import subprocess
import sys
import tempfile

ROOT = Path(__file__).resolve().parents[2]
PYTHON = sys.executable
JOBS = [
    ("scripts/omni289/omni.py", "smart"),
    ("scripts/omni289/omni.py", "intelligent", "--grid", "--packet"),
    ("scripts/omni289/test_omni.py",),
    ("scripts/validate.py",),
    ("scripts/build.py",),
    ("scripts/build.py", "--check"),
    ("scripts/banner.py",),
    ("scripts/vortex_ai.py",),
    ("scripts/vortex_systems/compare.py",),
    ("scripts/vortex_systems/depth.py",),
    ("scripts/vortex_systems/test_compare.py",),
    ("scripts/vortex_systems/test_depth.py",),
    ("scripts/check_endpoints.py", "groq"),
    ("examples/python/basic.py",),
    ("examples/python/embeddings.py",),
    ("examples/python/failover.py",),
    ("examples/python/streaming.py",),
    ("examples/node/basic.mjs",),
    ("examples/curl.sh",),
    ("scripts/xlsx_to_json.py", "sample.xlsx"),
]


def fixtures(work):
    import openpyxl
    book = openpyxl.Workbook()
    book.remove(book.active)
    source = (work / "scripts/xlsx_to_json.py").read_text()
    for name in sorted(set(re.findall(r'wb\["([^"]+)"\]', source))):
        sheet = book.create_sheet(name)
        if name == "Usage Notes":
            sheet.append(["Topic", "Note"])
            sheet.append(["test", "offline"])
    book.save(work / "sample.xlsx")
    (work / "openai.py").write_text("""
from types import SimpleNamespace as Obj
class APIStatusError(Exception): pass
class APIConnectionError(Exception): pass
class APITimeoutError(Exception): pass
class OpenAI:
    def __init__(self, **options):
        self.chat = Obj(completions=self)
        self.embeddings = self
        self.base = options['base_url']
    def create(self, model, messages=None, input=None, stream=False):
        if input:
            return Obj(data=[Obj(embedding=[1., float('Ollama' in s or 'machine' in s)])
                             for s in input])
        if 'groq' in self.base and 'failover.py' in __import__('sys').argv[0]:
            raise APIConnectionError()
        msg = Obj(content='offline')
        response = Obj(choices=[Obj(message=msg, delta=msg)], usage=Obj(total_tokens=1))
        return [response] if stream else response
""")
    (work / "endpoint_fixture.py").write_text("""
import io, json, runpy, sys, urllib.request
models = json.load(open('data/models.json'))
def reply(req, **kwargs):
    assert req.full_url.endswith('/models')
    return io.BytesIO(json.dumps({'data':[m for m in models if m['provider']=='groq']}).encode())
urllib.request.urlopen = reply
sys.argv = sys.argv[1:]
runpy.run_path(sys.argv[0], run_name='__main__')
""")
    package = work / "node_modules/openai"
    package.mkdir(parents=True)
    (package / "index.js").write_text("""
module.exports = class OpenAI {
  constructor() {
    this.chat = {completions: {create: async () => ({choices:[{message:{content:"offline"}}]})}};
  }
}
""")
    (work / "offline.sh").write_text(
        """curl() { echo '{"choices":[{"message":{"content":"offline"}}]}'; }
readonly -f curl
source examples/curl.sh
""")


def main():
    failures = 0
    with tempfile.TemporaryDirectory() as directory:
        work = Path(directory)
        for name in ("scripts", "data", "examples"):
            shutil.copytree(ROOT / name, work / name, ignore=shutil.ignore_patterns(
                "__pycache__", "node_modules", ".env*", ".venv"))
        shutil.copyfile(ROOT / "README.template.md", work / "README.template.md")
        fixtures(work)
        env = dict(PATH=str(work) + os.pathsep + os.environ["PATH"], HOME=str(work),
                   PYTHONPATH=os.pathsep.join([str(work), site.getusersitepackages()]), PYTHONNOUSERSITE="1", PYTHONUTF8="1")
        for key in ("GROQ", "GEMINI", "OPENROUTER", "NVIDIA", "ZAI"):
            env[key + "_API_KEY"] = "offline"
        for path, *args in JOBS:
            mode = "fixture" if path.startswith("examples/") or path.endswith(
                ("check_endpoints.py", "xlsx_to_json.py")) else "local"
            cmd = [{".mjs":"node", ".sh":"bash"}.get(Path(path).suffix, PYTHON), path, *args]
            if path.endswith("curl.sh"):
                cmd = ["bash", "offline.sh"]
            if path.endswith("check_endpoints.py"):
                cmd.insert(1, "endpoint_fixture.py")
            try:
                result = subprocess.run(cmd, cwd=work, env=env, timeout=60,
                                        capture_output=True, text=True, check=True)
                output = result.stdout
                if path.endswith("curl.sh") and output.count("offline") != 6:
                    raise ValueError("Missing curl responses")
                if path.endswith("check_endpoints.py") and "listed models live" not in output:
                    raise ValueError("Endpoint fixture failed")
                if path.endswith("failover.py") and "[Google AI Studio]" not in output:
                    raise ValueError("Failover did not reach second provider")
                if path.endswith("xlsx_to_json.py") and "usage-notes: 1" not in output:
                    raise ValueError("Spreadsheet import failed")
                print("PASS", mode, path, *args)
            except (OSError, ValueError, subprocess.SubprocessError) as exc:
                failures += 1
                print("FAIL", mode, path, exc, getattr(exc, "stderr", "") or "")
    print(f"{len(JOBS)-failures}/{len(JOBS)} checks passed")
    return int(bool(failures))


if __name__ == "__main__":
    sys.exit(main())
