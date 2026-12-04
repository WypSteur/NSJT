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
import p22s_runtime as runtime


class MaterialDiagnosticRuntimeGuards(unittest.TestCase):
    def plan(self, directory, root):
        return dict(schema='p22s-native-1', profile=str(root),
            effective_userpath=str(root / 'current'), version=runtime.VERSION,
            executable_sha256=runtime.EXE_SHA256, executable=str(runtime.EXECUTABLE),
            cwd=str(runtime.EXECUTABLE.parent), build=str(runtime.BUILD),
            argv=['-userpath', str(root), '-nosteam', '-notelemetry', '-nosubmitcrashreport', '-nocmdlistener'],
            sessions={s: str(directory / ('session_' + s.lower() + '01')) for s in runtime.PHASES},
            authorization={s: False for s in runtime.PHASES}, launch_budget={s: 1 for s in runtime.PHASES},
            source_packages={}, original_source_zip_runtime_dependencies=0)

    def test_fresh_profile_exact_context_and_only_two_gates(self):
        with tempfile.TemporaryDirectory() as name:
            directory = Path(name); root = directory / 'fresh'
            with patch.object(runtime, 'target_profile', return_value=root), patch.object(runtime, 'EVIDENCE', directory):
                p = self.plan(directory, root)
                runtime.validate_shape(p, directory / 'plan.local.json', 'Bootstrap')
                for key, value in (('profile', 'old_completed_profile'),
                                   ('argv', p['argv'] + ['-gfx']), ('executable', 'other.exe'),
                                   ('build', str(ROOT / 'build/p22_canonical/prototype02'))):
                    bad = copy.deepcopy(p); bad[key] = value
                    with self.assertRaises(ValueError):
                        runtime.validate_shape(bad, directory / 'plan.local.json', 'Bootstrap')
                with self.assertRaisesRegex(ValueError, 'Only Bootstrap/Binding'):
                    runtime.validate_shape(p, directory / 'plan.local.json', 'Skin')
                with self.assertRaisesRegex(ValueError, 'evidence root'):
                    runtime.validate_shape(p, directory / 'old_plan.json', 'Bootstrap')

    def test_existing_profile_or_session_prevents_retry(self):
        with tempfile.TemporaryDirectory() as name:
            directory = Path(name); root = directory / 'fresh'
            with patch.object(runtime, 'target_profile', return_value=root), patch.object(runtime, 'EVIDENCE', directory):
                p = self.plan(directory, root)
                Path(p['sessions']['Binding']).mkdir()
                with self.assertRaisesRegex(ValueError, 'no retry'):
                    runtime.validate_shape(p, directory / 'plan.local.json', 'Binding')
                root.mkdir()
                with self.assertRaisesRegex(ValueError, 'Fresh profile'):
                    runtime.validate_shape(p, directory / 'plan.local.json', 'Bootstrap')

    def test_original_zip_dependencies_and_unreviewed_bootstrap_rejected(self):
        with tempfile.TemporaryDirectory() as name:
            directory = Path(name); root = directory / 'fresh'
            with patch.object(runtime, 'target_profile', return_value=root), patch.object(runtime, 'EVIDENCE', directory):
                p = self.plan(directory, root)
                p['source_packages'] = {'akina': {'path': 'source.zip'}}
                with self.assertRaisesRegex(ValueError, 'forbidden'):
                    runtime.validate_shape(p, directory / 'plan.local.json', 'Binding')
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
            record = dict(variant='canonical-binding-diagnostic', path=str(package), sha256=runtime.sha(package),
                          entries={member: hashlib.sha256(file.read_bytes()).hexdigest()})
            runtime.validate_package(record, build)
            failed = copy.deepcopy(record); failed['path'] = str(ROOT / 'build/p22_canonical/prototype02/japan_p22_canonical.zip')
            with self.assertRaisesRegex(ValueError, 'Only the reviewed'):
                runtime.validate_package(failed, build)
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
        runtime.validate_package(dict(variant='canonical-binding-diagnostic', path=str(package), sha256=runtime.sha(package), entries=entries))
        self.assertTrue(any(n.endswith('.dae') for n in entries))
        self.assertTrue(any(n.endswith('.dds') for n in entries))
        self.assertTrue(all(n.startswith('levels/japan_p22_canonical/') for n in entries))

    def test_current_toolchain_pins_cannot_be_removed_or_silently_changed(self):
        with tempfile.TemporaryDirectory() as name:
            source = Path(name) / 'new_converter.py'; source.write_text('source-preserving implementation')
            with patch.object(runtime, 'toolchain_paths', return_value=[source]):
                rows = runtime.fingerprints([source])
                runtime.check_toolchain(rows)
                with self.assertRaisesRegex(ValueError, 'pin set changed'):
                    runtime.check_toolchain([])
                source.write_text('changed conversion')
                with self.assertRaisesRegex(ValueError, 'retention mismatch'):
                    runtime.check_toolchain(rows)

    def test_approval_types_and_start_budget_are_strict(self):
        with tempfile.TemporaryDirectory() as name:
            directory = Path(name); root = directory / 'fresh'
            with patch.object(runtime, 'target_profile', return_value=root), patch.object(runtime, 'EVIDENCE', directory):
                p = self.plan(directory, root)
                for key, value in (('authorization', {'Bootstrap': 1, 'Binding': False}),
                                   ('launch_budget', {'Bootstrap': True, 'Binding': 1}),
                                   ('launch_budget', {'Bootstrap': 1, 'Binding': 2})):
                    bad = copy.deepcopy(p); bad[key] = value
                    with self.assertRaises(ValueError):
                        runtime.validate_shape(bad, directory / 'plan.local.json', 'Bootstrap')

    def test_native_wrapper_guard_structure_and_no_original_copy_loop(self):
        text = (ROOT / 'tools/p22s_native.ps1').read_text()
        self.assertEqual(text.count('$proc=Start-Process '), 1)
        self.assertIn("[ValidateSet('Bootstrap','Binding')]", text)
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

    def test_exact_frozen_history_and_engine_rows_not_stale_hardcoded_count(self):
        retention=[{'path':'retained-a','sha256':'a'},{'path':'retained-b','sha256':'b'}]
        engine=[{'path':'installed-a','sha256':'c'},
                {'archive':'installed.zip','member':'known.lua','sha256':'d'}]
        with tempfile.TemporaryDirectory() as name:
            prep=Path(name)
            (prep/'retention_before.local.json').write_text(json.dumps(retention))
            (prep/'engine_before.local.json').write_text(json.dumps(engine))
            with patch.object(runtime,'PREPARATION',prep), patch.object(runtime,'check_retention') as history, \
                    patch.object(runtime,'check_engine_records') as installed:
                runtime.check_history_engine(retention[::-1],engine[::-1])
                history.assert_called_once_with(retention[::-1]);installed.assert_called_once_with(engine[::-1])
                for rows,records in [(retention[:1],engine),(retention,engine[:1]),
                                     (retention+[retention[0]],engine),
                                     (retention,[dict(engine[0],sha256='changed'),engine[1]]),
                                     ([dict(retention[0],sha256='changed'),retention[1]],engine)]:
                    with self.assertRaises(ValueError):runtime.check_history_engine(rows,records)
                (prep/'retention_before.local.json').write_text('[]')
                with self.assertRaisesRegex(ValueError,'Empty frozen'):runtime.check_history_engine([],engine)

    def test_current_pin_set_includes_new_helpers_and_frozen_baseline_files(self):
        paths={p.resolve() for p in runtime.toolchain_paths()}
        for name in ['p22s_runtime.py','p22s_binding.py','p22s_native.ps1','p22s_observe.py']:
            p=ROOT/'tools'/name
            if name=='p22s_binding.py' and not p.exists():continue
            self.assertIn(p.resolve(),paths)
        self.assertIn((ROOT/'tests/test_p22s_runtime.py').resolve(),paths)
        for name in ['retention_before.local.json','engine_before.local.json',
                     'sources_before.local.json','protected_before.local.json']:
            self.assertIn((runtime.PREPARATION/name).resolve(),paths)


if __name__ == '__main__':
    unittest.main()
