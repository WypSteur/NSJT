import copy
from pathlib import Path
import sys
import unittest
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'tools'))
from p1_contract import catalog_errors


class CatalogContractTests(unittest.TestCase):
    def fixture(self):
        sha='a'*64
        return {'in_game_verified':False,'stages':[{'stage_id':'demo','source_sha256':sha,
            'assets':[{'member':'levels/demo/road.dae','asset_id':sha+':levels/demo/road.dae',
                       'primitives':[],'scene_instances':[]}],'endpoints':[]}]}

    def test_identity_and_hash_consistency(self):
        c=self.fixture();self.assertEqual(catalog_errors(c),[])
        c['stages'][0]['assets'][0]['asset_id']='wrong'
        self.assertIn('demo: asset/source ID mismatch',catalog_errors(c))

    def test_duplicate_identity_and_engine_claim_rejected(self):
        c=self.fixture();c['stages'][0]['assets']*=2;c['in_game_verified']=True
        self.assertIn('demo: duplicate member identity',catalog_errors(c))
        self.assertIn('P1 must not claim game verification',catalog_errors(c))

    def test_broken_measured_endpoint_reference_rejected(self):
        c=self.fixture();c['stages'][0]['endpoints']=[{'endpoint_id':'end','validation':{'in_game_verified':False},
            'position_m':[0,0,0],'support_origin':{'asset_member':'absent.dae'}}]
        self.assertIn('demo: endpoint asset reference unresolved',catalog_errors(c))


if __name__=='__main__':unittest.main()
