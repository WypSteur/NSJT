"""Tests of actual read-only safety guards, not simulated engine acceptance."""
import copy
import hashlib
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch
import zipfile

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'tools'))
import p21b_runtime as runtime
from p21_probe import sha


class MaterialRuntimeGuards(unittest.TestCase):
    def plan(self, directory):
        root = runtime.target_profile()
        return {'profile': str(root), 'effective_userpath': str(root / 'current'),
                'version': runtime.VERSION, 'executable_sha256': runtime.EXE_SHA256,
                'executable': r'D:\SteamLibrary\steamapps\common\BeamNG.drive\Bin64\BeamNG.drive.x64.exe',
                'cwd': r'D:\SteamLibrary\steamapps\common\BeamNG.drive\Bin64',
                'argv': ['-userpath', str(root), '-nosteam', '-notelemetry', '-nosubmitcrashreport', '-nocmdlistener'],
                'sessions': {p: str(directory / ('session_' + p.lower() + '01')) for p in runtime.PHASES}}

    def test_completed_profile_or_extra_launch_arguments_rejected(self):
        with tempfile.TemporaryDirectory() as d:
            # The real profile is now a completed session; tests must never
            # depend on it remaining unused or write into its directory.
            directory = Path(d)
            with patch.object(runtime,'target_profile',return_value=directory/'fresh'):
                p = self.plan(directory)
                runtime.validate_shape(p, directory / 'plan.local.json', 'Bootstrap')
                for change in ('profile', 'argv'):
                    bad = copy.deepcopy(p)
                    if change == 'profile': bad['profile'] = str(Path.home() / 'BeamNG_P21/probe0405_01')
                    else: bad['argv'].append('-gfx')
                    with self.assertRaises(ValueError): runtime.validate_shape(bad, directory / 'plan.local.json', 'Bootstrap')

    def test_session_marker_prevents_retries(self):
        with tempfile.TemporaryDirectory() as d:
            directory = Path(d); p = self.plan(directory)
            Path(p['sessions']['Bootstrap']).mkdir()
            with self.assertRaisesRegex(ValueError, 'no retry'):
                runtime.validate_shape(p, directory / 'plan.local.json', 'Bootstrap')

    def test_no_skin_or_full_stage_launch_gate(self):
        with self.assertRaisesRegex(ValueError, 'No full-stage'):
            runtime.validate_shape({}, 'unused.json', 'Skin')

    def test_protected_contents_and_only_allowed_timestamp(self):
        first = {'files': [{'path': 'normal/settings.json', 'sha256': 'abc', 'size_bytes': 3, 'mtime_ns': 1},
                           {'path': 'global.ini', 'sha256': 'def', 'size_bytes': 3, 'mtime_ns': 1}],
                 'registry_userpath_override': None}
        second = copy.deepcopy(first); second['files'][1]['mtime_ns'] = 2
        runtime.assert_protected(first, second, 'global.ini')
        second['files'][0]['mtime_ns'] = 2
        with self.assertRaisesRegex(ValueError, 'timestamp'): runtime.assert_protected(first, second, 'global.ini')
        second = copy.deepcopy(first); second['files'][1]['sha256'] = 'changed'
        with self.assertRaisesRegex(ValueError, 'contents'): runtime.assert_protected(first, second, 'global.ini')

    def test_package_pin_and_embedded_source_assets_rejected(self):
        with tempfile.TemporaryDirectory() as d:
            path = Path(d) / 'fixture.zip'
            with zipfile.ZipFile(path, 'w') as z: z.writestr('levels/japan_p21b_material/main.level.json', '{}')
            record = {'path': str(path), 'sha256': sha(path), 'entries':
                      {'levels/japan_p21b_material/main.level.json': hashlib.sha256(b'{}').hexdigest()}}
            runtime.validate_package(record)
            with zipfile.ZipFile(path, 'a') as z: z.writestr('levels/japan_p21b_material/copied.dae', 'source')
            with self.assertRaisesRegex(ValueError, 'changed'): runtime.validate_package(record)
            record['sha256'] = sha(path)
            with self.assertRaisesRegex(ValueError, 'embedded'): runtime.validate_package(record)

    def test_unreviewed_bootstrap_blocks_staging_gate(self):
        with self.assertRaisesRegex(ValueError, 'coordinator evidence'):
            runtime.prior_bootstrap({'reviews': {'Bootstrap': {'verified': False}}})

    def test_resealed_other_variant_cannot_replace_first_characterization(self):
        with tempfile.TemporaryDirectory() as d:
            root = Path(d); scene = root / 'order_ab/levels/japan_p21b_material/info.json'
            scene.parent.mkdir(parents=True); scene.write_bytes(b'correct order_ab')
            zipped = root / 'other.zip'
            entry = 'levels/japan_p21b_material/info.json'
            with zipfile.ZipFile(zipped, 'w') as z: z.writestr(entry, b'other variant')
            record = {'path': str(zipped), 'sha256': sha(zipped), 'variant': 'order_ab',
                      'entries': {entry: hashlib.sha256(b'other variant').hexdigest()}}
            with self.assertRaisesRegex(ValueError, 'not exactly'):
                runtime.validate_package(record, root)


if __name__ == '__main__': unittest.main()
