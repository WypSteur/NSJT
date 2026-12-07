"""Actual generated DAE partition and precision contracts, no native assertions."""
from pathlib import Path
import copy
import json
import sys
import tempfile
import unittest
import hashlib
import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1]/'tools'))
from p40_export import ExportSession, SCHEMA, mesh_fingerprint, deterministic_origin, serialized_geometry
from p40_build import Compiler, terrain_dae
from p40r2_build import export_session
from p40_surfaces import SurfaceRegistry
from p40_interfaces import CommonBoundaryGraph


def contract(v, t, chunks=None, interfaces=None):
    fp = mesh_fingerprint(v, t)
    return {'schema': SCHEMA, 'geometry_fingerprint': fp,
            'vertex_ids': ['stable_%d'%i for i in range(len(v))],
            'qualified_soil': {'status': 'Passed', 'geometry_fingerprint': fp,
                               'evidence_sha256': 'fixture'},
            'face_collisionType': ['Visible Mesh Final']*len(t),
            'face_material_roles': ['soil']*len(t), 'material_bindings': {'soil': ['A', 'B']},
            'precision': {'required_models': ['serialized_float64', 'local_float32'],
                          'maximum_vertex_error_m': .001, 'maximum_shared_vertex_gap_m': 0.},
            'chunks': chunks or [{'id': 'one', 'origin': deterministic_origin(v).tolist(),
                                  'triangle_range': [0, len(t)]}],
            'interfaces': interfaces or []}


class SharedExport(unittest.TestCase):
    def setUp(self):
        self.v = np.array([[0,0,0],[1,0,0],[1,1,0],[0,1,0],[-1,1,0]], float)+[-7680.12345,2170.23456,675.34567]
        self.t = np.array([[0,1,2],[0,2,3],[0,3,4]])

    def test_partition_vertex_counts_do_not_change_shared_origin_or_exported_seam(self):
        c = contract(self.v,self.t);s = ExportSession(self.v,self.t,c)
        raw_a,oa=s.partition('a',self.t[:1],'A','Visible Mesh Final','one')
        raw_b,ob=s.partition('b',self.t[1:],'B','Visible Mesh Final','one')
        self.assertEqual(len(serialized_geometry(raw_a)[0]),3)
        self.assertEqual(len(serialized_geometry(raw_b)[0]),4)
        np.testing.assert_array_equal(oa,ob)
        r=s.verify();self.assertEqual(r['maximum_shared_vertex_gap_m']['local_float32'],0)
        self.assertIn('Unknown',r['native_precision_and_contact'])

    def test_shared_logical_chunks_have_actual_full_edge_contract(self):
        chunks=[{'id':'one','origin':self.v[0].tolist(),'triangle_range':[0,1]},
                {'id':'two','origin':self.v[0].tolist(),'triangle_range':[1,3]}]
        interfaces=[{'vertex_ids':['stable_0','stable_2'],'chunks':['one','two']}]
        s=ExportSession(self.v,self.t,contract(self.v,self.t,chunks,interfaces))
        s.partition('a',self.t[:1],'A','Visible Mesh Final','one')
        s.partition('b',self.t[1:],'B','Visible Mesh Final','two')
        self.assertEqual(s.verify()['actual_shared_edges'],1)
        with self.assertRaisesRegex(ValueError,'explicitly cover'):
            ExportSession(self.v,self.t,contract(self.v,self.t,chunks))

    def test_serialization_success_alone_does_not_pass_local_float32_collapse(self):
        v=np.array([[0,0,0],[1,0,0],[1+1e-8,1e-8,0]],float)
        t=np.array([[0,1,2]])
        # This is accepted by the real 1e-10 twice-area backend.
        raw,_=terrain_dae(v,t,'A','micro',origin=[0,0,0]);self.assertTrue(raw)
        # A long-axis near-coincident needle instead collapses in local float32.
        v=np.array([[0,0,0],[1,1,0],[1+1e-8,1,0]],float)
        raw,_=terrain_dae(v,t,'A','micro',origin=[0,0,0]);self.assertTrue(raw)
        c=contract(v,t);c['chunks'][0]['origin']=[0,0,0]
        with self.assertRaisesRegex(ValueError,'local_float32'):
            ExportSession(v,t,c).partition('micro',t,'A','Visible Mesh Final','one')

    def test_no_collision_or_substitute_material_cannot_pass_export(self):
        for material,collision in [('A','None'),('not_bound','Visible Mesh Final')]:
            s=ExportSession(self.v,self.t,contract(self.v,self.t))
            with self.assertRaises(ValueError):s.partition('a',self.t,material,collision,'one')

    def test_duplicate_missing_and_wrong_chunk_facets_rejected(self):
        s=ExportSession(self.v,self.t,contract(self.v,self.t))
        with self.assertRaises(ValueError):s.partition('a',[self.t[0],self.t[0]],'A','Visible Mesh Final','one')
        s.partition('a',self.t[:1],'A','Visible Mesh Final','one')
        with self.assertRaisesRegex(ValueError,'Incomplete'):s.verify()
        with self.assertRaises(ValueError):s.partition('b',self.t[:1],'A','Visible Mesh Final','one')

    def test_fractional_topology_and_substring_material_bindings_rejected(self):
        with self.assertRaisesRegex(ValueError,'Integer topology'):
            ExportSession(self.v,self.t.astype(float),contract(self.v,self.t))
        s=ExportSession(self.v,self.t,contract(self.v,self.t))
        with self.assertRaisesRegex(ValueError,'Integer topology'):
            s.partition('bad',[[0.1,1,2]],'A','Visible Mesh Final','one')
        c=contract(self.v,self.t);c['material_bindings']['soil']='A_LONG_MATERIAL'
        with self.assertRaises(ValueError):ExportSession(self.v,self.t,c)

    def test_contract_geometry_and_soil_qualification_cannot_be_substituted(self):
        c=contract(self.v,self.t);v=self.v.copy();v[0,2]+=.01
        with self.assertRaises(ValueError):ExportSession(v,self.t,c)
        c['qualified_soil']['status']='Unknown'
        with self.assertRaises(ValueError):ExportSession(self.v,self.t,c)
        c=contract(self.v,self.t);c['vertex_ids'][1]=c['vertex_ids'][0]
        with self.assertRaises(ValueError):ExportSession(self.v,self.t,c)

    def test_explicit_export_probe_does_not_fabricate_soil_acceptance(self):
        c=contract(self.v,self.t);c['qualified_soil']['status']='Unknown'
        with self.assertRaises(ValueError):ExportSession(self.v,self.t,c)
        c['qualification_mode']='export_probe'
        session=ExportSession(self.v,self.t,c)
        session.partition('probe',self.t,'A','Visible Mesh Final','one')
        report=session.verify()
        self.assertEqual(report['export_validity'],'Passed')
        self.assertEqual(report['soil_qualification']['status'],'Unknown')
        self.assertFalse(report['production_ready'])
        self.assertIn('Unknown',report['native_precision_and_contact'])
        with tempfile.TemporaryDirectory()as td:
            td=Path(td);p=td/'export.json';p.write_text(json.dumps(c))
            manifest={'terrain_architecture':'semantic-boundary-first/2','export_contract':p.name,
                      'export_contract_sha256':hashlib.sha256(p.read_bytes()).hexdigest()}
            with self.assertRaisesRegex(ValueError,'probe qualification'):
                export_session(td,manifest,self.v,self.t)

    def test_stable_origin_independent_of_vertex_order_and_material_split(self):
        np.testing.assert_array_equal(deterministic_origin(self.v),deterministic_origin(self.v[::-1]))
        a,_=terrain_dae(self.v,self.t,'A','same',origin=deterministic_origin(self.v))
        b,_=terrain_dae(self.v,self.t,'A','same',origin=deterministic_origin(self.v))
        self.assertEqual(a,b)

    def test_compiler_uses_export_session_before_registering_mesh(self):
        c=Compiler.__new__(Compiler);c.extra_vertices=0;c.extra_triangles=0;c.collision_triangles=0
        captures=[];c.mesh=lambda *a:captures.append(a)
        s=ExportSession(self.v,self.t,contract(self.v,self.t))
        c.triangles('part',self.v,self.t,{'runtime_name':'A'},'Visible Mesh Final',export_context=s,chunk_id='one')
        self.assertEqual(c.extra_triangles,3);self.assertEqual(len(captures),1)
        self.assertEqual(s.verify()['export_validity'],'Passed')

    def test_v2_compiler_entry_requires_pinned_real_qualification_and_contract(self):
        with tempfile.TemporaryDirectory() as td:
            td=Path(td);c=contract(self.v,self.t)
            registry=SurfaceRegistry();r=registry.write(td/'semantic')
            graph=CommonBoundaryGraph(r['contract_sha256']);g=graph.seal()
            graph_path=td/'graph.json';graph_path.write_text(json.dumps(g,indent=2))
            for name,source,document in [('interface_graph',graph_path,g),('surface_registry',td/'semantic/registry.json',r)]:
                c[name+'_path']=str(source.relative_to(td));c[name+'_sha256']=document['contract_sha256']
                c[name+'_file_sha256']=hashlib.sha256(source.read_bytes()).hexdigest()
            q={'status':'Passed','geometry_fingerprint':c['geometry_fingerprint'],
               'interface_graph_sha256':g['contract_sha256'],'surface_registry_sha256':r['contract_sha256']}
            p=td/'soil.json';p.write_text(json.dumps(q));c['qualified_soil'].update(evidence_path='soil.json',evidence_sha256=hashlib.sha256(p.read_bytes()).hexdigest())
            p=td/'export.json';p.write_text(json.dumps(c))
            m={'terrain_architecture':'semantic-boundary-first/2','export_contract':'export.json','export_contract_sha256':hashlib.sha256(p.read_bytes()).hexdigest()}
            self.assertIsInstance(export_session(td,m,self.v,self.t),ExportSession)
            self.assertNotEqual(c['interface_graph_sha256'],c['interface_graph_file_sha256'])
            self.assertNotEqual(c['surface_registry_sha256'],c['surface_registry_file_sha256'])
            # A correctly re-pinned soil receipt for another graph is still not
            # evidence for these geometry/interface/semantic identities.
            wrong={**q,'interface_graph_sha256':'0'*64}
            (td/'soil.json').write_text(json.dumps(wrong))
            c['qualified_soil']['evidence_sha256']=hashlib.sha256((td/'soil.json').read_bytes()).hexdigest()
            p.write_text(json.dumps(c));m['export_contract_sha256']=hashlib.sha256(p.read_bytes()).hexdigest()
            with self.assertRaisesRegex(ValueError,'different semantic/interface'):
                export_session(td,m,self.v,self.t)
            (td/'soil.json').write_text(json.dumps(q))
            c['qualified_soil']['evidence_sha256']=hashlib.sha256((td/'soil.json').read_bytes()).hexdigest()
            p.write_text(json.dumps(c));m['export_contract_sha256']=hashlib.sha256(p.read_bytes()).hexdigest()
            (td/'soil.json').write_text('{}')
            with self.assertRaisesRegex(ValueError,'qualification'):export_session(td,m,self.v,self.t)
            (td/'soil.json').write_text(json.dumps(q))
            (td/'semantic/surfaces.npz').write_bytes(b'changed actual finite payload')
            with self.assertRaisesRegex(ValueError,'Finite semantic geometry changed'):
                export_session(td,m,self.v,self.t)
            with self.assertRaises(ValueError):export_session(td,{'terrain_architecture':'semantic-boundary-first/2'},self.v,self.t)
            self.assertIsNone(export_session(td,{},self.v,self.t))


if __name__=='__main__':unittest.main()
