from pathlib import Path
import sys,copy,unittest
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'tools'))
import p32_world as w


class IncrementalKeys(unittest.TestCase):
    def setUp(self):
        self.config=w.read(w.ROOT/'configs/p32_world.json')
        self.inputs={'dem':'a','landuse':'b','partial_route':'c','stage_matching':'d'}
    def test_width_change_does_not_rebuild_accepted_assets(self):
        a=w.build_keys(self.config,self.inputs);c=copy.deepcopy(self.config);c['road_profile']=dict(w.PROFILE,width_m=7)
        b=w.build_keys(c,self.inputs)
        self.assertEqual(a['accepted_asset_library'],b['accepted_asset_library'])
        self.assertEqual(a['proposed_stage_scene'],b['proposed_stage_scene'])
        self.assertNotEqual(a['generated_corridor'],b['generated_corridor'])
    def test_rigid_stage_change_invalidates_attached_connection_only(self):
        a=w.build_keys(self.config,self.inputs);c=copy.deepcopy(self.config);c['stages'][0]['accepted_yaw_degrees']=15
        b=w.build_keys(c,self.inputs)
        self.assertEqual(a['accepted_asset_library'],b['accepted_asset_library'])
        self.assertEqual(a['generated_corridor'],b['generated_corridor'])
        self.assertNotEqual(a['stage_attached_connection_BLOCKED'],b['stage_attached_connection_BLOCKED'])
    def test_vegetation_type_or_seed_invalidates_component(self):
        a=w.build_keys(self.config,self.inputs)
        for field,value in [('seed',99),('forest_example_type','different')]:
            c=copy.deepcopy(self.config);c[field]=value;b=w.build_keys(c,self.inputs)
            self.assertNotEqual(a['generated_corridor'],b['generated_corridor'])


if __name__=='__main__':unittest.main()
