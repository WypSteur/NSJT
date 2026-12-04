"""Actual-source world transform/regression checks; no game or profile access."""
import collections
import copy
import hashlib
import json
import math
from pathlib import Path
import sys
import unittest
from unittest.mock import patch
import xml.etree.ElementTree as ET
import zipfile

import numpy as np
sys.path.insert(0, str(Path(__file__).resolve().parents[1]/'tools'))
import p35_world as w


def yaw_matrix(p):
    t = math.radians(p['yaw_degrees']);c, s = math.cos(t), math.sin(t)
    return np.array([[c,-s,0],[s,c,0],[0,0,1]])


class ActualWorld(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.files, cls.report, cls.ledger, cls.forests, cls.registry = w.compile_overlay()
        cls.rows = {r['name']:r for n, b in cls.files.items() if n.endswith('/items.level.json') for r in w.lines(b)}
        cls.placements = w.load(w.CANDIDATE/'placements.json')
        cls.evidence = w.defaults()

    def test_every_source_scene_transform_and_collision_omission(self):
        checked = collections.Counter();defaults = collections.Counter()
        with zipfile.ZipFile(w.ACCEPTED/'not_so_japan_toge.zip') as base:
            original = {r['name']:r for n in base.namelist() if n.endswith('/items.level.json') for r in w.lines(base.read(n))}
        for stage, label in w.SOURCES.items():
            p = self.placements[stage];r = yaw_matrix(p);t = np.array(p['translation_xyz_m'])
            with zipfile.ZipFile(w.SOURCE/(label+'.zip')) as source:
                index = {v['_member']+':'+str(v['_line']):v for v in w.load_scene_records(source)}
            for record in (v for v in self.ledger if v['stage']==stage and v.get('effective_position') is not None):
                src = index[record['source']];out = self.rows[record['generated_name']];old = original[out['name']]
                cls = src['class'];point = src.get('position',self.evidence.get(cls,{}).get('position'))
                np.testing.assert_allclose(out['position'],r@point+t,rtol=0,atol=2e-12)
                matrix = src.get('rotationMatrix',self.evidence.get(cls,{}).get('rotationMatrix'))
                if matrix is not None:
                    np.testing.assert_allclose(out['rotationMatrix'],(r@np.array(matrix).reshape(3,3)).ravel(),rtol=0,atol=2e-15)
                else:self.assertNotIn('rotationMatrix',out)
                for k in set(old)|set(out):
                    if k not in w.FIELDS:self.assertEqual(old.get(k),out.get(k),(stage,record['source'],k))
                if cls=='TSStatic':self.assertEqual('collisionType' in src,'collisionType' in out)
                for field in record['defaults_used']:defaults[(cls,field)]+=1
                checked[stage]+=1
        self.assertEqual(dict(checked),{'akina':1021,'akagi':1374})
        self.assertEqual(sum(bool(r.get('defaults_used')) for r in self.ledger),1273)
        self.assertEqual(set(c for c,f in defaults),{'TSStatic','SFXSpace'})
        self.assertIn('SFXEmitter',self.evidence) # witnessed but existing global rain ownership does not consume defaults
        self.assertEqual(len(self.ledger),2448)

    def test_all_forest_placements_from_source_and_no_instance_merging(self):
        total = collections.Counter()
        for stage,label in w.SOURCES.items():
            r = yaw_matrix(self.placements[stage]);t = np.array(self.placements[stage]['translation_xyz_m'])
            with zipfile.ZipFile(w.SOURCE/(label+'.zip')) as archive, zipfile.ZipFile(w.ACCEPTED/'not_so_japan_toge.zip') as base:
                for item in (v for v in self.forests if v['stage']==stage):
                    src = w.lines(archive.read(item['source']));out = w.lines(self.files[item['canonical_member']]);old=w.lines(base.read(item['canonical_member']))
                    self.assertEqual(len(src),len(out));self.assertEqual(len(src),item['count'])
                    for a,b,c in zip(src,out,old):
                        np.testing.assert_allclose(b['pos'],r@a['pos']+t,rtol=0,atol=2e-12)
                        np.testing.assert_allclose(b['rotationMatrix'],(r@np.array(a['rotationMatrix']).reshape(3,3)).ravel(),rtol=0,atol=2e-15)
                        for field in set(c)|set(b):
                            if field not in {'pos','rotationMatrix'}:self.assertEqual(b.get(field),c.get(field))
                    total[stage]+=len(src)
        self.assertEqual(dict(total),{'akina':44024,'akagi':25313})
        self.assertEqual(len(self.forests),35)

    def test_AI_widths_sites_and_class_specific_omissions(self):
        nodes=0;spots=0
        for stage,label in w.SOURCES.items():
            p=self.placements[stage];r=yaw_matrix(p);t=np.array(p['translation_xyz_m'])
            with zipfile.ZipFile(w.SOURCE/(label+'.zip')) as archive:
                source=w.load_scene_records(archive);mapping=w.load(w.SCENES[stage])['objects']
                bykey={v['source']:v for v in mapping}
                for obj in source:
                    if obj['class']!='DecalRoad':continue
                    name=bykey[obj['_member']+':'+str(obj['_line'])]['generated_name'];out=self.rows[name]
                    self.assertEqual(len(obj['nodes']),len(out['nodes']))
                    for a,b in zip(obj['nodes'],out['nodes']):
                        np.testing.assert_allclose(b[:3],r@a[:3]+t,rtol=0,atol=2e-12)
                        self.assertEqual(a[3:],b[3:]);nodes+=1
                src=json.loads(archive.read('levels/'+label+'/city.sites.json'))
            member=w.BASE+('city.sites.json' if stage=='akina' else 'akagi.city.sites.json')
            out=json.loads(self.files[member])
            for a,b in zip(src['parkingSpots'],out['parkingSpots']):
                np.testing.assert_allclose(b['pos'],r@a['pos']+t,rtol=0,atol=2e-12)
                self.assertEqual(a['scl'],b['scl']);self.assertAlmostEqual(np.linalg.norm(a['rot']),np.linalg.norm(b['rot']),places=14);spots+=1
        self.assertEqual((nodes,spots),(1782,97))
        canonical={'class':'SpotLight','name':'missing','scale':[1,1,1]}
        with self.assertRaisesRegex(ValueError,'Unobserved missing position'):
            w.spatial_record(canonical,canonical,self.placements['akina'],self.evidence)

    def test_composition_closure_one_world_and_only_selected_geometry(self):
        with zipfile.ZipFile(w.ACCEPTED/'not_so_japan_toge.zip') as base:
            result=w.verify_overlay(self.files,self.report,self.registry,base)
        self.assertEqual(result['generated_typed_meshes'],4)
        self.assertEqual(result['shapes_resolved'],2358)
        counts=collections.Counter(r['class'] for r in self.rows.values())
        for c in ('Forest','LevelInfo','TimeOfDay','ScatterSky'):self.assertEqual(counts[c],1)
        self.assertEqual(counts['TerrainBlock'],0) # only in the NOT_ADOPTED experimental representation
        self.assertEqual(counts['SpawnSphere'],4)
        self.assertFalse(self.report['runtime_ready']);self.assertFalse(self.report['source_representation_adopted'])
        self.assertFalse(self.report['original_ZIP_runtime_dependencies'])
        self.assertFalse(any(n.startswith('p30_') or n in w.backgrounds.PINS for n in self.rows))
        self.assertFalse(any(n.endswith('.ter') for n in self.files))
        self.assertEqual(sum(n.endswith('.dae') for n in self.files),4)
        self.assertGreater(min(v['conservative_vertical_separation_m'] for v in self.report['proposed_plane_generated_corridor_separation']),71)

    def test_wrong_typed_target_and_missing_group_child_fail_closed(self):
        from p30_backend import NS
        cases=[]
        files=dict(self.files);report=copy.deepcopy(self.report)
        member=next(n for n in files if n.endswith('.dae'))
        root=ET.fromstring(files[member]);q=lambda n:'{'+NS+'}'+n
        root.find('.//'+q('instance_material')).set('target','#'+root.find('.//'+q('geometry')).attrib['id'])
        files[member]=ET.tostring(root);report['files'][member]=hashlib.sha256(files[member]).hexdigest();cases.append((files,report))
        files=dict(self.files);report=copy.deepcopy(self.report)
        child=next(n for n,b in files.items() if n.endswith('/items.level.json') and not b)
        del files[child];del report['files'][child];report['removed_scene_members'].append(child);cases.append((files,report))
        with zipfile.ZipFile(w.ACCEPTED/'not_so_japan_toge.zip') as base:
            for files,report in cases:
                with self.assertRaises(ValueError):w.verify_overlay(files,report,self.registry,base)

    def test_source_and_evidence_changes_rejected_before_output(self):
        with patch.dict(w.INPUT_PINS,{w.WITNESSES:'0'*64}):
            with self.assertRaisesRegex(ValueError,'Pinned input changed'):w.compile_overlay()
        with patch.dict(w.SOURCE_PINS,{'akina':'0'*64}):
            with self.assertRaisesRegex(ValueError,'Pinned input changed'):w.compile_overlay()

    def test_actual_repeat_determinism_and_registry_continuity(self):
        files,report,ledger,forest,registry=w.compile_overlay()
        self.assertEqual(files,self.files);self.assertEqual(report,self.report);self.assertEqual(ledger,self.ledger);self.assertEqual(forest,self.forests);self.assertEqual(registry,self.registry)
        old=w.load(w.ACCEPTED/'registry.json')
        resources={r['canonical_id']:r for r in registry['resources']}
        for r in old['resources']:self.assertEqual(r,resources[r['canonical_id']])
        self.assertEqual(len(resources),1979)


if __name__=='__main__':unittest.main()
