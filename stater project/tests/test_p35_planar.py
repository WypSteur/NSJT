"""Actual immutable Akina/Akagi input regressions; no game, staging or deletion."""
from pathlib import Path
import copy, json, sys, unittest, xml.etree.ElementTree as ET
import numpy as np
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'tools'))
import p35_planar as planar
from p22_registry import CanonicalRegistry


class ActualPlanarTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):cls.files,cls.m,cls.registry=planar.artifacts()

    def case(self,stage):
        row=self.m['stages'][stage];scene=row['scene'];mat=row['material_mapping']['candidate_definition']['name']
        member=scene['shapeName'].lstrip('/');raw=self.files[member]
        v,_=planar.decode(raw,scene['name'],mat)
        return row,scene,mat,raw,v

    def test_actual_serialized_corners_normals_area_basis_and_unit_scale(self):
        for stage in ('akina','akagi'):
            r,s,m,raw,v=self.case(stage)
            source=r['source_record'];basis=np.asarray(source['rotationMatrix']).reshape(3,3)
            exact=np.array([[0,0,0],[3584,0,0],[3584,3584,0],[0,3584,0]])@basis.T
            np.testing.assert_array_equal(v,exact)
            self.assertFalse(np.array_equal(v,np.array([[0,0,0],[3584,0,0],[3584,3584,0],[0,3584,0]])))
            result=planar.verify(raw,s['name'],m,v,source,r['stage_transform'],s)
            self.assertLess(result['serialized_max_corner_deviation_m'],1e-9)
            self.assertLess(result['float32_simulation_max_corner_error_m'],.001)
            self.assertEqual(result['plane_normal_world'],[0,0,1])
            self.assertEqual(result['triangles'],2);self.assertEqual(result['boundary_edges'],4)
            self.assertEqual(r['footprint_resolution']['intervals'],256)
            self.assertEqual(r['footprint_resolution']['discarded_255_interval_span_m'],3570)
            self.assertEqual(s['collisionType'],'Visible Mesh Final')

    def test_material_and_typed_dependency_closure_reuses_payloads(self):
        registry=CanonicalRegistry.load(planar.OUT/'registry.json')
        registry.validate()
        base=CanonicalRegistry.load(planar.REGISTRY)
        for k,v in base.resources.items():self.assertEqual(registry.resources[k],v)
        for k,v in base.sources.items():self.assertEqual(registry.sources[k],v)
        self.assertEqual(len(registry.resources)-len(base.resources),4)
        for stage in ('akina','akagi'):
            row,scene,mat,raw,v=self.case(stage)
            resource=registry.resources[row['mesh_id']]
            self.assertEqual(resource['dependencies'],{'surface_material':row['material_id']})
            material=registry.resources[row['material_id']]
            self.assertIn('Stages[0].baseColorMap',material['dependencies'])
            definition=json.loads(self.files['levels/not_so_japan_toge/'+material['output_path']])[mat]
            self.assertEqual(definition['groundType'],'ASPHALT')
            self.assertEqual(definition['mapTo'],mat)
            self.assertEqual(definition['Stages'][0]['baseColorMap'],row['material_mapping']['source_definition']['diffuseMap'])
        self.assertEqual(len(self.files),4)
        self.assertFalse(any(p.endswith(('.dds','.ter','.zip')) for p in self.files))
        self.assertFalse(self.m['native_ready']);self.assertFalse(self.m['active_adoption_approved'])

    def test_deterministic_actual_artifacts_and_disk_candidate(self):
        files,m,registry=planar.artifacts()
        self.assertEqual(files,self.files);self.assertEqual(m,self.m);self.assertEqual(registry,self.registry)
        self.assertEqual(planar.load(planar.OUT/'manifest.json'),m)
        self.assertEqual(planar.load(planar.OUT/'registry.json'),registry)
        for member,record in m['files'].items():
            self.assertEqual((planar.OUT/record['relative_file']).read_bytes(),files[member])
            self.assertEqual(planar.digest(files[member]),record['sha256'])

    def test_changed_or_missing_native_extent_evidence_rejected(self):
        row=self.m['stages']['akina'];source=row['source_record']
        from p24_forest_terrain import parse_terrain
        import zipfile
        with zipfile.ZipFile(planar.ACCEPTED) as z:terrain=parse_terrain(z.read(row['canonical_terrain']['member']))
        observations=[r for r in planar.load(planar.OBSERVATIONS) if r.get('stage')=='akina' and r.get('kind')=='terrain']
        bad=copy.deepcopy(observations)
        for x in bad:x['bounds']['extents']=[3570,3570,0]
        for o in (bad,observations[:1],observations+observations[:1]):
            with self.assertRaises(ValueError):planar.source_surface(source,terrain,o)
        terrain['layer_histogram']={'0':65535,'1':1}
        with self.assertRaises(ValueError):planar.source_surface(source,terrain,observations)

    def test_nonflat_nonfinite_scaled_or_tilted_source_rejected(self):
        row=self.m['stages']['akina'];source=row['source_record']
        from p24_forest_terrain import parse_terrain
        import zipfile
        with zipfile.ZipFile(planar.ACCEPTED) as z:terrain=parse_terrain(z.read(row['canonical_terrain']['member']))
        obs=[r for r in planar.load(planar.OBSERVATIONS) if r.get('stage')=='akina' and r.get('kind')=='terrain']
        for patch in ({'maxHeight':1},{'scale':[2,1,1]},{'position':[0,float('nan'),0]},
                      {'rotationMatrix':[1,0,.01,0,1,0,0,0,1]}):
            with self.assertRaises(ValueError):planar.source_surface({**source,**patch},terrain,obs)
        terrain['stored_height_u16_max']+=1
        with self.assertRaises(ValueError):planar.source_surface(source,terrain,obs)

    def test_actual_serialized_footprint_or_material_corruption_rejected(self):
        row,scene,mat,raw,v=self.case('akina');name=scene['name']
        q=lambda s:'{'+planar.NS+'}'+s
        for mode in ('corner','normal','topology','material','uv','reference'):
            root=ET.fromstring(raw)
            if mode in ('corner','normal','uv'):
                suffix={'corner':'positions','normal':'normals','uv':'uv'}[mode]
                array=root.find('.//'+q('source')+"[@id='"+name+'-'+suffix+"']/"+q('float_array'))
                values=array.text.split();values[0]=str(float(values[0])+1);array.text=' '.join(values)
            elif mode=='topology':
                p=root.find('.//'+q('triangles')+'/'+q('p'));vals=p.text.split();vals[0]='3';p.text=' '.join(vals)
            elif mode=='material':root.find('.//'+q('triangles')).set('material','WrongSlot')
            else:root.find('.//'+q('instance_material')).set('target','#Missing')
            with self.subTest(mode=mode),self.assertRaises(ValueError):
                planar.verify(ET.tostring(root),name,mat,v,row['source_record'],row['stage_transform'],scene)

    def test_changed_scene_or_source_normalization_rejected(self):
        row,scene,mat,raw,v=self.case('akagi')
        for patch in ({'scale':[1,2,1]},{'collisionType':'None'},
                      {'position':(np.asarray(scene['position'])+[0,0,1]).tolist()},
                      {'rotationMatrix':np.eye(3).ravel().tolist()}):
            with self.assertRaises(ValueError):planar.verify(raw,scene['name'],mat,v,row['source_record'],row['stage_transform'],{**scene,**patch})
        normalized=np.array([[0,0,0],[3584,0,0],[3584,3584,0],[0,3584,0]],float)
        bad=planar.serialize(normalized,mat,scene['name'])
        with self.assertRaises(ValueError):planar.verify(bad,scene['name'],mat,v,row['source_record'],row['stage_transform'],scene)

    def test_existing_wrong_type_ids_cannot_satisfy_material_or_effect_bindings(self):
        row,scene,mat,raw,v=self.case('akina');q=lambda s:'{'+planar.NS+'}'+s
        for selector,attribute,target in (
            ('instance_material','target','#'+scene['name']+'-mesh'),
            ('instance_material','target','#'+mat+'-effect'),
            ('instance_effect','url','#'+scene['name']+'-mesh'),
            ('instance_effect','url','#'+mat+'-material'),
            ('instance_geometry','url','#'+mat+'-material')):
            root=ET.fromstring(raw);root.find('.//'+q(selector)).set(attribute,target)
            with self.subTest(selector=selector,target=target),self.assertRaises(ValueError):
                planar.verify(ET.tostring(root),scene['name'],mat,v,row['source_record'],row['stage_transform'],scene)

    def test_fresh_output_guard_preserves_existing_candidate(self):
        with self.assertRaises(ValueError):planar.build(planar.OUT)


if __name__=='__main__':unittest.main()
