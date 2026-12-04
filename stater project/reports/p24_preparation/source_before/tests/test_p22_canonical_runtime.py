"""Static guard tests; no process starts, profile staging or mocked render proof."""
import copy
import hashlib
import json
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch
import zipfile

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'tools'))
import p22_canonical_runtime as runtime


class CanonicalRuntimeGuards(unittest.TestCase):
    def plan(self, directory, root):
        return dict(schema='p22-canonical-native-1', profile=str(root),
            effective_userpath=str(root / 'current'), version=runtime.VERSION,
            executable_sha256=runtime.EXE_SHA256, executable=str(runtime.EXECUTABLE),
            cwd=str(runtime.EXECUTABLE.parent), build=str(directory / 'build'),
            argv=['-userpath', str(root), '-nosteam', '-notelemetry', '-nosubmitcrashreport', '-nocmdlistener'],
            sessions={s: str(directory / ('session_' + s.lower() + '01')) for s in runtime.PHASES},
            authorization={s: False for s in runtime.PHASES}, launch_budget={s: 1 for s in runtime.PHASES},
            source_packages={}, original_source_zip_runtime_dependencies=0)

    def test_fresh_profile_exact_context_and_only_two_gates(self):
        with tempfile.TemporaryDirectory() as name:
            directory = Path(name); root = directory / 'fresh'
            with patch.object(runtime, 'target_profile', return_value=root):
                p = self.plan(directory, root)
                runtime.validate_shape(p, directory / 'plan.json', 'Bootstrap')
                for key, value in (('profile', 'old_completed_profile'),
                                   ('argv', p['argv'] + ['-gfx']), ('executable', 'other.exe')):
                    bad = copy.deepcopy(p); bad[key] = value
                    with self.assertRaises(ValueError):
                        runtime.validate_shape(bad, directory / 'plan.json', 'Bootstrap')
                with self.assertRaisesRegex(ValueError, 'Only Bootstrap/Prototype'):
                    runtime.validate_shape(p, directory / 'plan.json', 'Skin')

    def test_existing_profile_or_session_prevents_retry(self):
        with tempfile.TemporaryDirectory() as name:
            directory = Path(name); root = directory / 'fresh'
            with patch.object(runtime, 'target_profile', return_value=root):
                p = self.plan(directory, root)
                Path(p['sessions']['Prototype']).mkdir()
                with self.assertRaisesRegex(ValueError, 'no retry'):
                    runtime.validate_shape(p, directory / 'plan.json', 'Prototype')
                root.mkdir()
                with self.assertRaisesRegex(ValueError, 'Fresh profile'):
                    runtime.validate_shape(p, directory / 'plan.json', 'Bootstrap')

    def test_original_zip_dependencies_and_unreviewed_bootstrap_rejected(self):
        with tempfile.TemporaryDirectory() as name:
            directory = Path(name); root = directory / 'fresh'
            with patch.object(runtime, 'target_profile', return_value=root):
                p = self.plan(directory, root)
                p['source_packages'] = {'akina': {'path': 'source.zip'}}
                with self.assertRaisesRegex(ValueError, 'forbidden'):
                    runtime.validate_shape(p, directory / 'plan.json', 'Prototype')
        with self.assertRaisesRegex(ValueError, 'coordinator evidence'):
            runtime.prior_bootstrap({'reviews': {'Bootstrap': {'verified': False}}})

    def test_package_content_exact_tree_and_pinned_entries(self):
        with tempfile.TemporaryDirectory() as name:
            build = Path(name)
            member = 'levels/japan_p22_canonical/art/test.dae'
            file = build / member; file.parent.mkdir(parents=True); file.write_bytes(b'<COLLADA/>')
            package = build / 'japan_p22_canonical.zip'
            with zipfile.ZipFile(package, 'w') as z:
                z.writestr(member, file.read_bytes())
            record = dict(variant='canonical', path=str(package), sha256=runtime.sha(package),
                          entries={member: hashlib.sha256(file.read_bytes()).hexdigest()})
            runtime.validate_package(record, build)
            bad = copy.deepcopy(record); bad['entries'] = {}
            with self.assertRaisesRegex(ValueError, 'differs'):
                runtime.validate_package(bad, build)
            file.write_bytes(b'changed')
            with self.assertRaisesRegex(ValueError, 'differs'):
                runtime.validate_package(record, build)

    def test_actual_generated_candidate_when_available(self):
        package = runtime.BUILD / 'japan_p22_canonical.zip'
        if not package.exists():
            self.skipTest('Private canonical build not yet prepared')
        with zipfile.ZipFile(package) as z:
            entries = {n: hashlib.sha256(z.read(n)).hexdigest() for n in z.namelist()}
        runtime.validate_package(dict(variant='canonical', path=str(package), sha256=runtime.sha(package), entries=entries))
        self.assertTrue(any(n.endswith('.dae') for n in entries))
        self.assertTrue(any(n.endswith('.dds') for n in entries))
        self.assertTrue(all(n.startswith('levels/japan_p22_canonical/') for n in entries))

    def test_native_wrapper_guard_structure_and_no_original_copy_loop(self):
        text = (ROOT / 'tools/p22_canonical_native.ps1').read_text()
        self.assertEqual(text.count('$proc=Start-Process '), 1)
        self.assertIn("[ValidateSet('Bootstrap','Prototype')]", text)
        self.assertIn('if ($ValidateOnly)', text)
        self.assertLess(text.index('if ($ValidateOnly)'), text.index('New-Item -ItemType Directory -Path $session'))
        self.assertIn('$plan.authorization.$Phase=$false', text)
        self.assertIn('$plan.launch_budget.$Phase=0', text)
        self.assertIn('previous_runtime_preserved', text)
        self.assertIn("$dest=Join-Path $mods 'japan_p22_canonical.zip'", text)
        self.assertNotIn('source_packages.', text)
        self.assertNotIn('setMaterialFocus', text)
        self.assertIn('No F11, Material Editor, focus', text)
        self.assertIn('FurtherStartAuthorized=$false', text)


if __name__ == '__main__':
    unittest.main()
