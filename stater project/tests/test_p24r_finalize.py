"""Actual original terrain evidence and incremental compiler regression tests."""
import copy
import json
from pathlib import Path
import sys
import unittest
from unittest.mock import patch

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'tools'))
import p24r_finalize as f


class FinalizationTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.obs=f.checked_observation()
        cls.old=f.read(f.DEFAULT_BUILD/'manifest.json')
        cls.assets=f.read(f.DEFAULT_BUILD/'manifests/assets.json')
        cls.typed=f.read(f.DEFAULT_BUILD/'manifests/typed_resources.json')

    def test_frozen_raw_record_matches_parsed_observation(self):
        result=f.validate_binding(self.obs)
        self.assertEqual(result['variant'],'available-Akina-texture-variant')
        self.assertFalse(result['native_contact_verified'])

    def test_global_registration_does_not_replace_actual_binding(self):
        bad=copy.deepcopy(self.obs)
        bad['selectedMaterials'][0]['material']=bad['registeredDefinitions'][1]
        with self.assertRaises(ValueError):f.validate_binding(bad)

    def test_disagreeing_native_vector_is_rejected(self):
        bad=copy.deepcopy(self.obs);bad['materialsVector'][0]['material']['id']=-1
        with self.assertRaisesRegex(ValueError,'vector'):f.validate_binding(bad)

    def test_source_identity_or_ground_association_cannot_be_invented(self):
        for field in ('groundmodelName','persistentId'):
            bad=copy.deepcopy(self.obs)
            for row in bad['selectedMaterials']+bad['materialsVector']:
                row['material'][field]='invented'
            with self.assertRaises(ValueError):f.validate_binding(bad)

    def test_only_exact_old_contracts_receive_scoped_dispositions(self):
        self.assertEqual(len(self.old['blockers']),7)
        resolved=[f.disposition(b)[0] for b in self.old['blockers']]
        self.assertEqual(resolved.count('resolved-mandatory'),1)
        for b in self.old['blockers']:
            bad={**b,'scope':'unreviewed'}
            with self.assertRaisesRegex(ValueError,'unexpected'):f.disposition(bad)

    def test_other_missing_cloud_material_or_audio_remains_blocked(self):
        for b in self.old['blockers']:
            if b.get('scope') in ('scene','base_game'):
                bad={**b,'source':b['source']+'other'}
                with self.assertRaises(ValueError):f.disposition(bad)

    def test_terrain_registration_preserves_all_source_nonidentity_fields(self):
        files,report=f.terrain_payload(self.typed,self.assets,self.obs)
        active=report['active'];source=active['definition'];generated=active['generated']
        self.assertEqual({k:v for k,v in source.items() if k!='diffuseMap'},
                         {k:v for k,v in generated.items() if k not in ('name','diffuseMap')})
        self.assertEqual(generated['internalName'],'ASPHALT')
        self.assertEqual(generated['groundmodelName'],'ASPHALT')
        self.assertEqual(len(json.loads(files[f.TERRAIN_BRIDGE])),1)
        self.assertNotIn(report['inactive']['output'],files)
        self.assertEqual(generated['diffuseMap'],'/'+report['texture']['output'])

    def test_duplicate_or_ambiguous_typed_inputs_refused(self):
        terrain=[r for r in self.typed if r['kind']=='terrain_material']
        with self.assertRaisesRegex(ValueError,'source set'):
            f.terrain_payload(self.typed+[terrain[0]],self.assets,self.obs)
        assets=copy.deepcopy(self.assets)
        assets['resources'] += [r for r in assets['resources'] if 'LookImTerrainLOL' in r['source_member']]
        with self.assertRaisesRegex(ValueError,'unique'):f.terrain_payload(self.typed,assets,self.obs)

    def test_unexpected_required_path_still_fails_closure(self):
        _,terrain=f.terrain_payload(self.typed,self.assets,self.obs)
        assets={'edges':[{'target':'/'+f.BASE+'missing.dds','owner':'required-road'}]}
        with self.assertRaisesRegex(ValueError,'required canonical'):
            f.dependency_check({},assets,{'references':[]},{'forest_definitions':[]},terrain)

    def test_existing_release_cannot_be_overwritten(self):
        with self.assertRaisesRegex(ValueError,'fresh ignored'):f.build(f.DEFAULT_BUILD)
        if f.DEFAULT_OUTPUT.exists():
            with self.assertRaisesRegex(ValueError,'fresh ignored'):f.build(f.DEFAULT_OUTPUT)


if __name__=='__main__':unittest.main()
