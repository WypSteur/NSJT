import sys,unittest
from pathlib import Path
import numpy as np
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'tools'))
from p40r5_composition import merge

def fixture():
    return {'vertices':np.array([[0,0,0],[1,0,0],[0,1,0],[1,1,0]],float),
        'triangles':np.array([[0,1,2],[1,3,2]]),'owners':np.array([2,2]),'roles':np.zeros(2,int),
        'parent_triangle':np.arange(2),'collision_enabled':np.array([True,False])}

class BranchComposition(unittest.TestCase):
    def test_vertex_change_keeps_all_affected_retained_facets_and_flags(self):
        b=fixture();x={k:v.copy()for k,v in b.items()};x['vertices'][1,2]=.1
        out,r=merge(b,[('fit',x)])
        self.assertEqual(out['vertices'][1,2],.1);self.assertTrue(np.array_equal(out['collision_enabled'],b['collision_enabled']))
        self.assertTrue(np.array_equal(b['vertices'][:,2],np.zeros(4)))
    def test_conflicting_vertex_changes_reject(self):
        b=fixture();x={k:v.copy()for k,v in b.items()};y={k:v.copy()for k,v in b.items()}
        x['vertices'][1,2]=.1;y['vertices'][1,2]=.2
        with self.assertRaises(ValueError):merge(b,[('x',x),('y',y)])
    def test_field_only_collision_change_cannot_disappear(self):
        b=fixture();x={k:v.copy()for k,v in b.items()};x['collision_enabled'][0]=False
        with self.assertRaisesRegex(ValueError,'collision_enabled'):merge(b,[('x',x)])
    def test_shared_facet_removal_needs_exact_explicit_supersession(self):
        b=fixture();x={k:(v[:1].copy()if k!='vertices'else v.copy())for k,v in b.items()}
        with self.assertRaisesRegex(ValueError,'Overlapping'):merge(b,[('x',x),('y',x)])
        out,r=merge(b,[('x',x),('y',x)],superseded_deletions={'y':{1}})
        self.assertEqual(len(out['triangles']),1);self.assertEqual(r['branches'][1]['explicit_superseded_deletions'],[1])
    def test_independent_new_owner_namespaces_do_not_collide(self):
        b=fixture();branches=[]
        for label,point in [('x',[1,0,1]),('y',[0,1,1])]:
            x={k:v.copy()for k,v in b.items()};x['vertices']=np.r_[x['vertices'],[point]]
            x['triangles']=np.r_[x['triangles'],[[0,1,4]]]
            for key,extra in [('owners',3),('roles',5),('parent_triangle',-1),('collision_enabled',True)]:x[key]=np.r_[x[key],extra]
            branches.append((label,x))
        out,r=merge(b,branches);self.assertEqual(out['owners'][-2:].tolist(),[3,4]);self.assertEqual(len(out['vertices']),6)

if __name__=='__main__':unittest.main()
