import hashlib
import os
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'tools'))
from nsjt_paths import data_root, retained_path, PROJECT_ROOT


class TransferredInputs(unittest.TestCase):
    def test_explicit_data_override_and_hash_verified_relocation(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            (root/'frozen.bin').write_bytes(b'frozen')
            with patch.dict(os.environ, {'NSJT_DATA_ROOT': directory}):
                self.assertEqual(data_root(), root.resolve())
                self.assertEqual(retained_path(r'D:\NotSoJapanToge_Geodata\frozen.bin',
                    hashlib.sha256(b'frozen').hexdigest()), root/'frozen.bin')
                with self.assertRaises(ValueError):
                    retained_path(r'D:\NotSoJapanToge_Geodata\frozen.bin', '0'*64)

    def test_installation_and_runtime_profiles_are_never_relocated(self):
        for value in (r'D:\SteamLibrary\steamapps\common\BeamNG.drive',
                      r'D:\NotSoJapanToge_Runtime\completed01'):
            self.assertEqual(retained_path(value), Path(value))

    def test_project_reference_resolves_without_rewriting_original_record(self):
        value = r'C:\Users\WypSteur\Desktop\Not so Japan Toge\beamng-japan-codex-starter\tools\p40_context.py'
        self.assertEqual(retained_path(value), PROJECT_ROOT/'tools/p40_context.py')
        self.assertIn('Desktop', value)


if __name__ == '__main__':
    unittest.main()
