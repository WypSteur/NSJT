from pathlib import Path
import sys,tempfile,unittest
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'tools'))
from p32_sources import verify_relocation,resolve_archive,sha


class RelocationTests(unittest.TestCase):
    def test_new_location_is_an_identity_alias_not_a_manifest_edit(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp);f=root/'gameproject_test.zip';f.write_bytes(b'immutable')
            baseline=[{'archive':f.name,'size_bytes':9,'sha256':sha(f)}]
            evidence=verify_relocation(root,baseline,root/'absent_old_location')
            self.assertEqual(resolve_archive(evidence,f.name,sha(f)),f)
            self.assertFalse(evidence['historical_manifests_modified']);self.assertEqual(baseline[0]['archive'],f.name)
            f.write_bytes(b'alterated')
            with self.assertRaisesRegex(ValueError,'changed'):resolve_archive(evidence,f.name,baseline[0]['sha256'])

    def test_filename_or_size_is_not_identity(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp);f=root/'a.zip';f.write_bytes(b'one')
            record={'archive':f.name,'size_bytes':3,'sha256':sha(f)}
            f.write_bytes(b'two')
            with self.assertRaisesRegex(ValueError,'identity mismatch'):verify_relocation(root,[record],root/'old')
            with self.assertRaisesRegex(ValueError,'filename'):verify_relocation(root,[dict(record,archive='../a.zip')],root/'old')


if __name__=='__main__':unittest.main()
