"""Actual-source dialect and release-boundary regression tests."""
import copy
import sys
from pathlib import Path
import unittest

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'tools'))
from p24_assets import texture_edges, path_key
from p24_build import release_gate, merge, DEFAULT_BUILD, verify_tree
from p24_base_game import inspect
from p24_verify import verify
from p24_runtime import preflight, proposed_context
from p24_ground_models import inspect as inspect_ground_models


class BuildBoundaryTests(unittest.TestCase):
    def test_blocked_or_incomplete_source_contract_cannot_release(self):
        with self.assertRaisesRegex(ValueError,'release blocked'):
            release_gate({'blockers':[{'code':'unresolved'}],'dependency_closure_complete':False})
        with self.assertRaisesRegex(ValueError,'completeness mismatch'):
            release_gate({'blockers':[],'dependency_closure_complete':True,'source_counts':{}})

    def test_resource_conflicts_and_unreviewed_reference_fields_rejected(self):
        with self.assertRaisesRegex(ValueError,'Conflicting'):
            merge({'levels/probe/a':b'1'},{'levels/probe/a':b'2'})
        with self.assertRaisesRegex(ValueError,'Unsafe'):
            path_key('/levels/../secret')
        with self.assertRaisesRegex(ValueError,'Unreviewed'):
            texture_edges({'unexpected':'/levels/source/a.png'})

    def test_actual_installed_reference_limits_remain_explicit(self):
        result=inspect()
        self.assertEqual(len(result['asset_paths']),3)
        self.assertIn('rain_drop',result['reference_names'])
        self.assertNotIn('cubemap_ckmorning',result['reference_names'])
        self.assertEqual({r['reference'] for r in result['report']['blockers']},
                         {'cubemap_ckmorning','event:>Ambient>3D Shared>Airplanes'})
        self.assertFalse(result['report']['runtime_staged_or_launched'])

    def test_declared_ground_associations_and_omissions_are_not_contact_claims(self):
        result=inspect_ground_models()
        self.assertEqual(len(result['rows']),81)
        explicit=[r for r in result['rows'] if r['present']]
        self.assertEqual(len(explicit),19)
        self.assertTrue(all(r['installed_casefold_name_or_alias_candidates'] for r in explicit))
        self.assertFalse(result['native_contact_verified'])


class IntegratedActualSourceTests(unittest.TestCase):
    def test_built_source_scene_forest_media_and_registry_preservation(self):
        # Building is a separate explicit command, never a test side effect.
        self.assertTrue((DEFAULT_BUILD/'manifest.json').is_file(),'Run tools/p24_build.py build before integrated verification')
        result=verify(all_meshes=False)
        self.assertEqual(result['checks']['source_file_members'],1058)
        self.assertEqual(result['checks']['scene_records_exact_except_identities_and_declared_references'],1047)
        self.assertEqual(result['checks']['forest_instances_all_attributes_compared'],44024)
        self.assertEqual(result['checks']['material_definitions_nonidentity_fields_compared'],79)
        self.assertTrue(result['checks']['blocked_release_refused'])

    def test_native_preflight_cannot_bypass_blocked_complete_stage(self):
        self.assertFalse(proposed_context()['authorization'])
        self.assertEqual(proposed_context()['launch_budget'],0)
        self.assertIsNone(proposed_context()['package'])
        with self.assertRaisesRegex(ValueError,'release blocked'):
            preflight()


if __name__=='__main__':unittest.main()
