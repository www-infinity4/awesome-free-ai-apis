import unittest
from unittest.mock import patch, MagicMock
from concurrent.futures import Future
import phi

SHA='1'*40
PATH=phi.ASSETS[0]


class TestPhi(unittest.TestCase):
    def test_stale_work_is_separate(self):
        b=phi.Board()
        b.auth='verified'
        b.jobs=[dict(status='working',phase='stale_working'),dict(status='queued'),dict(status='working')]
        self.assertIn('1 working  1 stale', b.brain_label())
        self.assertEqual([phi.display_state(x) for x in sorted(b.jobs,key=phi.job_priority)],['working','queued','stale'])
        self.assertEqual(b.jobs[0]['status'],'working')

    def test_deploy_lag(self):
        b=phi.Board()
        b.accept('tree',(SHA,{PATH:phi.blob(b'old')}),0)
        self.assertFalse(b.diff)
        b.accept(PATH,(phi.blob(b'old'),None),1)
        self.assertTrue(b.matches(PATH))
        b.accept('tree',('2'*40,{PATH:phi.blob(b'new')}),3)
        self.assertEqual(b.diff,['~ '+PATH])
        b.accept('runs',[('pages build and deployment',1,'2'*40,'success')],5)
        self.assertFalse(b.matches(PATH))
        b.accept(PATH,(phi.blob(b'new'),None),6)
        self.assertTrue(b.matches(PATH))
        self.assertIn('LIVE bytes changed',b.events[0][1])
        b.errors[PATH]='timeout'
        self.assertFalse(b.matches(PATH))

    def test_filter_expiry(self):
        b=phi.Board(token='synthetic')
        response=dict(ok=True,service='Continuity',readOnly=True,ownerScoped=True,hasMore=True,
                      tickets=[dict(repository=phi.REPO,title='Avatar AI',ticketId='IW-20261213-AAAAAAAA',
                                    jobs=[dict(jobId='TASK-1',instructions='Project direction',status='queued'),
                                          dict(jobId='TASK-2',repository='other/repo',status='working')])])
        b.accept('brain',phi.project(response),1)
        b.view='a'
        self.assertIn('1 ready/queued',b.brain_label())
        self.assertIn('partial',b.brain_label())
        self.assertTrue(any('Project direction' in msg for _,msg in b.detail(60)))
        f=Future()
        f.set_exception(phi.Locked())
        b.pending['brain']=f
        b.tick(MagicMock(),2)
        self.assertFalse(b.jobs)
        self.assertIsNone(b.token)
        self.assertNotIn('brain',b.todo)
        self.assertFalse(any('Project direction' in msg for _,msg in b.detail(60)))
        with self.assertRaises(ValueError):
            phi.project({**response,'ownerScoped':False})

    def test_no_redirect_or_credential_forwarding(self):
        with patch.object(phi.http.client,'HTTPSConnection') as request:
            conn=request.return_value
            conn.getresponse.return_value.status=302
            with self.assertRaises(OSError):
                phi.queue('synthetic')
            conn.request.assert_called_once()
            self.assertEqual(conn.request.call_args.args,('POST','/work/continuity'))
            conn.request.reset_mock()
            with self.assertRaises(OSError):
                phi.live(PATH,None)
            self.assertNotIn('Authorization',conn.request.call_args.kwargs['headers'])

    def test_no_private_poll_by_default(self):
        self.assertNotIn('brain',phi.Board().todo)
        self.assertNotIn(chr(27),phi.clip('bad\x1b[31m',60))
        self.assertEqual(phi.blob(b''),'e69de29bb2d1d6434b8b29ae775ad8c2e48c5391')
        self.assertEqual(phi.delta({'aa':'a'},{'bb':'b'}),['- aa','+ bb'])

    def test_pairing(self):
        with patch.object(phi.http.client,'HTTPSConnection') as factory:
            with self.assertRaises(phi.Locked):
                phi.pair('invalid')
            factory.assert_not_called()
            conn=factory.return_value
            res=conn.getresponse.return_value
            res.status=200
            res.read.return_value=phi.json.dumps(dict(ok=True,token='rd_'+'0'*64)).encode()
            self.assertEqual(phi.pair('1'*64),'rd_'+'0'*64)
            self.assertEqual(factory.call_args.args,(phi.BRAIN,))
            self.assertEqual(conn.request.call_args.args,('POST','/owner/pair/redeem'))
            res.status=404
            with self.assertRaises(phi.Locked):
                phi.pair('1'*64)

    def test_real_read_contract_simulated_transport(self):
        with patch.object(phi.http.client,'HTTPSConnection') as factory:
            conn=factory.return_value
            response=conn.getresponse.return_value
            response.status=200
            response.read.return_value=phi.json.dumps(dict(ok=True,service='Continuity',ownerScoped=True,
                readOnly=True,hasMore=False,tickets=[dict(repository=phi.REPO,title='Complete Me',
                ticketId='IW-20261213-AAAAAAAA',jobs=[dict(status='working',jobId='TASK-1',commitSha=SHA,
                instructions='Resume work, Bearer test-secret')])])).encode()
            board=phi.Board(token='fake')
            board.accept('brain',phi.queue('fake'),1)
            board.accept('tree',(SHA,{PATH:'value'}),1)
            self.assertEqual(conn.request.call_args.args,('POST','/work/continuity'))
            self.assertEqual(conn.request.call_args.kwargs['headers']['Authorization'],'Bearer fake')
            self.assertEqual(board.view,'t')
            rendered=str(board.detail(52))
            self.assertIn('matches indexed revision',rendered)
            self.assertIn('Resume work',rendered)
            self.assertNotIn('test-secret',rendered)
