#!/data/data/com.termux/files/usr/bin/bash
# Script 11: the hard-link alias sub-check cannot run where os.link
# does not exist (Android). Guard the assertion, rerun tests.
set -u
STAGE="${STAGE:-$HOME/BubblesOS/session2-stage}"
PY="$(command -v python3 || command -v python)"
cd "$STAGE" || exit 1
"$PY" <<'PYEOF'
import pathlib
p = pathlib.Path('tests/test_session2.py')
text = p.read_text()
old = """        os.link(self.key,self.root/'alias') if hasattr(os,'link') else None
        with self.assertRaises(ValueError): read_key(self.key)"""
new = """        if hasattr(os,'link'):
            os.link(self.key,self.root/'alias')
            with self.assertRaises(ValueError): read_key(self.key)"""
if old in text:
    p.write_text(text.replace(old, new))
    print('test patched')
else:
    print('already patched or pattern changed')
PYEOF
"$PY" -m unittest discover -s tests 2>&1 | tail -4
