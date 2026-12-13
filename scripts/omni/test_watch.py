import unittest
from unittest.mock import patch
import watch


class WatchTest(unittest.TestCase):
    def test_delta_and_baseline(self):
        m = watch.Monitor(5)
        m.accept('index', ('a', {'x':'1','z':'0'}, [], 0, 0), 1)
        self.assertFalse(m.delta)
        m.accept('index', ('b', {'x':'2','y':'0'}, [], 0, 0), 2)
        self.assertEqual(m.delta,[('~','x'),('+','y'),('-','z')])
        m.key('d')
        self.assertTrue(any('~  x' in text for _, text in m.lines(2,25)))

    def test_backoff_and_controls(self):
        m = watch.Monitor(5)
        with watch.concurrent.futures.ThreadPoolExecutor() as pool, patch.object(
                watch, 'remote', side_effect=RuntimeError('rate limit')):
            m.tick(pool, 1)
            watch.concurrent.futures.wait(list(m.pending.values()))
            m.tick(pool, 2)
            m.key('r')
            self.assertEqual(m.due['commits'],302)
            self.assertEqual(m.errors['runs'],'rate limit')
        m.key('m')
        m.key('j')
        self.assertTrue(m.paused)
        self.assertEqual(m.pos,1)
        self.assertNotIn(chr(27),watch.fit('bad\x1b[2J',40))
        self.assertEqual(watch.fit('a界b',3),'a界')

    def test_activity(self):
        m = watch.Monitor(5)
        m.accept('commits',[('a','initial')],1)
        m.accept('commits',[('b','new'),('a','initial')],6)
        self.assertEqual(m.due['commits'],11)
        m.accept('runs',[('Omni Grow','b','queued',1)],6)
        self.assertEqual(m.due['runs'],11)
        m.accept('runs',[('Omni Grow','b','success',1)],11)
        self.assertEqual(m.due['runs'],26)
        self.assertIn('success',m.events[0][1])

if __name__ == '__main__':
    unittest.main()
