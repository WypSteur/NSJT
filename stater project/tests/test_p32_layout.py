from pathlib import Path
import copy,json,sys,unittest
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'tools'))
from p32_layout import layout_proposals
from p32_stage import point


class ActualLayouts(unittest.TestCase):
    def test_original_port_elevations_and_failures_survive_layout_proposals(self):
        root=Path(__file__).resolve().parents[1]
        load=lambda p:json.loads(p.read_text(encoding='utf-8'))
        paths=[root/'reports/p32_stages01/road_matching.local.json',root/'reports/p32_routes01/final02/compression_candidates.json']
        if not all(p.exists() for p in paths):self.skipTest('Private measured source/route evidence absent')
        matching,compression=map(load,paths);before=copy.deepcopy((matching,compression))
        r=layout_proposals(matching,compression)
        self.assertEqual((matching,compression),before)
        self.assertEqual(len(r['layouts']),12)
        for c in r['layouts']:
            self.assertFalse(c['applied']);self.assertFalse(c['runtime_ready'])
            self.assertEqual(c['screening'],'Rejected by screening')
            self.assertLess(c['destination_planar_residual_m'],1e-8)
            for stage,index in [('akina',0),('akagi',1)]:
                p=c['stage_placements'][stage]
                self.assertEqual(p['scale'],1);self.assertNotIn('translation_z_m',p)
                self.assertEqual(point([1,2,c['original_port_Z_m'][index]],p)[2],c['original_port_Z_m'][index])


if __name__=='__main__':unittest.main()
