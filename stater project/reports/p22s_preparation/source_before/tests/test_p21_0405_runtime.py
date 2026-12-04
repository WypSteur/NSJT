"""Version/context guard regressions; never stage data or start BeamNG."""
import copy
import json
from pathlib import Path
import sys
import tempfile
import unittest
import hashlib
import zipfile

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'tools'))
import p21_0405_runtime as runtime


class UpdatedRuntimeGuards(unittest.TestCase):
    def discovery(self):
        return dict(running_beamng_processes=[],installs=[dict(file_version=runtime.VERSION,executable_sha256=runtime.EXE_SHA256)])

    def test_reviewed_version_and_hash_are_required(self):
        d=self.discovery();self.assertEqual(runtime.validate_discovery(d),d['installs'][0])
        for version,pin in [('0.40.4.0.296339',runtime.EXE_SHA256),(runtime.VERSION,'0'*64)]:
            d=self.discovery();d['installs'][0].update(file_version=version,executable_sha256=pin)
            with self.assertRaisesRegex(ValueError,'exact reviewed'):runtime.validate_discovery(d)

    def test_external_running_process_blocks_new_preparation(self):
        d=self.discovery();d['running_beamng_processes']=[dict(name='BeamNG.drive.x64',pid=1)]
        with self.assertRaisesRegex(ValueError,'running'):runtime.validate_discovery(d)

    def test_duplicate_installations_are_not_silently_selected(self):
        d=self.discovery();d['installs'].append(copy.deepcopy(d['installs'][0]))
        with self.assertRaisesRegex(ValueError,'exact reviewed'):runtime.validate_discovery(d)

    def test_prior_control_acceptance_needs_real_recorded_success(self):
        with tempfile.TemporaryDirectory(prefix='p21-review-test-') as directory:
            p=Path(directory)/'review.json'
            good=dict(exit_code=0,checks={'frozen_evidence':True},human_observation='Yes—support, steering and braking worked')
            p.write_text(json.dumps(good));runtime.validate_control_evidence(p)
            for changes in [dict(exit_code=None),dict(exit_code=1),dict(checks={}),dict(checks={'frozen_evidence':False}),dict(human_observation='done')]:
                d=dict(good,**changes);p.write_text(json.dumps(d))
                with self.assertRaisesRegex(ValueError,'not accepted'):runtime.validate_control_evidence(p)

    def test_new_profile_is_separate_from_completed_control(self):
        p=runtime.target_profile()
        self.assertEqual(p,Path.home()/'BeamNG_P21'/'probe0405_01')
        self.assertNotEqual(p,Path.home()/'BeamNG_P21'/'probe01')

    def test_installed_archive_member_is_verified_without_extracting(self):
        with tempfile.TemporaryDirectory(prefix='p21-engine-test-') as directory:
            p=Path(directory)/'engine.zip';raw=b'{"observedGroundModel":{}}'
            with zipfile.ZipFile(p,'x') as z:z.writestr('art/groundmodels.json',raw)
            record=dict(archive=str(p),member='art/groundmodels.json',sha256=hashlib.sha256(raw).hexdigest())
            runtime.check_engine_records([record])
            self.assertEqual({x.name for x in Path(directory).iterdir()},{'engine.zip'})
            with self.assertRaisesRegex(ValueError,'archive member changed'):
                runtime.check_engine_records([dict(record,sha256='0'*64)])


if __name__=='__main__':unittest.main()
