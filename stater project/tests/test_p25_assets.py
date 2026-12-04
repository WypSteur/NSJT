"""Actual immutable Akagi asset graph, preservation and append-only regression."""
import copy
import hashlib
import json
from pathlib import Path
import re
import sys
import tempfile
import unittest
import zipfile

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'tools'))
import p25_assets as assets
from p22_registry import CanonicalRegistry
from p24_dae import inspect_dae, convert_dae, verify_dae


class CompleteAkagiAssets(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.before=(assets.SOURCE.stat().st_size,assets.SOURCE.stat().st_mtime_ns,assets.digest(assets.SOURCE.read_bytes()))
        cls.seed=CanonicalRegistry.load(assets.SEED_REGISTRY).to_dict()
        cls.compiled=assets.compile_assets()
        cls.report=cls.compiled['report']

    def test_every_actual_mesh_converted_and_strictly_verified(self):
        self.assertEqual(len(self.report['meshes']),611)
        self.assertEqual(len({m['source_member'] for m in self.report['meshes']}),611)
        counts={}
        for mesh in self.report['meshes']:
            self.assertEqual(mesh['preservation']['source_sha256'],mesh['source_sha256'])
            self.assertEqual(mesh['preservation']['generated_sha256'],assets.digest(self.compiled['files'][mesh['output']]))
            for key,count in mesh['source_inspection']['primitive_counts'].items():counts[key]=counts.get(key,0)+count
        self.assertEqual(counts,{'triangles':1151,'lines':7,'polylist':0})
        self.assertFalse(any(x['code']=='UNSUPPORTED_DAE_DIALECT' for x in self.report['blockers']))

    def test_complete_seed_registry_records_including_aliases_unchanged(self):
        now=self.compiled['registry'].to_dict()
        for key,identity in [('sources','source_id'),('resources','canonical_id')]:
            current={x[identity]:x for x in now[key]}
            for source in self.seed[key]:self.assertEqual(current[source[identity]],source)
        self.compiled['registry'].validate()
        self.assertTrue(self.report['seed_records_unchanged'])
        self.assertEqual(len(self.report['seed_alias_sharing_deferred']),95)

    def test_all_member_dispositions_and_source_integrity_accounted(self):
        with zipfile.ZipFile(assets.SOURCE) as z:
            self.assertEqual({r['source_member'] for r in self.report['members']},set(z.namelist()))
            self.assertEqual(sum(r['source_sha256'] is not None for r in self.report['members']),860)
            self.assertEqual(sum(r['source_sha256'] is None for r in self.report['members']),60)
            for row in self.report['members']:
                if row['source_sha256'] is not None:self.assertEqual(assets.digest(z.read(row['source_member'])),row['source_sha256'])
        self.assertEqual(self.before,(assets.SOURCE.stat().st_size,assets.SOURCE.stat().st_mtime_ns,assets.digest(assets.SOURCE.read_bytes())))
        self.assertEqual(self.report['source_zip_runtime_dependencies'],[])
        self.assertFalse(self.report['runtime_verified'])

    def test_all_original_media_and_terrain_payloads_preserved(self):
        kinds={'texture':0,'image':0,'audio':0,'terrain':0}
        with zipfile.ZipFile(assets.SOURCE) as z:
            for row in self.report['resources']:
                if row['kind'] in kinds:
                    self.assertEqual(self.compiled['files'][row['output']],z.read(row['source_member']))
                    kinds[row['kind']]+=1
        self.assertEqual(kinds,{'texture':146,'image':43,'audio':10,'terrain':1})

    def test_material_nonidentity_properties_physics_and_omissions_unchanged(self):
        self.assertEqual(len(self.report['materials']),77)
        count=0
        for row in self.report['materials']:
            if 'generated' not in row:continue
            original=copy.deepcopy(row['source']);generated=copy.deepcopy(row['generated'])
            for keys,value in assets.texture_edges(original):assets.assign(generated,keys,value)
            if 'cubemap' in original:generated['cubemap']=original['cubemap']
            for name in ['name','mapTo','persistentId']:original.pop(name,None);generated.pop(name,None)
            self.assertEqual(original,generated,row['source_name']);count+=1
        self.assertEqual(count,75)

    def test_material_persistent_ids_scoped_without_changing_shader_or_omissions(self):
        remaps=self.report['persistent_id_remappings'];self.assertEqual(len(remaps),9)
        self.assertEqual(len({r['generated_persistent_id'] for r in remaps}),9)
        for row in remaps:
            self.assertNotEqual(row['source_persistent_id'],row['generated_persistent_id'])
            self.assertEqual(row['generated_persistent_id'],assets.namespaced_persistent_id(row['source_member'],row['source_name'],row['canonical_id']))
        for row in self.report['materials']:
            if 'generated' in row:self.assertEqual('persistentId' in row['source'],'persistentId' in row['generated'])

    def test_required_missing_payloads_remain_explicit_no_invented_images(self):
        blockers=self.report['blockers'];self.assertEqual(len(blockers),5)
        self.assertEqual({x['code'] for x in blockers},{'MISSING_SOURCE_DEPENDENCY'})
        self.assertEqual(sum(x['field']=='image/init_from' for x in blockers),1)
        unused={'MI_SSS_akagi_dry_plant_03','MI_SSS_akagi_dry_plant_07'}
        self.assertFalse(any(unused.intersection(m['slot_map']) for m in self.report['meshes']))
        for blocker in blockers:self.assertNotIn(blocker['generated_reference'].lstrip('/'),self.compiled['files'])
        self.assertTrue(any(x['source_reference']=='/mnt/Data_SSD/gry/etko/akagiBigmap.png' for x in blockers))

    def test_mesh_slots_and_dependency_ids_resolve(self):
        registry=self.compiled['registry']
        for mesh in self.report['meshes']:
            self.assertTrue(set(mesh['slot_map'].values()).issubset({x['runtime_name'] for x in registry.resources.values()}))
            for value in registry.resources[mesh['canonical_id']]['dependencies'].values():self.assertIn(value,registry.resources)
        self.assertTrue(any(len(m['slot_map'])>1 for m in self.report['meshes']))

    def test_actual_lines_and_multimaterial_numeric_changes_rejected(self):
        chosen=[next(m for m in self.report['meshes'] if m['source_inspection']['primitive_counts']['lines']),next(m for m in self.report['meshes'] if len(m['slot_map'])>1)]
        with zipfile.ZipFile(assets.SOURCE) as z:
            for mesh in chosen:
                source=z.read(mesh['source_member']);generated=self.compiled['files'][mesh['output']]
                verify_dae(source,generated,mesh['slot_map'],mesh['uri_map'] or None)
                match=re.search(rb'(<float_array\b[^>]*>)([^<]+)',generated)
                self.assertIsNotNone(match)
                values=match.group(2);number=re.search(rb'[-+]?(?:\d+(?:\.\d*)?|\.\d+)(?:[eE][-+]?\d+)?',values)
                changed=values[:number.start()]+b'987654321'+values[number.end():]
                corrupted=generated[:match.start(2)]+changed+generated[match.end(2):]
                with self.assertRaises(ValueError):verify_dae(source,corrupted,mesh['slot_map'],mesh['uri_map'] or None)

    def test_deterministic_second_compile_accepts_registry_instance_without_mutation(self):
        seed=CanonicalRegistry.load(assets.SEED_REGISTRY);before=seed.to_dict()
        other=assets.compile_assets(registry_in=seed)
        self.assertEqual(seed.to_dict(),before)
        self.assertEqual(other['files'],self.compiled['files'])
        self.assertEqual(other['registry'].to_dict(),self.compiled['registry'].to_dict())
        # A registry instance is fingerprinted structurally; source paths and
        # every generated asset/resource identity still remain equal.
        other_report=copy.deepcopy(other['report']);expected=copy.deepcopy(self.report)
        other_report.pop('seed_registry_sha256');expected.pop('seed_registry_sha256')
        self.assertEqual(other_report,expected)


class StrictInputBoundary(unittest.TestCase):
    def test_wrong_source_archive_rejected_before_conversion(self):
        with tempfile.TemporaryDirectory() as tmp:
            path=Path(tmp)/'wrong.zip';path.write_bytes(b'not the immutable source')
            with self.assertRaisesRegex(ValueError,'Immutable Akagi'):assets.compile_assets(source=path)


if __name__=='__main__':unittest.main()
