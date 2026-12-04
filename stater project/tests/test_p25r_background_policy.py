import base64
import copy
import hashlib
import json
from pathlib import Path
import sys
import tempfile
import unittest
import zipfile

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'tools'))
import p25r_background_policy as p


class ActualBackgroundPolicyTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        if not (p.INPUT/'not_so_japan_toge.zip').exists():raise unittest.SkipTest('Private pinned combined ZIP unavailable')
        with zipfile.ZipFile(p.INPUT/'not_so_japan_toge.zip') as z:
            cls.files={n:z.read(n) for n in z.namelist() if n.endswith('/items.level.json')}
            cls.selector=json.loads(z.read(p.scene.BASE+'info.json'))
        cls.fixed,cls.ledger=p.transform(cls.files,cls.selector)

    def test_exact_eight_whitelist_and_noncolliding_source_dispositions(self):
        rows=self.ledger['excluded_instances']
        self.assertEqual({r['generated_name'] for r in rows},set(p.PINS));self.assertEqual(len(rows),8)
        self.assertTrue(all(r['generated_record_retained']['class']=='TSStatic' and r['generated_record_retained']['collisionType']=='None' for r in rows))
        self.assertEqual(sum(r['stage']=='akina' for r in rows),4)
        self.assertEqual(sum(r['stage']=='akagi' for r in rows),4)
        for row in rows:
            b=base64.b64decode(row['serialized_line_base64'])
            self.assertEqual(p.digest(b),row['serialized_line_sha256'])
            self.assertEqual(json.loads(b),row['generated_record_retained'])
            self.assertIn('Unknown',row['native_circle_causation'])

    def test_exact_all_other_lines_and_reversal(self):
        self.assertEqual(set(self.fixed),set(self.files))
        self.assertEqual({k for k in self.files if self.files[k]!=self.fixed[k]}, {p.AKINA_MEMBER,p.AKAGI_MEMBER})
        for member,b in self.files.items():
            old_lines=b.splitlines(keepends=True)
            expected=[line for line in old_lines if not line.strip() or json.loads(line)['name'] not in p.PINS]
            self.assertEqual(self.fixed[member],b''.join(expected))
            removed={r['generated_line_before_exclusion']:base64.b64decode(r['serialized_line_base64'])
                     for r in self.ledger['excluded_instances'] if r['generated_member']==member}
            remaining=iter(self.fixed[member].splitlines(keepends=True))
            restored=b''.join(removed[i] if i in removed else next(remaining) for i in range(1,len(old_lines)+1))
            self.assertEqual(restored,b)

    def test_folder_ownership_counts_and_completeness(self):
        a=self.ledger['after']
        self.assertEqual(a['scene_records'],2429);self.assertEqual(a['classes']['TSStatic'],2355)
        self.assertEqual(a['SimGroups'],20);self.assertEqual(a['missing_child_files'],[])
        self.assertIn(p.scene.ADDED,a['empty_child_files'])
        for klass,n in [('Forest',1),('TerrainBlock',2),('CloudLayer',3),('SpawnSphere',4)]:
            self.assertEqual(a['classes'][klass],n)
        d=self.ledger['source_scene_dispositions']
        self.assertEqual(d['active_original_source_records']+d['unified_original_world_owners']+d['approved_inactive_distant_instances'],2448)
        self.assertEqual(d['test_only_active_witness_records'],1)

    def test_reject_missing_duplicate_altered_and_collision_changed_candidates(self):
        lines=self.files[p.AKINA_MEMBER].splitlines(keepends=True)
        chosen=next(line for line in lines if line.strip() and json.loads(line)['name'] in p.PINS)
        missing=dict(self.files);missing[p.AKINA_MEMBER]=b''.join(line for line in lines if line!=chosen)
        with self.assertRaisesRegex(ValueError,'Missing exclusion'):p.transform(missing,self.selector)
        duplicate=dict(self.files);duplicate[p.AKINA_MEMBER]+=chosen
        with self.assertRaisesRegex(ValueError,'Duplicate scene name'):p.transform(duplicate,self.selector)
        for key,value in [('position',[1,2,3]),('collisionType','Visible Mesh Final')]:
            row=json.loads(chosen);row[key]=value
            changed=dict(self.files);changed[p.AKINA_MEMBER]=b''.join((json.dumps(row)+'\n').encode() if line==chosen else line for line in lines)
            with self.assertRaisesRegex(ValueError,'Altered exclusion'):p.transform(changed,self.selector)

    def test_reject_typed_name_and_id_references_without_substring_guessing(self):
        excluded=self.ledger['excluded_instances'][0]
        for target in [excluded['generated_name'],excluded['persistentId']]:
            files=dict(self.files)
            member=next(k for k,v in files.items() if b'"SpawnSphere"' in v)
            lines=files[member].splitlines(keepends=True);row=json.loads(lines[0]);row['cloneOrigin']=target
            files[member]=(json.dumps(row)+'\n').encode()+b''.join(lines[1:])
            with self.assertRaisesRegex(ValueError,'Retained typed reference'):p.transform(files,self.selector)
        selector=copy.deepcopy(self.selector);selector['spawnPoints'][0]['objectname']=excluded['generated_name']
        with self.assertRaisesRegex(ValueError,'Retained typed reference'):p.transform(self.files,selector)
        self.assertEqual(p.typed_references([{'name':'retained','description':excluded['generated_name']}],{}),[])

    def test_temporary_cleanup_scope_guard(self):
        with self.assertRaisesRegex(ValueError,'outside owned'):p.guarded_temporary_target(ROOT/'build/p25r_combined/release01')
        with self.assertRaisesRegex(ValueError,'outside owned'):p.guarded_temporary_target(p.OUTPUT_PARENT/'release01')
        p.OUTPUT_PARENT.mkdir(parents=True,exist_ok=True)
        with tempfile.TemporaryDirectory(prefix='p25r_repeat_',dir=p.OUTPUT_PARENT) as temp:
            path=p.guarded_temporary_target(temp)
            self.assertEqual(path.parent,Path(temp).resolve())
            path.write_text('test-only fresh temporary data')
        self.assertFalse(Path(temp).exists())


class BackgroundReleaseTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.release=p.OUTPUT_PARENT/'release01'
        if not (cls.release/'package.local.json').exists():raise unittest.SkipTest('New private policy release not built')
        cls.original=json.loads((p.INPUT/'manifest.json').read_bytes())
        cls.manifest=json.loads((cls.release/'manifest.json').read_bytes())

    def test_all_2026_payloads_only_two_scene_members_differ(self):
        before={r['path']:r for r in self.original['files']};after={r['path']:r for r in self.manifest['files']}
        self.assertEqual(set(before),set(after));self.assertEqual(len(after),2026)
        self.assertEqual({n for n in before if before[n]!=after[n]}, {p.AKINA_MEMBER,p.AKAGI_MEMBER})
        with zipfile.ZipFile(self.release/'not_so_japan_toge.zip') as z:
            self.assertEqual(len(z.namelist()),len(set(z.namelist())));self.assertEqual(set(z.namelist()),set(before))
            self.assertTrue(all(n.startswith(p.scene.BASE) for n in z.namelist()))
            for name,row in after.items():
                payload=z.read(name)
                self.assertEqual(len(payload),row['size_bytes'],name)
                self.assertEqual(hashlib.sha256(payload).hexdigest(),row['sha256'],name)
            self.assertEqual(z.read(p.scene.ADDED),b'')

    def test_registry_resources_placements_and_source_archives_immutable(self):
        self.assertEqual(p.scene.sha(self.release/'registry.json'),p.REGISTRY_SHA)
        self.assertEqual(self.manifest['combined_original_counts'],self.original['combined_original_counts'])
        self.assertEqual(self.manifest['placements'],self.original['placements'])
        self.assertEqual(self.manifest['source_zip_runtime_dependencies'],[])
        self.assertEqual(self.manifest['source_counts'],self.original['source_counts'])
        self.assertEqual(self.manifest['combined_original_counts']['forest'],69337)
        archives={'akina':'gameproject_akina_day_dry.zip','akagi':'gameproject_akagi.zip'}
        for key,name in archives.items():
            source=ROOT.parent/'Initial D The Arcade Map Ports'/name
            if not source.exists():self.skipTest('Private original stage archive unavailable')
            self.assertEqual(p.scene.sha(source),self.original['source_sha256'][key])
        self.assertEqual(p.scene.sha(p.INPUT/'not_so_japan_toge.zip'),p.INPUT_PACKAGE_SHA)

    def test_actual_repeat_determinism_and_only_one_retained_zip(self):
        record=json.loads((self.release/'repeat.local.json').read_bytes())
        package=json.loads((self.release/'package.local.json').read_bytes())
        self.assertTrue(record['actual_repeat_written']);self.assertTrue(record['all_2026_members_preserved'])
        self.assertTrue(record['pure_manifest_overlay_ledger_repeat_equal'])
        self.assertEqual(record['repeat_package_sha256'],package['sha256'])
        self.assertTrue(record['temporary_directory_removed'])
        self.assertFalse(Path(record['temporary_directory']).exists())
        self.assertEqual(p.scene.sha(self.release/'not_so_japan_toge.zip'),package['sha256'])
        self.assertEqual(list(self.release.rglob('*.zip')),[self.release/'not_so_japan_toge.zip'])
        for directory in p.OUTPUT_PARENT.glob('p25r_repeat_*'):
            self.assertEqual(list(directory.rglob('*.zip')),[])
        self.assertFalse((self.release/'engineering_tree').exists())


if __name__=='__main__':unittest.main()
