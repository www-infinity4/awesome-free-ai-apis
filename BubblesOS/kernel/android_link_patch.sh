#!/data/data/com.termux/files/usr/bin/bash
# BubblesOS script 10: Android/Termux Python has no os.link (hard links
# restricted). Patch session2-stage publish steps to fall back to an
# exclusive-create copy. Staging only; live kernel untouched.
set -u
STAGE="${STAGE:-$HOME/BubblesOS/session2-stage}"
PY="$(command -v python3 || command -v python)"
cd "$STAGE" || exit 1
"$PY" <<'PYEOF'
import pathlib
helper = '''
def _publish_no_clobber(tmp, dest):
    # Android/Termux: os.link may not exist. Fall back to O_EXCL copy.
    if hasattr(os, 'link'):
        os.link(tmp, dest)
        return
    fd = os.open(dest, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
    try:
        with open(tmp, 'rb') as src:
            while True:
                chunk = src.read(65536)
                if not chunk:
                    break
                os.write(fd, chunk)
        os.fsync(fd)
    finally:
        os.close(fd)

'''
for name, old, new in [
    ('kernel/backup.py',
     "        os.link(tmp,dest) # atomic no-clobber on private Termux filesystem",
     "        _publish_no_clobber(tmp,dest)"),
    ('api/keys.py',
     "            os.link(tmp,path)",
     "            _publish_no_clobber(tmp,path)"),
]:
    p = pathlib.Path(name)
    text = p.read_text()
    if '_publish_no_clobber' in text:
        print(name, 'already patched')
        continue
    assert old in text, name
    text = text.replace(old, new)
    # insert helper after imports (first blank line after import block)
    lines = text.splitlines(True)
    idx = 0
    for i, line in enumerate(lines):
        if line.startswith(('import ', 'from ')):
            idx = i + 1
    lines.insert(idx, helper)
    p.write_text(''.join(lines))
    print(name, 'patched')

# test that itself uses os.link: skip that sub-check where unsupported
p = pathlib.Path('tests/test_session2.py')
text = p.read_text()
if "hasattr(os,'link')" not in text:
    text = text.replace(
        "        os.link(self.key,self.root/'alias')",
        "        os.link(self.key,self.root/'alias') if hasattr(os,'link') else None")
    p.write_text(text)
    print('tests/test_session2.py patched')
PYEOF
echo "===== RERUN TESTS ====="
"$PY" -m unittest discover -s tests 2>&1 | tail -4
"$PY" -c "import os; print('os.link available:', hasattr(os,'link'))"
