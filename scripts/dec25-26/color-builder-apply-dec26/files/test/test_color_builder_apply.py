import importlib.util, json, subprocess, sys, tempfile, unittest
from pathlib import Path
spec = importlib.util.spec_from_file_location(
    'cb', Path(__file__).resolve().parents[1] / 'brain' / 'bubbles_color_builder.py')
cb = importlib.util.module_from_spec(spec); spec.loader.exec_module(cb)

class Apply(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory(); self.root = Path(self.tmp.name)
        (self.root / 'mod.py').write_text('VALUE = 1\n')
        (self.root / 'test_mod.py').write_text(
            'import unittest, mod\nclass T(unittest.TestCase):\n'
            ' def test_v(self): self.assertEqual(mod.VALUE, 2)\n')
    def tearDown(self): self.tmp.cleanup()
    def job(self, **kw):
        j = {'cart': 't', 'action': 'bump', 'source': 'mod.py',
             'edit': {'path': 'mod.py', 'find': 'VALUE = 1', 'replace': 'VALUE = 2'},
             'test': [sys.executable, '-m', 'unittest', 'test_mod']}
        j.update(kw); return j
    def test_checks_only_writes_nothing(self):
        self.assertEqual(cb.work_job(self.job(), [self.root], apply=False, home=self.root), 'accepted-check')
        self.assertEqual((self.root / 'mod.py').read_text(), 'VALUE = 1\n')
    def test_apply_edits_and_tests(self):
        self.assertEqual(cb.work_job(self.job(), [self.root], apply=True, home=self.root), 'applied')
        self.assertEqual((self.root / 'mod.py').read_text(), 'VALUE = 2\n')
    def test_test_failure_rolls_back(self):
        j = self.job(edit={'path': 'mod.py', 'find': 'VALUE = 1', 'replace': 'VALUE = 3'})
        self.assertEqual(cb.work_job(j, [self.root], apply=True, home=self.root), 'rolled-back-test-fail')
        self.assertEqual((self.root / 'mod.py').read_text(), 'VALUE = 1\n')
    def test_no_edit_spec_blocked_not_invented(self):
        j = self.job(); del j['edit']
        self.assertEqual(cb.work_job(j, [self.root], apply=True, home=self.root), 'blocked-no-edit-spec')
    def test_no_test_blocked(self):
        j = self.job(); del j['test']
        self.assertEqual(cb.work_job(j, [self.root], apply=True, home=self.root), 'blocked-no-test')
    def test_ambiguous_find_blocked(self):
        (self.root / 'mod.py').write_text('VALUE = 1\nVALUE = 1\n')
        self.assertEqual(cb.work_job(self.job(), [self.root], apply=True, home=self.root), 'blocked-ambiguous')
    def test_secret_and_escape_refused(self):
        for p in ('.env', '../outside.py', '/etc/passwd', 'api_token.py'):
            j = self.job(edit={'path': p, 'create': 'x=1\n'})
            self.assertEqual(cb.work_job(j, [self.root], apply=True, home=self.root), 'blocked-unsafe-path', p)
    def test_create_new_file_with_test(self):
        (self.root / 'test_new.py').write_text(
            'import unittest, newmod\nclass T(unittest.TestCase):\n'
            ' def test_v(self): self.assertEqual(newmod.X, 7)\n')
        j = self.job(edit={'path': 'newmod.py', 'create': 'X = 7\n'},
                     test=[sys.executable, '-m', 'unittest', 'test_new'])
        self.assertEqual(cb.work_job(j, [self.root], apply=True, home=self.root), 'applied')
    def test_create_never_overwrites(self):
        j = self.job(edit={'path': 'mod.py', 'create': 'VALUE = 9\n'})
        self.assertEqual(cb.work_job(j, [self.root], apply=True, home=self.root), 'blocked-exists')
    def test_shell_test_refused_and_rolled_back(self):
        j = self.job(test=['sh', '-c', 'true'])
        self.assertEqual(cb.work_job(j, [self.root], apply=True, home=self.root), 'rolled-back-test-fail')
        self.assertEqual((self.root / 'mod.py').read_text(), 'VALUE = 1\n')
    def test_syntax_error_blocked_before_write(self):
        j = self.job(edit={'path': 'mod.py', 'find': 'VALUE = 1', 'replace': 'VALUE = ('})
        self.assertEqual(cb.work_job(j, [self.root], apply=True, home=self.root), 'blocked-syntax')
        self.assertEqual((self.root / 'mod.py').read_text(), 'VALUE = 1\n')
    def test_commit_refused_on_main(self):
        subprocess.run(['git', 'init', '-q', '-b', 'main', str(self.root)])
        ev = cb.git_commit_push(self.job(), [self.root], commit=True, push_branch='main')
        self.assertTrue(any('refused' in e for e in ev))
    def test_knowledge_readonly_missing_ok(self):
        self.assertEqual(cb.knowledge('anything', self.root), [])

if __name__ == '__main__':
    unittest.main()
