import copy
import hashlib
import json
from pathlib import Path
import sys
import unittest
import zipfile

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'tools'))
import p25r_scene as p


class AcceptedSceneFolderTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        if not (p.ACCEPTED/'engineering_tree').exists():
            raise unittest.SkipTest('Private accepted engineering tree unavailable')
        cls.original=p.scene_files(p.ACCEPTED/'engineering_tree')
        cls.fixed,cls.before,cls.after=p.repaired_scene(cls.original)

    def test_real_native_reported_missing_child_is_only_gap(self):
        self.assertEqual(self.before['missing_child_files'],[p.ADDED])
        self.assertEqual(self.before['scene_records'],2437)
        self.assertEqual(self.before['SimGroups'],20)

    def test_all_groups_closed_without_changing_scene_records(self):
        self.assertEqual(self.after['missing_child_files'],[])
        self.assertEqual(self.after['empty_child_files'],[p.ADDED])
        self.assertEqual(self.before['classes'],self.after['classes'])
        self.assertEqual(set(self.fixed)-set(self.original),{p.ADDED})
        self.assertEqual(self.fixed[p.ADDED],b'')
        self.assertTrue(all(self.fixed[k]==v for k,v in self.original.items()))

    def test_rejects_unexpected_missing_group_or_second_patch(self):
        files=dict(self.original)
        other=next(k for k in files if k.endswith('/PlayerDropPoints/items.level.json'))
        files.pop(other)
        with self.assertRaisesRegex(ValueError,'Only the frozen'):p.repaired_scene(files)
        with self.assertRaisesRegex(ValueError,'Only the frozen'):p.repaired_scene(self.fixed)

    def test_rejects_ambiguous_identity_and_wrong_parent_folder(self):
        path=next(k for k,v in self.original.items() if b'"SpawnSphere"' in v)
        files=dict(self.original);first=files[path].splitlines()[0]
        files[path]+=first+b'\n'
        with self.assertRaisesRegex(ValueError,'Duplicate scene name'):p.folder_closure(files)
        files=dict(self.original);row=json.loads(first)
        row['__parent']='MissionGroup'
        files[path]=json.dumps(row).encode()+b'\n'+b'\n'.join(files[path].splitlines()[1:])+b'\n'
        with self.assertRaisesRegex(ValueError,'declared parent folder'):p.folder_closure(files)

    def test_installed_template_uses_zero_byte_empty_child_files(self):
        template=Path('D:/SteamLibrary/steamapps/common/BeamNG.drive/content/levels/template.zip')
        if not template.exists():self.skipTest('Installed template unavailable')
        with zipfile.ZipFile(template) as z:
            rows=[json.loads(s) for s in z.read('levels/template/main/MissionGroup/items.level.json').splitlines() if s.strip()]
            names={r['name']:r for r in rows if r.get('class')=='SimGroup'}
            for group in ['AIDecalWaypointsGroup','AIWaypointsGroup']:
                self.assertIn(group,names)
                self.assertEqual(z.read('levels/template/main/MissionGroup/'+group+'/items.level.json'),b'')


class RevisedPrivateReleaseTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.release=ROOT/'build/p25r_combined/release01'
        cls.repeat=ROOT/'build/p25r_combined/release02'
        if not (cls.release/'not_so_japan_toge.zip').exists():
            raise unittest.SkipTest('P2.5R private release not built')
        cls.original=json.loads((p.ACCEPTED/'manifest.json').read_bytes())
        cls.revised=json.loads((cls.release/'manifest.json').read_bytes())

    def test_exact_payload_difference_and_every_old_hash(self):
        a={r['path']:r for r in self.original['files']}
        b={r['path']:r for r in self.revised['files']}
        self.assertEqual(set(b)-set(a),{p.ADDED});self.assertEqual(set(a)-set(b),set())
        self.assertEqual(len(a),2025);self.assertEqual(len(b),2026)
        self.assertEqual({k:b[k] for k in a},a)
        tree=self.release/'engineering_tree'
        self.assertEqual({x.relative_to(tree).as_posix() for x in tree.rglob('*') if x.is_file()},set(b))
        for name,row in b.items():
            self.assertEqual((tree/name).stat().st_size,row['size_bytes'],name)
            self.assertEqual(p.sha(tree/name),row['sha256'],name)

    def test_complete_ledgers_registry_forest_terrain_material_controller_unchanged(self):
        self.assertEqual(p.sha(self.release/'registry.json'),p.REGISTRY_SHA)
        for folder in ['manifests','source_metadata']:
            original={x.relative_to(p.ACCEPTED/folder).as_posix():p.sha(x) for x in (p.ACCEPTED/folder).rglob('*') if x.is_file()}
            actual={x.relative_to(self.release/folder).as_posix():p.sha(x) for x in (self.release/folder).rglob('*') if x.is_file()}
            self.assertEqual(actual,original,folder)
        old=copy.deepcopy(self.original);new=copy.deepcopy(self.revised)
        new.pop('packaging_revision');old.pop('files');new.pop('files')
        self.assertEqual(old,new)
        self.assertEqual(new['combined_original_counts'],{'DAE':1355,'TSStatic':2362,'forest':69337,'forest_types':35,'scene':2448})

    def test_actual_zip_member_payloads_closure_and_single_level(self):
        with zipfile.ZipFile(self.release/'not_so_japan_toge.zip') as z:
            infos=z.infolist();names=[i.filename for i in infos]
            self.assertEqual(len(names),len(set(names)))
            self.assertTrue(all(n.startswith(p.BASE) for n in names))
            self.assertEqual(z.read(p.ADDED),b'')
            for i in infos:
                row=next(r for r in self.revised['files'] if r['path']==i.filename)
                self.assertEqual(i.file_size,row['size_bytes'])
                self.assertEqual(hashlib.sha256(z.read(i)).hexdigest(),row['sha256'],i.filename)
            files={n:z.read(n) for n in names if n.endswith('/items.level.json')}
            result=p.folder_closure(files)
            self.assertEqual(result['missing_child_files'],[])
            for klass,count in [('Forest',1),('TerrainBlock',2),('CloudLayer',3),('SpawnSphere',4)]:
                self.assertEqual(result['classes'][klass],count)
        self.assertEqual(self.revised['source_zip_runtime_dependencies'],[])

    def test_actual_repeat_manifest_registry_and_zip(self):
        if not (self.repeat/'not_so_japan_toge.zip').exists():self.skipTest('Actual repeat pending')
        for name in ['manifest.json','registry.json','not_so_japan_toge.zip']:
            self.assertEqual(p.sha(self.release/name),p.sha(self.repeat/name),name)
        self.assertEqual(p.sha(p.ACCEPTED/'not_so_japan_toge.zip'),p.PACKAGE_SHA)


if __name__=='__main__':unittest.main()
