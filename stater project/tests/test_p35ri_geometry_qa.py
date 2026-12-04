"""Independent native-column Forest / actual boundary geometry checks."""
import copy
import json
from pathlib import Path
import sys
import unittest
import tempfile
import numpy as np
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'tools'))
import p35ri_geometry_qa as qa

class IntegratedGeometryQA(unittest.TestCase):
    def placement(self):return {'scale':1,'source_anchor_xy_m':[0,0],'yaw_degrees':-37,'translation_xyz_m':[42,-10,15]}

    def source(self):
        return {'pos':[8,5,6],'rotationMatrix':[0,1,0,0,0,1,1,0,0],'scale':1.27,'ctxid':123,'type':'source_tree','customAuthoredMetadata':'retained'}

    def candidate(self,source):
        # Scalar column rotation independent of verify_forest_row's matrix path.
        import math
        p=self.placement();c=math.cos(math.radians(-37));s=math.sin(math.radians(-37))
        rotate=lambda v:[c*v[0]-s*v[1],s*v[0]+c*v[1],v[2]]
        out=copy.deepcopy(source);out['pos']=(np.array(rotate(source['pos']))+p['translation_xyz_m']).tolist()
        out['rotationMatrix']=sum([rotate(source['rotationMatrix'][i:i+3]) for i in (0,3,6)],[]);out['type']='canonical_tree'
        return out

    def test_immutable_authored_forest_rigid_basis_and_metadata(self):
        source=self.source();candidate=self.candidate(source)
        ep,eb=qa.verify_forest_row(source,candidate,dict(source,type='canonical_tree'),self.placement())
        self.assertLess(ep,1e-12);self.assertLess(eb,1e-13)

    def test_reject_old_row_major_forest_composition(self):
        source=self.source();candidate=self.candidate(source);r,_=qa.yaw(self.placement())
        candidate['rotationMatrix']=(r@np.array(source['rotationMatrix']).reshape(3,3)).ravel().tolist()
        with self.assertRaisesRegex(ValueError,'rigid transform mismatch'):
            qa.verify_forest_row(source,candidate,dict(source,type='canonical_tree'),self.placement())

    def test_reject_scale_ctxid_or_type_regression(self):
        source=self.source()
        for field,value in [('scale',1),('ctxid',0),('type','source_tree'),('customAuthoredMetadata','removed')]:
            with self.subTest(field=field):
                candidate=self.candidate(source);candidate[field]=value
                with self.assertRaises(ValueError):qa.verify_forest_row(source,candidate,dict(source,type='canonical_tree'),self.placement())

    def test_actual_mesh_boundary_discriminator(self):
        tris=np.array([[[0,0,0],[2,0,0],[0,2,0]],[[2,0,0],[2,2,0],[0,2,0]]])
        segments=qa.boundary_segments(tris)
        self.assertEqual(len(segments),4) # shared diagonal is not an exterior seam
        np.testing.assert_allclose(qa.boundary_residual([[1,0,0],[2,1,0]],segments),[0,0])
        self.assertAlmostEqual(qa.boundary_residual([[1,1,0]],segments)[0],1)
        self.assertAlmostEqual(qa.boundary_residual([[1,0,.125]],segments)[0],.125)

    def test_actual_forest_native_witness_discriminates_all_six(self):
        witness=qa.read(qa.WITNESS/'forest_result.local.json')
        self.assertEqual(witness['status'],'Passed');self.assertEqual(witness['convention'],'column')
        self.assertEqual(len(witness['comparisons']),6)
        for row in witness['comparisons']:
            self.assertTrue(row['correct_candidate_passed']);self.assertTrue(row['wrong_candidate_rejected'])
            self.assertEqual(row['convention'],'column')
        self.assertEqual(set.intersection(*(set(row['scale_modes_matching']) for row in witness['comparisons'])),{'unscaled'})
        exit_record=qa.read(qa.WITNESS/'exit.local.json')
        self.assertEqual(exit_record['ExitCode'],0)

    def test_exact_contract_binding_rejects_stale_package_and_manifest(self):
        with tempfile.TemporaryDirectory() as td:
            package=Path(td)/'candidate.zip';package.write_bytes(b'bounded-test-payload')
            manifest=Path(td)/'manifest.json';manifest.write_text(json.dumps({'package_sha256':qa.sha(package)}))
            contract={'source_package_sha256':qa.sha(package),'source_package_manifest_sha256':qa.sha(manifest)}
            self.assertEqual(qa.verify_contract_binding(package,contract),qa.sha(package))
            stale=dict(contract,source_package_sha256='0'*64)
            with self.assertRaisesRegex(ValueError,'exact package SHA-256'):qa.verify_contract_binding(package,stale)
            manifest.write_text(manifest.read_text()+' ')
            with self.assertRaisesRegex(ValueError,'exact package manifest SHA-256'):qa.verify_contract_binding(package,contract)

if __name__=='__main__':unittest.main()
