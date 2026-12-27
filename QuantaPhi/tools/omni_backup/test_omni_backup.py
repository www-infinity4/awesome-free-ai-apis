import tempfile
import unittest
from pathlib import Path
from cryptography.exceptions import InvalidTag
import omni_backup as backup


class Recovery(unittest.TestCase):
    def test_recovery(self):
        for payload in (b'', b'x', b'omni-virtual-v2:1000000000000:*XDhHRjN'):
            with tempfile.TemporaryDirectory() as root:
                home = Path(root)
                source = home / 'checkpoint'
                source.write_bytes(payload)
                key = bytes(range(32))
                pin = backup.enqueue(source, key, home)
                source.unlink()
                peers = [home / x for x in 'abc']
                for path in peers[:2]:
                    path.mkdir()
                self.assertEqual(backup.flush(home, peers), 1)
                peers[2].mkdir()
                self.assertEqual(backup.flush(home, peers), 0)
                self.assertFalse(list(home.glob('*.pending')))
                with self.assertRaises(InvalidTag):
                    backup.recover(pin, bytes(32), peers)
                for i, peer in enumerate(peers):
                    path = peer / f'{pin}.{i}'
                    data = path.read_bytes()
                    path.unlink()
                    self.assertEqual(backup.recover(pin, key, peers), payload)
                    path.write_bytes(bytes([data[0] ^ 1]) + data[1:])
                    self.assertEqual(backup.recover(pin, key, peers), payload)
                    path.write_bytes(data)
                (peers[0] / f'{pin}.0').unlink()
                (peers[1] / f'{pin}.1').unlink()
                with self.assertRaises(ValueError):
                    backup.recover(pin, key, peers)
                with self.assertRaises(ValueError):
                    backup.flush(home, peers[:2] + peers[:1])
