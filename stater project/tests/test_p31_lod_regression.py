"""Regressions from actual failed P3.1 shapes/log, no native engine execution."""
from pathlib import Path
import sys
import unittest
import xml.etree.ElementTree as ET
import zipfile
import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT/'tools'))
import p30_backend as backend
from p31_native_health import acceptance, scene_failures
from p31_lod_repair import repair_dae

FAILED = ROOT/'build/p30_connector/release02/not_so_japan_toge.zip'
LOG = ROOT/'reports/p31_runtime01/session_crossing01/runtime/beamng.log'
Q = '{'+backend.NS+'}'


def signature(root):
    return ET.tostring(root, encoding='utf-8')


class NativeLodRegressionTests(unittest.TestCase):
    def test_generator_replaces_only_the_failed_mesh_node_identity(self):
        with zipfile.ZipFile(FAILED) as archive:
            names = [n for n in archive.namelist() if '/art/generated/connectors/' in n and n.endswith('.dae')]
            self.assertEqual(len(names), 2)
            for name in names:
                old = ET.fromstring(archive.read(name))
                sources = old.findall('.//'+Q+'source')
                arrays = {s.get('id'):s.find(Q+'float_array').text for s in sources}
                mesh = old.find('.//'+Q+'geometry')
                shape_name = mesh.get('name')
                positions = np.array(list(map(float, arrays[shape_name+'-positions'].split()))).reshape(-1,3)
                tri = old.find('.//'+Q+'triangles')
                indices = np.array(list(map(int, tri.find(Q+'p').text.split()))).reshape(-1,3,3)
                triangles = indices[:,:,0]
                material = old.find('.//'+Q+'material').get('name')
                new = ET.fromstring(backend.dae_mesh(positions, triangles, material, shape_name))
                old_mesh_node = old.find('.//'+Q+'node[@name="'+shape_name+'_a0"]')
                self.assertIsNotNone(old_mesh_node)
                self.assertIsNotNone(new.find('.//'+Q+'node[@name="'+shape_name+'_a300"]'))
                # Undo precisely the approved id/name changes, then compare the
                # entire parsed XML, including every numerical text payload.
                new_mesh_node = new.find('.//'+Q+'node[@name="'+shape_name+'_a300"]')
                new_mesh_node.set('id', shape_name+'_a0')
                new_mesh_node.set('name', shape_name+'_a0')
                self.assertEqual(signature(old), signature(new))

    def test_actual_native_invalid_details_fail_despite_complete_markers(self):
        text = LOG.read_text(encoding='utf-8', errors='replace')
        self.assertIn('P31_START_PASSED', text)
        self.assertIn('P31_CAPTURE_COMPLETE', text)
        failures = scene_failures(text)
        lod = [v for v in failures if v['kind']=='invalid_shape_detail_levels']
        self.assertEqual(len(lod), 2)
        self.assertIn('/deck.dae', lod[0]['line'])
        self.assertIn('/viaduct_support.dae', lod[1]['line'])
        self.assertFalse(acceptance(text, False)['accepted'])

    def test_bounded_repair_is_exactly_the_generator_correction(self):
        with zipfile.ZipFile(FAILED) as archive:
            for name in archive.namelist():
                if '/art/generated/connectors/' not in name or not name.endswith('.dae'):continue
                old=archive.read(name);new,report=repair_dae(old)
                before=('<node id="'+report['old_node']+'" name="'+report['old_node']+'"').encode()
                after=('<node id="'+report['new_node']+'" name="'+report['new_node']+'"').encode()
                offset=new.index(after)
                self.assertEqual(new[:offset]+before+new[offset+len(after):],old)
                self.assertTrue(report['all_other_bytes_unchanged'])
                with self.assertRaisesRegex(ValueError,'zero LOD'):repair_dae(new)

    def test_ambiguous_or_unsupported_generated_serialization_is_rejected(self):
        with zipfile.ZipFile(FAILED) as archive:
            name=next(n for n in archive.namelist() if n.endswith('/deck.dae'))
            payload=archive.read(name)
        root=ET.fromstring(payload)
        mesh_node=root.find('.//'+Q+'node[@name="start01"]/'+Q+'node')
        node_name=mesh_node.get('name')
        unsupported=payload.replace(('id="'+node_name+'"').encode(),("id='"+node_name+"'").encode(),1)
        with self.assertRaisesRegex(ValueError,'serialization'):repair_dae(unsupported)
        start=root.find('.//'+Q+'node[@name="start01"]')
        start.append(ET.fromstring(ET.tostring(mesh_node)))
        with self.assertRaisesRegex(ValueError,'Ambiguous'):repair_dae(ET.tostring(root))

    def test_shutdown_allocator_messages_are_not_scene_lod_errors(self):
        self.assertEqual(scene_failures('42|E|d3d12ma| UNFREED ALLOCATION'), [])
        self.assertIsNone(acceptance('P31_CAPTURE_COMPLETE', None)['accepted'])


if __name__ == '__main__':
    unittest.main()
