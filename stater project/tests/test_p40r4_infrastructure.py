"""Actual geometry fixtures and retained source witnesses; no native claims."""
from pathlib import Path
import sys
import unittest
import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1]/'tools'))
from p40r4_infrastructure import (qualify_solid, finite_height_overlap,
    foundation_soil_joint, local_foundation_sheet_joint, road_prism_conflicts,
    classify_open_contact, retained_road_index, SourceCache, TerrainIndex, DATA, load)


def l_barrier():
    p = np.array([[0,0],[3,0],[3,1],[1,1],[1,3],[0,3]],float)
    lower = np.column_stack((p,np.zeros(len(p))))
    upper = np.column_stack((p,np.full(len(p),2.)))
    cells = np.array([[0,1,3],[1,2,3],[0,3,5],[3,4,5]])
    faces = [lower[cells[:,::-1]],upper[cells]]
    side = []
    for i in range(len(p)):
        j=(i+1)%len(p)
        side.extend([[lower[i],lower[j],upper[j]],[lower[i],upper[j],upper[i]]])
    return np.concatenate([*faces,np.asarray(side)])


def soil(z=.25):
    p = np.array([[-.5,-.5,z],[3.5,-.5,z],[3.5,3.5,z],[-.5,3.5,z]])
    return p[[[0,1,2],[0,2,3]]]


def far_road():
    a=np.array([[[20,20,0],[21,20,0],[20,21,0]]],float)
    return TerrainIndex(a.reshape(-1,3),[[0,1,2]])


class FiniteInfrastructureTests(unittest.TestCase):
    def test_nonconvex_shell_actual_topology_not_convex_hull(self):
        q=qualify_solid(l_barrier())
        self.assertTrue(q['qualified']);self.assertFalse(q['convex_hull_used'])
        self.assertAlmostEqual(q['signed_volume_m3'],10.)
        self.assertEqual(q['self_intersections'],[])

    def test_missing_face_is_not_solid(self):
        q=qualify_solid(l_barrier()[:-1]);self.assertFalse(q['qualified'])
        self.assertFalse(q['closed_edge_incidence'])

    def test_reverse_one_face_rejects_orientation(self):
        t=l_barrier();t[0]=t[0,::-1]
        q=qualify_solid(t);self.assertFalse(q['qualified'])
        self.assertFalse(q['consistent_edge_orientation'])

    def test_consistent_inward_shell_retains_explicit_orientation(self):
        q=qualify_solid(l_barrier()[:,::-1])
        self.assertTrue(q['qualified']);self.assertEqual(q['outward_orientation_sign'],-1)

    def test_duplicate_faces_and_crossing_shells_rejected(self):
        t=l_barrier();q=qualify_solid(np.concatenate([t,t+np.array([.5,.5,.5])]))
        self.assertFalse(q['qualified']);self.assertGreater(len(q['self_intersections']),0)
        self.assertFalse(qualify_solid(np.concatenate([t,t[:1]]))['qualified'])

    def test_foundation_soil_positive_is_finite_and_road_clear(self):
        t=l_barrier();q=qualify_solid(t)
        r=foundation_soil_joint(t,soil(),q,far_road(),{'role':'vertical_barrier'})
        self.assertTrue(r['qualified']);self.assertAlmostEqual(r['minimum_exposed_cap_clearance_m'],1.75)
        local=local_foundation_sheet_joint(t,soil(),q,far_road(),{'role':'vertical_barrier'})
        self.assertTrue(local['qualified']);self.assertEqual(local['proof_kind'],'Finite oriented surface patch; NO global solid containment')
        self.assertAlmostEqual(local['affected_projected_area_m2'],5.)

    def test_no_role_or_access_evidence_never_vacuously_passes(self):
        t=l_barrier();q=qualify_solid(t)
        self.assertFalse(foundation_soil_joint(t,soil(),q,far_road())['qualified'])
        self.assertFalse(local_foundation_sheet_joint(t,soil(),q,None,{'role':'vertical_barrier'})['qualified'])
        notch=np.array([[[1.1,1.1,.2],[2.5,1.1,.2],[1.1,2.5,.2]]])
        self.assertFalse(local_foundation_sheet_joint(t,notch,q,far_road(),{'role':'vertical_barrier'})['qualified'])

    def test_top_cap_loss_or_road_obstruction_is_not_foundation(self):
        t=l_barrier();q=qualify_solid(t)
        self.assertFalse(local_foundation_sheet_joint(t,soil(2.1),q,far_road(),{'role':'vertical_barrier'})['qualified'])
        road=TerrainIndex(soil(0).reshape(-1,3),[[0,1,2],[3,4,5]])
        r=local_foundation_sheet_joint(t,soil(),q,road,{'role':'vertical_barrier'})
        self.assertFalse(r['qualified']);self.assertGreater(len(r['road_prism_conflicts']),0)

    def test_interior_road_prism_hit_without_vertex_hit(self):
        a=np.array([[[-4,-4,1],[4,-4,1],[0,4,1]]],float)
        b=np.array([[[-.1,-.1,0],[.1,-.1,0],[0,.1,0]]],float)
        idx=TerrainIndex(b.reshape(-1,3),[[0,1,2]])
        self.assertEqual(len(road_prism_conflicts(a,idx)),1)
        self.assertEqual(road_prism_conflicts(a-np.array([0,0,2]),idx),[])

    def test_open_duplicate_and_transverse_support_require_correction(self):
        a=np.array([[0,0,0],[2,0,0],[0,2,0]],float)
        r=classify_open_contact(a,a);self.assertFalse(r['qualified']);self.assertIn('Duplicated',r['disposition'])
        b=a.copy();b[:,2]=[-.2,.2,.2]
        r=classify_open_contact(a,b);self.assertFalse(r['qualified']);self.assertIn('changes sides',r['disposition'])
        self.assertLess(r['finite_projected_overlap']['minimum_first_minus_second_m'],0)
        self.assertGreater(r['finite_projected_overlap']['maximum_first_minus_second_m'],0)

    def test_nonfinite_and_misbound_report_rejected(self):
        t=l_barrier();q=qualify_solid(t)
        with self.assertRaises(ValueError):qualify_solid(t*np.nan)
        with self.assertRaises(ValueError):qualify_solid(t,tolerance=np.nan)
        with self.assertRaises(ValueError):local_foundation_sheet_joint(t+1,soil(),q,far_road(),{'role':'vertical_barrier'})
        with self.assertRaises(ValueError):classify_open_contact(t[0],t[1],tolerance=float('inf'))

    def test_remote_self_contact_is_not_waived_inside_local_patch(self):
        t=l_barrier();q=qualify_solid(t)
        # Explicit independent self-contact witness is an additional rejection,
        # never an artificial way to make an otherwise invalid solid pass.
        q['qualified']=False;q['self_intersections']=[{'faces':[0,1],
            'witnesses':[[.5,.5,0],[.5,.5,2]]}]
        r=local_foundation_sheet_joint(t,soil(),q,far_road(),{'role':'vertical_barrier'})
        self.assertFalse(r['qualified']);self.assertEqual(len(r['self_contact_projections_in_affected_patch']),1)


class RetainedInfrastructureTests(unittest.TestCase):
    def test_actual_nonconvex_components_are_not_global_solids(self):
        root=DATA/'p40r3/source_floor_components01'
        self.assertTrue(root.exists(),'Actual source fixture unavailable; do not silently skip')
        for component,expected in [(13100,10),(13160,12)]:
            with self.subTest(component=component):
                tri=np.load(root/f'component_{component}.npz')['triangles']
                q=qualify_solid(tri)
                self.assertTrue(q['closed_edge_incidence']);self.assertTrue(q['consistent_edge_orientation'])
                self.assertFalse(q['qualified']);self.assertEqual(len(q['self_intersections']),expected)
                self.assertFalse(q['convex_hull_used'])

    def test_actual_cap_base_patches_replay_against_real_road_surfaces(self):
        c=load(DATA/'p40r4/infrastructure02/components.json')
        cache=SourceCache()
        try:
            road,manifest=retained_road_index(cache)
            self.assertEqual(manifest['actual_road_triangles'],124895)
            a=np.load(DATA/'p40r3/source_collision_owner01/geometry.npz')
            for r in c:
                if r['consumer']=='p24_akina_2ad2b3a425b128266a0d':
                    node=cache.get(r['consumer'])['triangles'][r['source_facets']]
                    terrain=a['vertices'][a['triangles'][r['generated_faces']]]
                    q=qualify_solid(node)
                    result=local_foundation_sheet_joint(node,terrain,q,road,{'role':'vertical_barrier'})
                    self.assertTrue(result['qualified'],result)
                    self.assertEqual(result['road_prism_conflicts'],[])
                    self.assertFalse(result['global_source_solid_qualified'])
                    self.assertGreater(result['minimum_exposed_cap_clearance_m'],1.)
        finally:cache.close()

    def test_retained_all_pair_dispositions_and_clearly_bounded_foundations(self):
        root=DATA/'p40r4/infrastructure02'
        report=load(root/'review.json');components=load(root/'components.json');contacts=load(root/'contacts.json')
        self.assertEqual(report['source_contacts_accounted'],1568)
        self.assertEqual(len(contacts),1568)
        self.assertEqual(report['qualified_contact_pairs'],824)
        self.assertEqual(sum(not r['qualified'] for r in contacts),744)
        for c in components:
            if c['physical_disposition']['qualified']:
                r=c['physical_disposition'];self.assertFalse(c['topology']['qualified'])
                self.assertEqual(r['self_contact_projections_in_affected_patch'],[])
                self.assertEqual(r['local_overlapping_caps'],[])
                self.assertEqual(r['road_prism_conflicts'],[])
                self.assertGreater(r['minimum_exposed_cap_clearance_m'],1.)
                self.assertFalse(r['global_source_solid_qualified'])
        self.assertEqual(report['readiness'],'Blocked')
        self.assertEqual(report['source_baseline_sha256'],report['source_baseline_current_sha256'])


if __name__=='__main__':unittest.main()
