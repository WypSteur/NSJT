import json
import unittest
from pathlib import Path
import sys
import numpy as np
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'tools'))
from p32_routes import *


def payload(nodes,ways):
    return {'elements':[{'type':'node','id':i,'lon':x,'lat':y} for i,x,y in nodes]+[
        {'type':'way','id':i,'nodes':refs,'tags':tags} for i,refs,tags in ways]}


class GraphTests(unittest.TestCase):
    def test_topology_does_not_join_geometric_overpass(self):
        g=build_graph(payload([(1,139,36),(2,139.002,36),(3,139.001,35.999),(4,139.001,36.001)],
            [(10,[1,2],{'highway':'secondary','bridge':'yes','layer':'1'}),(20,[3,4],{'highway':'secondary'})]))
        with self.assertRaisesRegex(ValueError,'No connected'):shortest_route(g,1,4)
        e=g[1][2]['way/10/segment/0/1'];self.assertEqual(e['layer'],'1');self.assertEqual(e['bridge'],'yes')
    def test_oneway_reverse_and_access_override(self):
        g=build_graph(payload([(1,139,36),(2,139.001,36),(3,139.002,36)],
            [(10,[1,2],{'highway':'tertiary','oneway':'-1','access':'no','motorcar':'yes'}),
             (20,[2,3],{'highway':'secondary','access':'private'})]))
        self.assertTrue(g.has_edge(2,1));self.assertFalse(g.has_edge(1,2));self.assertNotIn(3,g)
    def test_conditional_access_explicitly_rejected(self):
        self.assertFalse(access_allowed({'highway':'secondary','access:conditional':'no @ (winter)'}))
    def test_missing_nodes_reject_incomplete_graph(self):
        with self.assertRaisesRegex(ValueError,'Missing referenced'):build_graph(payload([(1,139,36)],[(10,[1,2],{'highway':'secondary'})]))
    def test_roundabout_is_directed(self):
        g=build_graph(payload([(1,139,36),(2,139.001,36)],[(10,[1,2],{'highway':'tertiary','junction':'roundabout'})]))
        self.assertTrue(g.has_edge(1,2));self.assertFalse(g.has_edge(2,1))
    def test_material_diversity_rejects_cosmetic_single_path(self):
        g=build_graph(payload([(1,139,36),(2,139.001,36),(3,139.002,36)],[(10,[1,2,3],{'highway':'tertiary'})]))
        with self.assertRaisesRegex(ValueError,'materially distinct'):discover(g,1,3)
    def test_nearest_anchor_limit(self):
        g=build_graph(payload([(1,139,36),(2,139.001,36)],[(10,[1,2],{'highway':'tertiary'})]))
        with self.assertRaisesRegex(ValueError,'farther'):nearest_node(g,[140,35],100)
    def test_unknown_dem_not_zero(self):
        m=geometric_metrics([[0,0],[10,0],[20,0]],[None,100,101]);self.assertIsNone(m['ascent_m']);self.assertAlmostEqual(m['elevation_coverage_fraction'],2/3)
    def test_reference_direction_preserved(self):
        g=build_graph(payload([(1,139,36),(2,139.001,36),(3,139.002,36)],[(10,[1,2,3],{'highway':'tertiary'})]))
        path,edges=shortest_route(g,3,1);self.assertEqual(path,[3,2,1]);self.assertEqual([e['direction'] for e in edges],[-1,-1])
    def test_compression_changes_generated_only_and_rejects_grade(self):
        p=np.array([[0.,0.],[100,0],[200,0]]);copy=p.copy()
        c=compress_generated(p,[100,100,100],668.01685,469.9985,.5)
        np.testing.assert_array_equal(p,copy);self.assertEqual(c['generated_xyz_m'][0][2],668.01685);self.assertEqual(c['generated_xyz_m'][-1][2],469.9985)
        self.assertIn('sampled_grade',c['violations']);self.assertTrue(c['source_stage_z_unchanged'])
    def test_compression_missing_dem_rejected(self):
        with self.assertRaisesRegex(ValueError,'Complete DEM'):compress_generated([[0,0],[100,0],[200,0]],[0,np.nan,0],0,0,.5)
    def test_compression_compass_and_curvature(self):
        p=[[0,0],[100,0],[100,100]];c=compress_generated(p,[0,0,0],0,0,.1)
        q=np.array(c['generated_xyz_m']);self.assertGreater(q[-1,0],q[0,0]);self.assertGreater(q[-1,1],q[0,1]);self.assertIn('sampled_horizontal_curvature',c['violations'])
    def test_deterministic_graph_routes(self):
        p=payload([(1,139,36),(2,139.001,36),(3,139.002,36)],[(10,[1,2,3],{'highway':'tertiary'})]);g=build_graph(p)
        self.assertEqual(canonical(shortest_route(g,1,3)),canonical(shortest_route(build_graph(p),1,3)))

if __name__=='__main__':unittest.main()
