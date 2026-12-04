from pathlib import Path
import sys,unittest,tempfile,hashlib
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'tools'))
from p40r_build import verified_files

class UpstreamPins(unittest.TestCase):
    def test_consumed_upstream_payload_is_hash_verified(self):
        with tempfile.TemporaryDirectory()as d:
            p=Path(d)/'shape.dae';p.write_bytes(b'original generated payload');pin=hashlib.sha256(p.read_bytes()).hexdigest();m={'files':{'shape.dae':{'sha256':pin}}}
            self.assertEqual(list(verified_files(d,m).values()),[pin])
            p.write_bytes(b'changed after upstream manifest')
            with self.assertRaises(ValueError):verified_files(d,m)
    def test_upstream_manifest_cannot_escape_directory(self):
        with tempfile.TemporaryDirectory()as d:
            with self.assertRaises(ValueError):verified_files(d,{'files':{'../elsewhere':'0'*64}})

if __name__=='__main__':unittest.main()
