"""Finite semantic ownership, branch and actual-controller regression tests."""
import copy
import io
import json
from pathlib import Path
import sys
import tempfile
import unittest
import zipfile

import numpy as np

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'tools'))
from p40_surfaces import (SurfaceRegistry, review_activation, activation_policy,
                          CONTROLLER_MEMBER, REVIEWED_CONTROLLER_SHA256)
from nsjt_paths import data_root

Q=np.array([[[0.,0.,0.],[2.,0.,0.],[0.,2.,0.]]])
ACTIVE={'collisionType':'Visible Mesh Final','isRenderEnabled':False}
EVIDENCE={'reviewed':True,'basis':'reviewed finite source facet function',
          'reference':'bounded source geometry/collision evidence'}


def registry():return SurfaceRegistry(activation_review={'reviewed':True,'controller_sha256':'test-only'})


class SurfaceTests(unittest.TestCase):
    def test_existing_finite_contract_hash_is_stable(self):
        r=registry();r.register('source',Q,branch_id='s',role='ground',record=ACTIVE,evidence=EVIDENCE,names=['a_ground_1.dae'])
        self.assertNotIn('unqualified_details',r.contract())
        self.assertEqual(r.contract()['contract_sha256'],'9b61b7bfb6e713a98c379464aee395854cca8a595b5fcbb2648236e51ee369f6')

    def test_unqualified_detail_retains_exact_payload_and_blocks_clearance(self):
        q=np.array([[[1.,2.,3.],[1.,2.,3.],[2.,3.,4.]]])
        r=registry();detail=r.register_unqualified_detail('source',q,branch_id='unresolved',facet_ids=[19],
            record=ACTIVE,provenance={'shape':'untouched.dae','nested':[1,2]},reason='Exact degenerate original detail')
        self.assertFalse(detail.soil);self.assertFalse(detail.physical_support)
        self.assertEqual(detail.facet_ids,(19,));self.assertEqual(detail.triangles.tobytes(),q.tobytes())
        self.assertEqual(r.contract()['source_facet_disposition']['unqualified_retained_facets'],1)
        self.assertEqual(r.contract()['source_facet_disposition']['clearance_gate'],'Blocked')
        self.assertFalse(r.sample([[1,2]],branch_ids=['unresolved'])['valid'][0])
        self.assertEqual(r.finite_support([[1,2,3]],branch_id='unresolved'),[[]])
        self.assertEqual(len(r.clearance_issues()),1)
        with self.assertRaises(ValueError):r.require_clearance_ready()
        with self.assertRaises(ValueError):r.select(branch_id='unresolved',purpose='clearance')
        with self.assertRaises(ValueError):detail.triangles.flags.writeable=True
        with self.assertRaises(TypeError):detail.provenance['nested'][0]=99

    def test_inactive_unqualified_detail_accounted_without_physical_authority(self):
        r=registry();r.register_unqualified_detail('source',np.zeros((1,3,3)),branch_id='inactive',facet_ids=[5],
            record={'collisionType':'None','isRenderEnabled':False},reason='Inactive authoring point')
        self.assertEqual(len(r.unqualified_details),1);self.assertEqual(r.clearance_issues(),[])
        self.assertTrue(r.require_clearance_ready());self.assertEqual(r.select(branch_id='inactive',purpose='clearance'),[])

    def test_unqualified_detail_cannot_hide_valid_or_duplicate_facet(self):
        r=registry()
        with self.assertRaises(ValueError):r.register_unqualified_detail('source',Q,branch_id='s',reason='Unsupported')
        q=np.zeros((1,3,3))
        for ids in ([1.5],[-1],[True]):
            with self.assertRaises(ValueError):r.register_unqualified_detail('source',q,branch_id='s',facet_ids=ids,reason='Invalid')
        r.register_unqualified_detail('source',q,branch_id='s',facet_ids=[7],reason='Degenerate')
        with self.assertRaises(ValueError):r.register('source',Q,branch_id='finite',facet_ids=[7])
        with self.assertRaises(ValueError):r.register_unqualified_detail('source',q,branch_id='other',facet_ids=[7],reason='Duplicate')

    def test_unqualified_detail_read_write_integrity(self):
        r=registry();r.register('source',Q,branch_id='soil',facet_ids=[0])
        r.register_unqualified_detail('source',np.array([[[0.,0.,-0.],[1.,0.,0.],[2.,0.,0.]]]),
            branch_id='unknown',facet_ids=[3],record={},provenance={'source':'original'},reason='Collinear original')
        with tempfile.TemporaryDirectory()as d:
            path=Path(d)/'registry';document=r.write(path);restored=SurfaceRegistry.read(path)
            self.assertEqual(document['contract_sha256'],restored.contract()['contract_sha256'])
            np.testing.assert_equal(next(iter(restored.unqualified_details.values())).triangles,
                                    next(iter(r.unqualified_details.values())).triangles)
            self.assertEqual(next(iter(restored.unqualified_details.values())).triangles.tobytes(),
                             next(iter(r.unqualified_details.values())).triangles.tobytes())
            with self.assertRaises(ValueError):restored.require_clearance_ready()
            file=path/'registry.json';data=json.loads(file.read_text())
            data['unqualified_details'][0]['source_facet_ids']=[4];file.write_text(json.dumps(data))
            with self.assertRaises(ValueError):SurfaceRegistry.read(path)

    def test_source_cache_quarantines_only_unreviewed_degenerate_remainder(self):
        out=io.BytesIO()
        with zipfile.ZipFile(out,'w')as z:z.writestr(CONTROLLER_MEMBER,b'return {}')
        with zipfile.ZipFile(io.BytesIO(out.getvalue()))as archive:
            q=np.concatenate([Q,np.zeros((1,3,3))])
            class Cache:
                scene={'source':{}}
                def get(self,consumer):return {'triangles':q,'record':ACTIVE,'shape':'untouched.dae','provenance':{'source':'immutable'}}
            cache=Cache();cache.archive=archive
            r=SurfaceRegistry.from_source_cache(cache)
            self.assertEqual(next(iter(r.surfaces.values())).facet_ids,(0,))
            self.assertEqual(next(iter(r.unqualified_details.values())).facet_ids,(1,))
            np.testing.assert_equal(next(iter(r.unqualified_details.values())).triangles,q[1:])
            with self.assertRaises(ValueError):SurfaceRegistry.from_source_cache(cache,[
                {'consumer':'source','facet_ids':[1],'branch_id':'ground','role':'ground',**EVIDENCE}])

    def test_provenance_indices_are_exact_nonnegative_integers(self):
        for ids in ([1.5],[-1],[True]):
            with self.assertRaises(ValueError):registry().register('source',Q,branch_id='s',facet_ids=ids)

    def test_bad_queries_reject_even_when_branch_missing(self):
        r=registry()
        with self.assertRaises(ValueError):r.sample([[np.nan,0]],branch_ids=['missing'])
        with self.assertRaises(ValueError):r.sample([[0,0]],branch_ids=[123])

    def test_role_evidence_is_defensively_immutable(self):
        r=registry();evidence={};s=r.register('source',Q,branch_id='s',role='ground',record=ACTIVE,evidence=evidence)
        evidence.update(EVIDENCE);self.assertFalse(s.physical_support)
        with self.assertRaises(TypeError):s.evidence['reviewed']=True
        with self.assertRaises(TypeError):s.activation['collision_enabled']=True

    def test_filename_and_groundtype_are_not_soil_evidence(self):
        r=registry();s=r.register('raised_ground_road_prop',Q,branch_id='prop',record={**ACTIVE,'groundType':'ASPHALT_OLD'},names=['xx_ground_road.dae'])
        self.assertIn('ground',s.hints)
        self.assertFalse(s.soil);self.assertTrue(s.clearance_obstacle)
        self.assertFalse(r.sample([[.2,.2]],branch_ids=['prop'])['valid'][0])
        with self.assertRaises(ValueError):
            r.register('other',Q,branch_id='s',role='ground',record=ACTIVE,
                       evidence={'reviewed':True,'basis':'filename','reference':'ground.dae'})

    def test_disabled_geometry_stays_reference_even_with_role_review(self):
        r=registry();s=r.register('disabled',Q,branch_id='reference',role='ground',
                                record={'isRenderEnabled':False,'collisionType':'None'},evidence=EVIDENCE)
        self.assertFalse(s.physical_support);self.assertTrue(s.contract()['inactive_reference_only'])
        self.assertEqual(r.finite_support([[.2,.2,0]],branch_id='reference'),[[]])

    def test_unreviewed_controller_and_omissions_do_not_enable_support(self):
        for r,record in [(SurfaceRegistry(),ACTIVE),(registry(),{'isRenderEnabled':True})]:
            s=r.register('source',Q,branch_id='ground',role='ground',record=record,evidence=EVIDENCE)
            self.assertFalse(s.physical_support)
            self.assertTrue(s.clearance_obstacle)

    def test_explicit_overlapping_height_branches(self):
        r=registry()
        for branch,z in [('lower',0),('upper',10)]:
            q=Q.copy();q[:,:,2]=z
            r.register(branch,q,branch_id=branch,role='ground',record=ACTIVE,evidence=EVIDENCE)
        got=r.sample([[.2,.2]]*3,branch_ids=['lower','upper','missing'])
        np.testing.assert_equal(got['z'][:2],[0,10]);self.assertFalse(got['valid'][2])
        self.assertEqual(r.finite_support([[.2,.2,0]],branch_id='upper'),[[]])
        self.assertEqual(len(r.finite_support([[.2,.2,10]],branch_id='upper')[0]),1)
        with self.assertRaises(ValueError):r.sample([[.2,.2]],branch_ids=None)

    def test_folded_branch_remains_ambiguous(self):
        r=registry()
        for consumer,z in [('one',0),('two',2)]:
            q=Q.copy();q[:,:,2]=z
            r.register(consumer,q,branch_id='badly-folded',role='ground',record=ACTIVE,evidence=EVIDENCE)
        got=r.sample([[.2,.2]],branch_ids=['badly-folded'])
        self.assertTrue(got['ambiguous'][0]);self.assertFalse(got['valid'][0])

    def test_raised_obstacle_does_not_override_lower_soil(self):
        r=registry();r.register('soil',Q,branch_id='ground',role='ground',record=ACTIVE,evidence=EVIDENCE)
        raised=Q.copy();raised[:,:,2]=3
        r.register('raised',raised,branch_id='ground',role='obstacle',record=ACTIVE,evidence=EVIDENCE)
        self.assertEqual(r.sample([[.2,.2]],branch_ids=['ground'])['z'][0],0)
        self.assertEqual(len(r.select(branch_id='ground',purpose='clearance')),1)

    def test_finite_support_not_infinite_plane_or_projection(self):
        r=registry();r.register('soil',Q,branch_id='s',role='ground',record=ACTIVE,evidence=EVIDENCE)
        got=r.finite_support([[.2,.2,0],[.2,.2,2],[3,3,0]],branch_id='s')
        self.assertTrue(got[0]);self.assertFalse(got[1]);self.assertFalse(got[2])
        # Two independent edge bands must not inflate a metric corner budget.
        self.assertFalse(r.finite_support([[-.9e-7,-.9e-7,0]],branch_id='s')[0])

    def test_vertical_cliff_is_not_scalar_soil(self):
        r=registry();q=np.array([[[0.,0.,0.],[0.,2.,0.],[0.,0.,3.]]])
        r.register('wall',q,branch_id='cliff',role='cliff',record=ACTIVE,evidence=EVIDENCE)
        self.assertFalse(r.sample([[0,.2]],branch_ids=['cliff'])['valid'][0])
        self.assertEqual(len(r.select(branch_id='cliff',purpose='clearance')),1)

    def test_contract_exact_roundtrip_and_tamper(self):
        r=registry();r.register('source',Q,branch_id='s',role='ground',record=ACTIVE,evidence=EVIDENCE,names=['a_ground_1.dae'])
        with tempfile.TemporaryDirectory()as d:
            path=Path(d)/'contract';before=r.write(path);after=SurfaceRegistry.read(path)
            self.assertEqual(before['contract_sha256'],after.contract()['contract_sha256'])
            np.testing.assert_equal(next(iter(after.surfaces.values())).triangles,Q)
            file=path/'registry.json';data=json.loads(file.read_text());data['surfaces'][0]['role']='obstacle';file.write_text(json.dumps(data))
            with self.assertRaises(ValueError):SurfaceRegistry.read(path)

    def test_unknown_controller_and_extra_lua_fail_closed(self):
        for members in [{CONTROLLER_MEMBER:b'return {}'},
                        {CONTROLLER_MEMBER:b'return {}','levels/not_so_japan_toge/extra.lua':b''}]:
            out=io.BytesIO()
            with zipfile.ZipFile(out,'w')as z:
                for n,b in members.items():z.writestr(n,b)
            with zipfile.ZipFile(io.BytesIO(out.getvalue()))as z:self.assertFalse(review_activation(z)['reviewed'])

    def test_all_detail_candidates_are_not_native_contact_acceptance(self):
        r=registry();s=r.register('source',Q,branch_id='s',role='ground',record=ACTIVE,evidence=EVIDENCE)
        self.assertTrue(s.physical_support)
        self.assertEqual(s.geometry_scope,'conservative_all_declared_details')
        self.assertFalse(s.contract()['native_contact_qualified'])


@unittest.skipUnless((data_root()/'p35r/integrated01/not_so_japan_toge.zip').exists(),
                     'Private immutable source-equivalent fixture not supplied')
class ActualSourceTests(unittest.TestCase):
    def test_actual_root_consumer_retains_all_eleven_unresolved_facets(self):
        from p40r2_scenery import SourceCache
        cache=SourceCache();consumer='p24_akina_63fe8432fdcb646ef991'
        try:
            source=cache.get(consumer);original=source['triangles'].copy()
            r=SurfaceRegistry.from_source_cache(cache,consumers=[consumer])
            self.assertEqual(sum(len(s.facet_ids)for s in r.unqualified_details.values()),11)
            ids=[i for s in r.surfaces.values()for i in s.facet_ids]+[i for s in r.unqualified_details.values()for i in s.facet_ids]
            self.assertEqual(sorted(ids),list(range(len(original))))
            for detail in r.unqualified_details.values():
                np.testing.assert_equal(detail.triangles,original[list(detail.facet_ids)])
            with self.assertRaises(ValueError):r.require_clearance_ready()
            np.testing.assert_equal(source['triangles'],original)
        finally:cache.close()

    def test_exact_reviewed_controller_and_actual_disabled_source(self):
        from p40r2_scenery import SourceCache
        cache=SourceCache()
        try:
            review=review_activation(cache.archive)
            self.assertTrue(review['reviewed'])
            self.assertEqual(review['controller_sha256'],REVIEWED_CONTROLLER_SHA256)
            consumer='p24_akina_4456273f90279ab7030c'
            source=cache.get(consumer);original=source['triangles'].copy()
            r=SurfaceRegistry.from_source_cache(cache,consumers=[consumer])
            patch=next(iter(r.surfaces.values()))
            self.assertEqual(len(patch.triangles),11141)
            self.assertFalse(patch.physical_support)
            self.assertTrue(patch.contract()['inactive_reference_only'])
            np.testing.assert_equal(source['triangles'],original)
        finally:cache.close()

    def test_actual_roadside_multiple_material_parts_not_filename_soil(self):
        from p40r2_scenery import SourceCache
        cache=SourceCache()
        try:
            consumer='p24_akina_c8d2f238ef8527474d13'
            source=cache.get(consumer)
            self.assertEqual([x['count']for x in source['metadata']['geometry_parts']],[48,144])
            r=SurfaceRegistry.from_source_cache(cache,consumers=[consumer])
            patch=next(iter(r.surfaces.values()))
            self.assertTrue(patch.clearance_obstacle);self.assertFalse(patch.soil)
            self.assertEqual(len(patch.triangles),192)
            # Actual upward geometry/roadlike names still do not assign soil.
            centroid=source['triangles'][0].mean(0)
            self.assertFalse(r.sample([centroid[:2]],branch_ids=[patch.branch_id])['valid'][0])
        finally:cache.close()


if __name__=='__main__':unittest.main()
