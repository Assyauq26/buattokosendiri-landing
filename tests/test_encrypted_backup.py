"""Authenticated backup roundtrip and corruption; no host/DB operations."""
import importlib.util,secrets,sys,tempfile,unittest
from pathlib import Path
spec=importlib.util.spec_from_file_location('backup',Path(__file__).resolve().parents[1]/'deploy/backup-production-encrypted.py')
if sys.platform=='win32':
    import types
    sys.modules['fcntl']=types.SimpleNamespace()
backup=importlib.util.module_from_spec(spec);spec.loader.exec_module(backup)

class EncryptionTests(unittest.TestCase):
    def test_streaming_authenticated_roundtrip_and_tamper(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp);plain=root/'input';plain.write_bytes(secrets.token_bytes(2*1024*1024+37))
            key=secrets.token_bytes(32);encrypted=root/'encrypted';restored=root/'restored'
            backup.seal(plain,encrypted,key);backup.unseal(encrypted,restored,key)
            self.assertEqual(backup.sha(plain),backup.sha(restored))
            raw=bytearray(encrypted.read_bytes());raw[50]^=1
            bad=root/'tampered';bad.write_bytes(raw)
            with self.assertRaises(Exception):backup.unseal(bad,root/'reject',key)
            with self.assertRaises(Exception):backup.unseal(encrypted,root/'wrong-key',secrets.token_bytes(32))
            bad.write_bytes(raw[:10])
            with self.assertRaises(Exception):backup.unseal(bad,root/'truncated',key)

if __name__=='__main__':unittest.main()
