import copy
from collections import Counter
import json
from pathlib import Path
import sys
import unittest
import xml.etree.ElementTree as ET
import numpy as np

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'tools'))
import p30_backend as b
from p1_geometry import parse_dae


def straight():
    return [dict(position=[x,0,20],tangent=[1,0,0],normal=[0,0,1],width=8)
            for x in range(0,41,2)]


class ConnectorBackendTests(unittest.TestCase):
    def test_crowned_seam_breakpoints_survive_exactly(self):
        f=straight()
        f[0]['cross_section']=[[0,4,20],[0,1,20.08],[0,0,20.1],[0,-4,20]]
        f[-1]['cross_section']=[[40,4,20],[40,-1,20.03],[40,-4,20]]
        r=b.generate_connection(f,{},'crown')
        for field,source in [('first_cross_section_world',f[0]['cross_section']),
                             ('last_cross_section_world',f[-1]['cross_section'])]:
            output=np.array(r['report'][field])
            for point in source:
                self.assertLess(np.min(np.linalg.norm(output-point,axis=1)),1e-12)
        self.assertGreater(len(r['report']['lateral_breakpoints']),4)

    def test_deck_closed_oriented_manifold_with_positive_top_faces(self):
        r=b.generate_connection(straight(),{},'closed')
        v=r['geometry']['deck_vertices_world'];t=r['geometry']['deck_triangles']
        directed=Counter((int(face[i]),int(face[(i+1)%3])) for face in t for i in range(3))
        for a,c in directed:
            self.assertEqual(directed[(a,c)],1)
            self.assertEqual(directed[(c,a)],1)
        top=t[:r['report']['top_triangles']]
        self.assertTrue(np.all(np.cross(v[top[:,1]]-v[top[:,0]],v[top[:,2]]-v[top[:,0]])[:,2]>0))

    def test_generated_dae_parses_and_preserves_world_vertices(self):
        r=b.generate_connection(straight(),{},'parsed')
        d=r['files'][b.BASE+'parsed/deck.dae']
        self.assertIn(b'<COLLADA xmlns="http://www.collada.org/2005/11/COLLADASchema"',d)
        self.assertNotIn(b'ns0:',d)
        parsed=parse_dae(d)
        self.assertEqual(parsed['errors'],[]);self.assertEqual(parsed['unsupported'],[])
        q='{'+b.NS+'}'
        root=ET.fromstring(d)
        arr=root.find('.//'+q+'float_array').text
        positions=np.array(list(map(float,arr.split()))).reshape(-1,3)
        np.testing.assert_allclose(positions+np.array(r['report']['position_origin_m']),
                                   r['geometry']['deck_vertices_world'],atol=1e-12)
        ids=[e.attrib['id'] for e in root.iter() if 'id' in e.attrib]
        self.assertEqual(len(ids),len(set(ids)))
        for e in root.iter():
            for key in ('source','url','target'):
                val=e.get(key,'')
                if val.startswith('#'):self.assertIn(val[1:],ids)

    def test_eight_meshroad_values_unit_normals_and_no_active_meshroad(self):
        r=b.generate_connection(straight(),{},'semantics')
        self.assertTrue(all(len(n)==8 for n in r['meshroad_alternative']['nodes']))
        for n in r['meshroad_alternative']['nodes']:
            self.assertEqual(n[3:5],[8,.35]);self.assertAlmostEqual(np.linalg.norm(n[5:]),1)
        self.assertTrue(all(s['class']=='TSStatic' for s in r['scene_records']))

    def test_no_floor_can_mask_deck_contact(self):
        r=b.generate_connection(straight(),{'corridor_base_z_m':0},'support')
        deck,earth=r['scene_records']
        self.assertEqual(deck['collisionType'],'Visible Mesh Final')
        self.assertEqual(earth['collisionType'],'None')
        self.assertTrue(earth['isRenderEnabled'])
        self.assertFalse(earth.get('hidden',False))
        self.assertLess(r['geometry']['earth_vertices_world'][:,2].max(),20)

    def test_deterministic_files_and_scene_and_no_original_runtime_dependency(self):
        a=b.generate_connection(straight(),{},'repeat');c=b.generate_connection(straight(),{},'repeat')
        self.assertEqual(a['files'],c['files']);self.assertEqual(a['scene_records'],c['scene_records'])
        mats=json.loads(a['files'][b.BASE+'main.materials.json'])
        self.assertEqual(mats['NSJT_P30_ASPHALT_V1']['groundType'],'ASPHALT_OLD')
        for key,definition in mats.items():self.assertEqual(key,definition['mapTo'])
        self.assertNotIn(b'gameproject_',b''.join(a['files'].values()))
        self.assertTrue(all(p.startswith(b.BASE) for p in a['files']))

    def test_rejects_nan_reversed_sections_and_coincident_frames(self):
        bad=straight();bad[2]['position'][0]=float('nan')
        with self.assertRaises(ValueError):b.generate_connection(bad,{},'bad')
        bad=straight();bad[0]['cross_section']=[[0,-4,20],[0,4,20]]
        with self.assertRaisesRegex(ValueError,'reversed'):b.generate_connection(bad,{},'bad')
        bad=straight();bad[1]=copy.deepcopy(bad[0])
        with self.assertRaisesRegex(ValueError,'Duplicate'):b.generate_connection(bad,{},'bad')

    def test_rejects_normal_flip_and_negative_depth(self):
        bad=straight();bad[3]['normal']=[0,0,-1]
        with self.assertRaises(ValueError):b.generate_connection(bad,{},'bad')
        with self.assertRaises(ValueError):b.generate_connection(straight(),{'deck_depth_m':-1},'bad')

    def test_banked_tilted_deck_keeps_exact_edges(self):
        f=straight();angle=.07
        for row in f:row['normal']=[0,np.sin(angle),np.cos(angle)]
        r=b.generate_connection(f,{},'banked')
        first=np.asarray(r['report']['first_cross_section_world'])
        self.assertAlmostEqual(np.linalg.norm(first[-1]-first[0]),8)
        self.assertAlmostEqual(first[0,2]-first[-1,2],-8*np.sin(angle))

    def test_declared_lateral_coordinates_prevent_crown_fraction_explosion(self):
        frames=straight()
        for i,f in enumerate(frames):
            x=f['position'][0]
            f['cross_section']=[[x,4,20],[x,1,20+.1*i/len(frames)],[x,-4,20]]
            f['cross_section_fractions']=[0,.375,1]
        r=b.generate_connection(frames,{},'fixed_parameters')
        self.assertEqual(r['report']['lateral_breakpoints'],[0,.375,1])
        frames[0]['cross_section_fractions']=[0,.375,.375]
        with self.assertRaises(ValueError):b.generate_connection(frames,{},'invalid')

    def test_design_landform_reaches_datum_with_selected_side_slope(self):
        r=b.generate_connection(straight(),{'corridor_base_z_m':0,'embankment_slope_hv':2},'landform')
        v=r['geometry']['earth_vertices_world']
        edge,shoulder,toe=v[:3]
        self.assertEqual(toe[2],0)
        self.assertAlmostEqual(np.linalg.norm((toe-shoulder)[:2])/(shoulder[2]-toe[2]),2)
        self.assertGreater(np.linalg.norm((toe-shoulder)[:2]),30)
        with self.assertRaises(ValueError):b.generate_connection(straight(),{'corridor_base_z_m':30},'invalid')

    def test_viaduct_is_explicit_visible_structure_and_narrower_than_landform(self):
        f=[dict(position=[x,0,200],tangent=[1,0,0],normal=[0,0,1],width=8) for x in range(0,201,2)]
        a=b.generate_connection(f,{'corridor_base_z_m':0},'land')
        v=b.generate_connection(f,{'support_mode':'technical_viaduct','corridor_base_z_m':0},'bridge')
        support=v['geometry']['earth_vertices_world']
        self.assertLess(np.ptp(support[:,1]),np.ptp(a['geometry']['earth_vertices_world'][:,1]))
        self.assertEqual(support[:,2].min(),0)
        self.assertEqual(v['scene_records'][1]['collisionType'],'None')
        self.assertTrue(v['scene_records'][1]['isRenderEnabled'])
        self.assertEqual(len(v['report']['piers']),4)
        self.assertGreaterEqual(min(p['station_m'] for p in v['report']['piers']),10)
        np.testing.assert_array_equal(v['geometry']['deck_vertices_world'],a['geometry']['deck_vertices_world'])
        self.assertEqual(v['files'],b.generate_connection(f,{'support_mode':'technical_viaduct','corridor_base_z_m':0},'bridge')['files'])

    def test_viaduct_rejects_support_above_road_and_too_short_span(self):
        with self.assertRaises(ValueError):b.generate_connection(straight(),{'support_mode':'technical_viaduct','corridor_base_z_m':100},'bad')
        with self.assertRaises(ValueError):b.generate_connection(straight(),{'support_mode':'technical_viaduct','support_end_setback_m':30},'bad')

    def test_explicit_pier_foundation_moves_only_generated_support(self):
        p={'support_mode':'technical_viaduct','pier_foundations':[{'station_m':10,'base_z_m':5,'provenance':'Measured test fixture plane'}]}
        r=b.generate_connection(straight(),p,'foundation')
        self.assertEqual(r['report']['piers'][0]['base_z_m'],5)
        self.assertAlmostEqual(r['report']['piers'][0]['design_height_m'],20-.35-1.25-.02-5)
        self.assertEqual(r['files'][b.BASE+'foundation/deck.dae'],b.generate_connection(straight(),{'support_mode':'technical_viaduct'},'foundation')['files'][b.BASE+'foundation/deck.dae'])
        p['pier_foundations'][0]['station_m']=11
        with self.assertRaisesRegex(ValueError,'Unused'):b.generate_connection(straight(),p,'foundation')


if __name__=='__main__':unittest.main()
