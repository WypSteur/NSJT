"""Contracts for the bounded logger and observed source/native API references."""
import json
from pathlib import Path
import sys
import unittest
import xml.etree.ElementTree as ET
import zipfile

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'tools'))
import p22s_observe as observer

ROOT=Path(__file__).resolve().parents[1]
INSTALL=Path('D:/SteamLibrary/steamapps/common/BeamNG.drive')
BUILD=ROOT/'build/p22r/release01'
NS={'c':'http://www.collada.org/2005/11/COLLADASchema'}


class ObservationContracts(unittest.TestCase):
    def test_rejects_unsafe_ambiguous_and_unbounded_logger_configuration(self):
        for names in ['a',[],['a','a'],['a";danger'],['a\n'],list('abcdefghijklmnopqrstuvwxyz')]:
            with self.assertRaises(ValueError):observer.lua_fragment(names)
        for interval in [0,0.49,11,float('nan'),True]:
            with self.assertRaises(ValueError):observer.lua_fragment(['a'],interval)
        for limit in [0,601,1.1,True]:
            with self.assertRaises(ValueError):observer.lua_fragment(['a'],max_samples=limit)

    def test_distance_metric_targets_world_bounds_center_not_origin(self):
        self.assertAlmostEqual(observer.distance_to_center([10,1,2],[0,0,0],[4,2,4]),8)
        self.assertEqual(observer.distance_to_center([2,1,2],[0,0,0],[4,2,4]),0)
        for args in [([0,0],[0,0,0],[1,1,1]),([0,0,0],[2,0,0],[1,1,1]),
                     ([float('inf'),0,0],[0,0,0],[1,1,1])]:
            with self.assertRaises(ValueError):observer.distance_to_center(*args)

    def test_api_reads_match_installed_read_only_call_sites(self):
        camera=INSTALL/'lua/ge/extensions/mcp/tools/camera.lua'
        bbox=INSTALL/'lua/ge/extensions/editor/objectScreenSizeViz.lua'
        if not camera.exists():self.skipTest('Installed API evidence unavailable')
        c=camera.read_text();b=bbox.read_text()
        for call in ['core_camera.getPosition()','core_camera.getQuat()','core_camera.getFovDeg()',
                     'core_camera.getActiveCamName(0)']:
            self.assertIn(call,c);self.assertIn(call,observer.lua_fragment(['a']))
        for call in ['obj:getWorldBox()','box:getCenter()','canvas:getWindowClientSizeXY()']:
            self.assertIn(call,b)

    def test_actual_source_and_derivative_detail_hierarchies_remain_equal(self):
        if not BUILD.exists():self.skipTest('Private accepted fixture unavailable')
        manifest=json.loads((BUILD/'manifest.json').read_text())
        expected=[('base00',2,0),('start01',1,0),('node_a200',0,1),('bb_autobillboard25',0,0)]
        for row in manifest['mesh_comparisons']:
            c=manifest['source_consumers'][row['pilot']]
            with zipfile.ZipFile(c['archive']) as z:original=z.read(c['shape_member'])
            derived=(BUILD/row['output']).read_bytes()
            nodes=lambda data:[(n.get('name'),len(n.findall('c:node',NS)),len(n.findall('c:instance_geometry',NS)))
                               for n in ET.fromstring(data).findall('.//c:visual_scene//c:node',NS)]
            self.assertEqual(nodes(original),expected);self.assertEqual(nodes(derived),expected)


if __name__=='__main__':unittest.main()
