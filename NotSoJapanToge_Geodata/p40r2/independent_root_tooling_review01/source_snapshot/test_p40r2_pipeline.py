from pathlib import Path
import json,sys,tempfile,unittest,hashlib
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'tools'))
from p40r2_pipeline import require_gates,GEOMETRY_GATES

class PipelineGates(unittest.TestCase):
    def test_environment_requires_closed_physical_geometry(self):
        with tempfile.TemporaryDirectory()as d:
            p=Path(d)/'review.json';p.write_text(json.dumps({'gates':{k:{'status':'Passed'}for k in GEOMETRY_GATES if k!='integration_boundaries'}}))
            with self.assertRaisesRegex(ValueError,'not Passed'):require_gates(p,GEOMETRY_GATES)
    def test_review_is_bound_to_actual_geometry_and_evidence(self):
        with tempfile.TemporaryDirectory()as d:
            d=Path(d);g=d/'geometry';g.write_bytes(b'actual geometry');e=d/'evidence';e.write_bytes(b'actual independent comparison');p=d/'review.json';pin=lambda q:hashlib.sha256(q.read_bytes()).hexdigest()
            p.write_text(json.dumps({'geometry_sha256':pin(g),'gates':{k:{'status':'Passed'}for k in GEOMETRY_GATES},'evidence_hashes':{str(e):pin(e)}}))
            require_gates(p,GEOMETRY_GATES,g);g.write_bytes(b'changed geometry')
            with self.assertRaisesRegex(ValueError,'another artifact'):require_gates(p,GEOMETRY_GATES,g)
            e.write_bytes(b'changed independent evidence')
            with self.assertRaisesRegex(ValueError,'changed'):require_gates(p,GEOMETRY_GATES)

if __name__=='__main__':unittest.main()
