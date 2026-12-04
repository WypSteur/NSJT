from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'tools'))
from p2_runtime import collect_evidence,compare_logs,compare_protected,isolated_path,make_plan,parse_log


class RuntimeTests(unittest.TestCase):
    def test_profile_and_installation_paths_are_rejected(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp);normal=root/'normal';install=root/'install'
            for bad in (normal,normal/'child',root,install/'child'):
                with self.assertRaises(ValueError):isolated_path(bad,normal,install)
            self.assertEqual(isolated_path(root/'isolated',normal,install),root/'isolated')

    def test_log_comparison_ignores_timestamp_only(self):
        a=parse_log('0.1|W|material|missing texture\n0.2|I|baseFS|userpath isolated')
        b=parse_log('8.1|W|material|missing texture\n8.2|E|lua|failed load')
        r=compare_logs(a,b)
        self.assertEqual(r['new_issue_signatures'],['E|lua|failed load'])
        self.assertEqual(a['severity_counts'],{'I':1,'W':1})
        self.assertEqual(len(a['context_events']),1)

    def test_missing_logs_never_count_as_runtime_success(self):
        with tempfile.TemporaryDirectory() as tmp:
            result=collect_evidence(Path(tmp)/'absent',Path(tmp)/'evidence')
            self.assertEqual(result['status'],'Unknown');self.assertEqual(result['files'],[])

    def test_collection_copies_existing_log_without_mutating_source(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp);user=root/'isolated';user.mkdir();log=user/'beamng.log'
            payload=b'0.1|E|shape|failed\n';log.write_bytes(payload)
            result=collect_evidence(user,root/'evidence')
            self.assertEqual(log.read_bytes(),payload)
            self.assertEqual((root/'evidence'/'beamng.log').read_bytes(),payload)
            self.assertEqual(result['status'],'Observed')
            self.assertTrue(result['files'][0]['source_hash_matches_copy'])
            with self.assertRaises(ValueError):collect_evidence(user,user/'evidence')

    def test_protected_diff_catches_added_removed_and_changed(self):
        a={'files':[{'path':'same','sha256':'a'},{'path':'removed','sha256':'x'}]}
        b={'files':[{'path':'same','sha256':'b'},{'path':'added','sha256':'y'}]}
        diff=compare_protected(a,b)
        self.assertEqual(diff['changed'],['same']);self.assertEqual(diff['removed'],['removed'])
        self.assertEqual(diff['added'],['added']);self.assertFalse(diff['unchanged'])
        self.assertTrue(compare_protected(a,a)['unchanged'])

    def test_new_plans_omit_installed_startup_failure_flags(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp)
            d={'installs':[{'install_root':str(root/'install'),'executable':'game.exe','product_version':'observed','executable_sha256':'hash'}],
               'normal_profile':str(root/'normal'),'proposed_isolation_root':str(root/'isolated'),'running_beamng_processes':[]}
            c={'stages':[{'stage_id':'gameproject_akina_day_dry','source_archive':'source.zip','source_sha256':'hash','endpoints':[]}]}
            with patch('p2_runtime.sample_midstage',return_value=[]):r=make_plan(d,c,root)
            argv=r['stages'][0]['bootstrap_argv']
            self.assertNotIn('-windowed',argv);self.assertNotIn('-gfx',argv);self.assertIn('-nosteam',argv)
            self.assertFalse((root/'isolated').exists())
            d['running_beamng_processes']=[{'pid':123}]
            with self.assertRaises(ValueError):make_plan(d,c,root)


if __name__=='__main__':unittest.main()
