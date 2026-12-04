from pathlib import Path
import sys,unittest,json,xml.etree.ElementTree as ET
from unittest.mock import patch
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'tools'))
import p33_resources
from p33_resources import verify,qualified_landscape
from p22_registry import CanonicalRegistry


class ActualGeneratedResourceTests(unittest.TestCase):
    def test_actual_overlay_has_typed_material_closure_and_no_registry_migration(self):
        folder=Path(r'D:\NotSoJapanToge_Geodata\p33\resources01')
        if not folder.exists():self.skipTest('Private generated resource overlay absent')
        result=verify(folder)
        self.assertEqual(result['alternatives'],3)
        self.assertTrue(result['static_dependency_closure'])
        self.assertTrue(result['old_resources_unchanged'])
        self.assertEqual(result['native_binding'],'Unknown')

    def test_actual_landscape_layer_preserves_geometry_and_resolves_own_dirt_material(self):
        folder=Path(r'D:\NotSoJapanToge_Geodata\p33\resources_landscape01')
        if not folder.exists():self.skipTest('Private generated landscape resource layer absent')
        read=lambda p:json.loads(p.read_text(encoding='utf-8'))
        m=read(folder/'manifest.json');old=CanonicalRegistry.load(Path(m['base_resource_layer'])/'registry.json')
        new=CanonicalRegistry.load(folder/'registry.json')
        for identity,row in old.resources.items():self.assertEqual(new.resources[identity],row)
        self.assertEqual(len(new.resources)-len(old.resources),2)
        mesh=new.resources[m['mesh_id']];mat=new.resources[m['material_id']]
        self.assertEqual(mesh['dependencies'],{'surface_material':m['material_id']})
        definition=read(folder/'levels/not_so_japan_toge'/mat['output_path'])[mat['runtime_name']]
        self.assertEqual(definition['mapTo'],mat['runtime_name']);self.assertEqual(definition['groundType'],'DIRT')
        ns={'c':'http://www.collada.org/2005/11/COLLADASchema'}
        generated=ET.parse(folder/'levels/not_so_japan_toge'/mesh['output_path'])
        original=ET.parse(Path(r'D:\NotSoJapanToge_Geodata\p33\landscape03\terrain_PROVISIONAL.dae'))
        for query in ('.//c:float_array','.//c:triangles/c:p'):
            self.assertEqual([x.text for x in original.findall(query,ns)],[x.text for x in generated.findall(query,ns)])
        names=[x.attrib['name'] for x in generated.findall('.//c:library_materials/c:material',ns)]
        self.assertEqual(names,[mat['runtime_name']])
        self.assertFalse(m['runtime_ready']);self.assertEqual(m['copied_base_assets'],0)

    def test_actual_landscape_review_rejects_stale_geometry_before_output(self):
        folder=Path(r'D:\NotSoJapanToge_Geodata\p33\landscape03')
        if not folder.exists():self.skipTest('Private reviewed terrain absent')
        qualified_landscape(folder)
        original_sha=p33_resources.sha
        with patch.object(p33_resources,'sha',side_effect=lambda p:'0'*64 if Path(p).name=='terrain_geometry.npz' else original_sha(p)):
            with self.assertRaisesRegex(ValueError,'geometry differs'):qualified_landscape(folder)

    def test_actual_landscape_review_rejects_stale_profile_or_placements(self):
        folder=Path(r'D:\NotSoJapanToge_Geodata\p33\landscape03')
        if not folder.exists():self.skipTest('Private reviewed terrain absent')
        original_load=p33_resources.load;original_sha=p33_resources.sha
        def changed_plan(p):
            result=original_load(p)
            if Path(p).name=='terrain_plan.json':result['profile']['reference_cross_relief_factor']+=.01
            return result
        with patch.object(p33_resources,'load',side_effect=changed_plan):
            with self.assertRaisesRegex(ValueError,'profile differs'):qualified_landscape(folder)
        with patch.object(p33_resources,'sha',side_effect=lambda p:'0'*64 if Path(p).name=='placements.json' else original_sha(p)):
            with self.assertRaisesRegex(ValueError,'different geometry or placements'):qualified_landscape(folder)


if __name__=='__main__':unittest.main()
