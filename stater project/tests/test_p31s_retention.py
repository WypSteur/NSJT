"""Strict archive-resolution regression tests with tiny complete cleanup evidence."""
import copy
import hashlib
import json
import os
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1]/'tools'))
import p31s_retention as retention


def digest(b):
    return hashlib.sha256(b).hexdigest()


class RetentionResolutionTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.base = Path(self.temp.name).resolve()
        self.root = self.base/'archive'
        self.root.mkdir()
        self.workspace = self.base/'project'
        self.original = self.base/'old_profile'/'session'/'current'/'mods'/'old.zip'
        self.original.parent.mkdir(parents=True)
        self.keeper = self.workspace/'build'/'retained.zip'
        self.keeper.parent.mkdir(parents=True)
        self.payload = b'original immutable asset bytes'
        self.hash = digest(self.payload)
        self.keeper.write_bytes(self.payload)
        self.archive = self.root/'zip_sha256'/(self.hash+'.zip')
        self.archive.parent.mkdir()
        self.archive.write_bytes(self.payload)
        self.resolution = self.root/'retention_resolution.local.json'
        self.row = {'path': str(self.original), 'sha256': self.hash}
        self.mapping = {'original_path': str(self.original), 'bytes': len(self.payload), 'sha256': self.hash,
                        'archived_path': str(self.archive), 'retained_equivalent': str(self.keeper),
                        'restore_to': str(self.original)}
        self.planned = {'path': str(self.original), 'bytes': len(self.payload), 'sha256': self.hash,
                        'archive': str(self.archive), 'keeper': str(self.keeper), 'restore_to': str(self.original),
                        'source_keeper_byte_equal': True, 'source_archive_byte_equal': True, 'archive_is_runtime_staging': False}
        self.removed = {'Path': str(self.original), 'Bytes': len(self.payload), 'SHA256': self.hash,
                        'Archive': str(self.archive), 'Keeper': str(self.keeper), 'RestoreTo': str(self.original)}
        self.plan = {'schema': 'nsjt-staged-zip-cleanup-2', 'historical_manifests_edited': False,
                     'archive_root': str(self.root), 'files': [self.planned], 'reclaim_bytes': len(self.payload),
                     'allowed_profile_roots': [str(self.base/'old_profile')],
                     'excluded_profile': str(self.base/'failed_profile'), 'workspace': str(self.workspace)}
        self.write('plan.local.json', self.plan)
        (self.root/'prune_staged_duplicates.ps1').write_text('read-only test fixture for evidence hash')
        (self.root/'prepare_cleanup.py').write_text('test preparation evidence')
        self.qa = {'verdict': 'Passed', 'plan_sha256': self.sha('plan.local.json'),
                   'pruner_sha256': self.sha('prune_staged_duplicates.ps1'),
                   'preparer_sha256': self.sha('prepare_cleanup.py'), 'checks': {'byte_proof': True},
                   'reclaim_bytes': len(self.payload), 'target_files': 1}
        self.write('qa/independent_qa.local.json', self.qa)
        self.execution = {'Schema': 'nsjt-staged-zip-cleanup-execution-2', 'Failure': None, 'FinishedUtc': 'frozen',
                          'PlanSHA256': self.sha('plan.local.json'), 'QASHA256': self.sha('qa/independent_qa.local.json'),
                          'Removed': [self.removed]}
        self.write('execution.local.json', self.execution)
        self.post = {'verdict': 'Passed', 'supplemental_sets_unchanged': True,
                     'all_remaining_old_profile_files_accounted': True, 'archive_and_keeper_reverified': True,
                     'frozen_history_edited': False, 'removed_bytes': len(self.payload), 'removed_files': 1}
        self.write('post_verification.local.json', self.post)
        self.resolution_data = {'schema': 'nsjt-explicit-dematerialization-1', 'historical_manifests_edited': False,
                                'mappings': [self.mapping]}
        self.write('retention_resolution.local.json', self.resolution_data)
        self.descriptor = retention.inspect_resolution(self.resolution)

    def write(self, name, data):
        p = self.root/name
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(json.dumps(data), encoding='utf-8')

    def sha(self, name):
        return digest((self.root/name).read_bytes())

    def verify(self, rows=None, descriptor=None):
        d = descriptor or self.descriptor
        return retention.verify_retention([self.row] if rows is None else rows, self.resolution,
                                          d['sha256'], evidence_pins=d['evidence_pins'])

    def test_authorized_absent_original_resolves_without_writes(self):
        before = {str(p): p.read_bytes() for p in self.root.rglob('*') if p.is_file()}
        report = self.verify()
        self.assertEqual((report['checked'], report['archived_files']), (1, 1))
        self.assertFalse(self.original.exists())
        self.assertEqual(before, {str(p): p.read_bytes() for p in self.root.rglob('*') if p.is_file()})

    def test_existing_correct_original_uses_original(self):
        self.original.write_bytes(self.payload)
        self.assertEqual(self.verify()['archived_files'], 0)

    def test_changed_existing_original_never_falls_back(self):
        self.original.write_bytes(b'altered')
        with self.assertRaisesRegex(ValueError, 'Changed original'):
            self.verify()

    def test_unmapped_missing_original_rejected(self):
        row = dict(self.row, path=str(self.original.with_name('unknown.zip')))
        with self.assertRaisesRegex(ValueError, 'Unmapped missing'):
            self.verify([row])

    def test_wrong_historical_hash_rejected(self):
        with self.assertRaisesRegex(ValueError, 'mapping identity'):
            self.verify([dict(self.row, sha256='0'*64)])

    def test_duplicate_input_rows_rejected(self):
        with self.assertRaisesRegex(ValueError, 'Duplicate original'):
            self.verify([self.row, self.row])

    def test_changed_archive_rejected(self):
        self.archive.write_bytes(b'changed')
        with self.assertRaisesRegex(ValueError, 'Archive'):
            self.verify()

    def test_missing_archive_rejected(self):
        self.archive.unlink()
        with self.assertRaisesRegex(ValueError, 'Archive'):
            self.verify()

    def test_changed_keeper_rejected(self):
        self.keeper.write_bytes(b'changed')
        with self.assertRaisesRegex(ValueError, 'keeper'):
            self.verify()

    def test_changed_resolution_pin_rejected(self):
        self.write('retention_resolution.local.json', dict(self.resolution_data, policy='changed'))
        with self.assertRaisesRegex(ValueError, 'Resolution hash'):
            self.verify()

    def test_changed_postcheck_rejected_even_with_unchanged_resolution(self):
        self.write('post_verification.local.json', dict(self.post, verdict='Failed'))
        with self.assertRaisesRegex(ValueError, 'evidence hash'):
            self.verify()

    def test_incomplete_pins_rejected(self):
        d = copy.deepcopy(self.descriptor)
        del d['evidence_pins']['execution.local.json']
        with self.assertRaisesRegex(ValueError, 'Incomplete evidence'):
            self.verify(descriptor=d)

    def test_failed_cleanup_execution_rejected_at_inspection(self):
        self.write('execution.local.json', dict(self.execution, Failure='partial removal'))
        with self.assertRaisesRegex(ValueError, 'did not complete'):
            retention.inspect_resolution(self.resolution)

    def test_missing_execution_mapping_rejected(self):
        self.write('execution.local.json', dict(self.execution, Removed=[]))
        with self.assertRaisesRegex(ValueError, 'coverage'):
            retention.inspect_resolution(self.resolution)

    def test_duplicate_resolution_mapping_rejected(self):
        self.write('retention_resolution.local.json', dict(self.resolution_data, mappings=[self.mapping, self.mapping]))
        with self.assertRaisesRegex(ValueError, 'Duplicate original'):
            retention.inspect_resolution(self.resolution)

    def test_ambiguous_duplicate_json_fields_rejected(self):
        self.resolution.write_text('{"schema":"a","schema":"b"}')
        with self.assertRaisesRegex(ValueError, 'Duplicate JSON'):
            retention.inspect_resolution(self.resolution)

    def test_dotdot_alias_rejected(self):
        with self.assertRaisesRegex(ValueError, 'Noncanonical'):
            self.verify([dict(self.row, path=str(self.original.parent/'alias'/'..'/'old.zip'))])

    def test_reparse_ancestor_rejected(self):
        native_lstat = Path.lstat
        redirected = self.original.parent
        def lstat(p, *args, **kwargs):
            s = native_lstat(p, *args, **kwargs)
            if p == redirected:
                class ReparseStat:
                    st_mode = s.st_mode
                    st_file_attributes = 0x400
                return ReparseStat()
            return s
        with patch.object(Path, 'lstat', lstat):
            with self.assertRaisesRegex(ValueError, 'reparse'):
                self.verify()

    def test_size_field_is_checked(self):
        with self.assertRaisesRegex(ValueError, 'mapping identity'):
            self.verify([dict(self.row, bytes=len(self.payload)+1)])

    def test_same_length_corruption_is_detected_by_hash(self):
        self.archive.write_bytes(b'X' * len(self.payload))
        with self.assertRaisesRegex(ValueError, 'Archived/keeper'):
            self.verify()

    def test_hardlink_alias_rejected(self):
        alias = self.base/'alias.zip'
        try:
            os.link(self.archive, alias)
        except (OSError, NotImplementedError):
            self.skipTest('Hardlink support unavailable')
        with self.assertRaisesRegex(ValueError, 'Hardlink alias'):
            self.verify()

    def test_all_independently_pinned_documents_reject_changes(self):
        for name in retention.EVIDENCE:
            p = self.root/name
            before = p.read_bytes()
            p.write_bytes(before+b' ')
            try:
                with self.assertRaisesRegex(ValueError, 'evidence hash mismatch'):
                    self.verify()
            finally:
                p.write_bytes(before)

    def test_source_and_resolution_files_unchanged_on_failure(self):
        before = self.resolution.read_bytes(), self.keeper.read_bytes()
        with self.assertRaises(ValueError):
            self.verify([dict(self.row, sha256='0'*64)])
        self.assertEqual(before, (self.resolution.read_bytes(), self.keeper.read_bytes()))


@unittest.skipUnless(os.environ.get('NSJT_VERIFY_ACTUAL_ARCHIVE_RETENTION') == '1', 'Explicit actual archive I/O opt-in')
class ActualFrozenCleanupTests(unittest.TestCase):
    def test_all_actual_dematerialized_payloads(self):
        path = Path(r'D:\NotSoJapanToge_Archives\cleanup_20261119_01\retention_resolution.local.json')
        d = retention.inspect_resolution(path)
        data = json.loads(path.read_text(encoding='utf-8-sig'))
        rows = [{'path': m['original_path'], 'sha256': m['sha256'], 'bytes': m['bytes']} for m in data['mappings']]
        r = retention.verify_retention(rows, path, d['sha256'], evidence_pins=d['evidence_pins'])
        self.assertEqual((r['checked'], r['archived_files']), (21, 21))


if __name__ == '__main__':
    unittest.main()
