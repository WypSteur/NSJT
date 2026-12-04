import copy
import hashlib
import json
from pathlib import Path
import sys
import unittest
import xml.etree.ElementTree as ET
import zipfile

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'tools'))
import p24_scene as scene
from p1_geometry import load_scene_records


def all_fields(value):
    if isinstance(value, dict):
        for field, item in value.items():
            yield field, item
            yield from all_fields(item)
    elif isinstance(value, list):
        for item in value:
            yield from all_fields(item)


def compiled_records(files):
    return [json.loads(line) for payload in files.values() for line in payload.splitlines()]


class ActualAkinaSceneTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        if not scene.SOURCE.exists():
            raise unittest.SkipTest('Private immutable Akina archive not supplied')
        with zipfile.ZipFile(scene.SOURCE) as archive:
            cls.records = load_scene_records(archive)
            cls.info = json.loads(archive.read('levels/gameproject_akina_day_dry/info.json'))
        cls.paths = {value: '/levels/not_so_japan_toge/test/' + hashlib.sha256(value.encode()).hexdigest() + Path(value).suffix
                     for _, value in all_fields(cls.records) if scene._vfs(value)}
        cls.symbols = {value: 'canonical_' + value for field, value in all_fields(cls.records)
                       if field in scene.SYMBOL_FIELDS and isinstance(value, str)}
        cls.files, cls.report = scene.compile_scene(cls.paths, cls.symbols)
        cls.outputs = {r['name']: r for r in compiled_records(cls.files)}

    def test_complete_counts_reuse_existing_preparation(self):
        baseline = json.loads((ROOT / 'build/p22/preparation02/control/manifest.json').read_text())
        self.assertEqual(self.report['counts']['source_records'], baseline['counts']['scene_records'])
        self.assertEqual(self.report['counts']['source_records'], 1047)
        self.assertEqual(self.report['counts']['generated_records'], 1047)
        self.assertEqual(self.report['counts']['omitted_records'], 0)
        self.assertEqual(len(self.report['objects']), 1047)
        self.assertEqual(self.report['counts']['classes'], baseline['stages'][0]['stats']['scene_classes'])
        self.assertEqual(self.report['counts']['TSStatic_collisionType'],
                         {'<omitted>': 1, 'None': 657, 'Visible Mesh Final': 350})

    def test_every_nonreference_field_and_omission_preserved(self):
        for before, row in zip(self.records, self.report['objects']):
            after = self.outputs[row['generated_name']]
            allowed = {'name', 'persistentId', '__parent', 'cloneOrigin'} | scene.SYMBOL_FIELDS
            allowed |= {k for k, v in before.items() if scene._vfs(v)}
            for field, value in before.items():
                if field not in allowed and field not in ('_member', '_line'):
                    self.assertEqual(after[field], value, (row['source'], field))
            self.assertEqual('position' in before, 'position' in after)
            self.assertEqual('collisionType' in before, 'collisionType' in after)
            self.assertEqual(set(after) - set(before), {'name', 'persistentId'} - set(before))
        self.assertEqual(self.report['source_omitted_positions']['count'], 694)

    def test_determinism_unique_ids_and_explicit_reserved_owners(self):
        again, report = scene.compile_scene(self.paths, self.symbols)
        self.assertEqual(again, self.files)
        self.assertEqual(report, self.report)
        self.assertEqual(len({r['persistentId'] for r in self.outputs.values()}), 1047)
        self.assertEqual(len(self.report['duplicate_source_ids']), 1)
        self.assertEqual(set(r['generated_name'] for r in self.report['ownership_ledger']), set(scene.RESERVED))
        for name, cls in scene.RESERVED.items():
            self.assertEqual(self.outputs[name]['class'], cls)

    def test_loader_hierarchy_reaches_every_record_and_parent(self):
        reachable = []
        def descend(folder):
            path = folder + '/items.level.json'
            for line in self.files.get(path, b'').splitlines():
                record = json.loads(line)
                reachable.append(record['name'])
                if record['class'] == 'SimGroup':
                    descend(folder + '/' + record['name'])
        descend('levels/not_so_japan_toge/main')
        self.assertEqual(set(reachable), set(self.outputs))
        self.assertEqual(len(reachable), 1047)
        for r in self.outputs.values():
            if '__parent' in r:
                self.assertEqual(self.outputs[r['__parent']]['class'], 'SimGroup')

    def test_actual_spawns_ai_and_dedicated_collision_chain(self):
        spawns = self.report['spawn_records']
        self.assertEqual(len(spawns), 2)
        info = self.report['spawn_metadata']['generated']
        by_name = {s['generated']['name']: s['generated'] for s in spawns}
        self.assertIn(info['defaultSpawnPointName'], by_name)
        self.assertEqual({r['objectname'] for r in info['spawnPoints']}, set(by_name))
        self.assertEqual(len(self.report['ai_routes']), 1)
        self.assertTrue(self.report['ai_routes'][0]['nodes_and_widths_preserved'])
        road = self.report['ai_routes'][0]['generated']
        self.assertEqual(road['material'], self.symbols['road_invisible'])
        self.assertEqual(road['drivability'], 1)
        chain = self.report['dedicated_collision']
        self.assertEqual(len(chain), 1)
        self.assertTrue(chain[0]['collisionType_omission_preserved'])
        self.assertFalse(chain[0]['generated']['isRenderEnabled'])
        self.assertEqual(chain[0]['generated']['shapeName'], self.paths[chain[0]['source_shapeName']])
        with zipfile.ZipFile(scene.SOURCE) as archive:
            member = next(m for m in archive.namelist() if m.endswith('/collsision.dae'))
            tree = ET.fromstring(archive.read(member))
        self.assertTrue(any(e.attrib.get('name') == 'colmesh-1' for e in tree.iter()))
        self.assertTrue(any(e.attrib.get('name') == 'road_invisible' for e in tree.iter()))

    def test_every_asset_and_symbol_reference_resolves_or_blocks(self):
        unresolved = [r for r in self.report['references'] if r['resolution'] == 'unresolved']
        self.assertEqual([(r['field'], r['original']) for r in unresolved], [('cloneOrigin', 'clouds')])
        self.assertEqual([b['code'] for b in self.report['blockers']], ['UNRESOLVED_CLONE_PROVENANCE'])
        for ref in self.report['references']:
            if ref['kind'] == 'asset-path':
                self.assertEqual(ref['generated'], self.paths[ref['original']])

    def test_missing_asset_mapping_retains_record_and_explicit_blocker(self):
        paths = dict(self.paths)
        missing = next(r['shapeName'] for r in self.records if r['class'] == 'TSStatic')
        del paths[missing]
        files, report = scene.compile_scene(paths, self.symbols)
        self.assertEqual(report['counts']['generated_records'], 1047)
        self.assertTrue(any(b['code'] == 'UNRESOLVED_ASSET_PATH' and b['value'] == missing for b in report['blockers']))
        self.assertTrue(any(r.get('shapeName') == missing for r in compiled_records(files)))


class ReferenceFailureTests(unittest.TestCase):
    def fixture(self):
        return [dict(name=name, **{'class': cls, '_member': 'source/items.level.json', '_line': i + 1})
                for i, (name, cls) in enumerate(scene.RESERVED.items())]

    def test_unresolved_and_duplicate_scene_targets_block(self):
        records = self.fixture()
        records += [dict(name='duplicate', **{'class': 'SimGroup', '__parent': 'MissionGroup', '_member': 'source/items.level.json', '_line': i}) for i in (5, 6)]
        records += [dict(name='child', **{'class': 'PointLight', '__parent': 'duplicate', 'cloneOrigin': 'missing', '_member': 'source/items.level.json', '_line': 7})]
        files, report = scene.compile_scene({}, records=records)
        self.assertEqual(report['counts']['generated_records'], 7)
        refs = {r['field']: r for r in report['references'] if r['source'].endswith(':7')}
        self.assertEqual(refs['__parent']['resolution'], 'ambiguous')
        self.assertEqual(len(refs['__parent']['targets']), 2)
        self.assertEqual(refs['cloneOrigin']['resolution'], 'unresolved')
        self.assertIn('UNRESOLVED_SCENE_REFERENCE', {b['code'] for b in report['blockers']})
        self.assertEqual(len(compiled_records(files)), 7)

    def test_cyclic_parent_is_reported_and_all_objects_survive(self):
        records = self.fixture()
        records[0]['__parent'] = 'PlayerDropPoints'
        records[1]['__parent'] = 'MissionGroup'
        files, report = scene.compile_scene({}, records=records)
        self.assertEqual(len(compiled_records(files)), 4)
        self.assertIn('CYCLIC_PARENT_REFERENCE', {b['code'] for b in report['blockers']})

    def test_duplicate_provenance_and_unsafe_vfs_rejected(self):
        records = self.fixture()
        with self.assertRaisesRegex(ValueError, 'Duplicate source'):
            scene.compile_scene({}, records=records + [copy.deepcopy(records[0])])
        records[0]['shapeName'] = '/levels/source/test.dae'
        with self.assertRaisesRegex(ValueError, 'absolute safe VFS'):
            scene.compile_scene({'/levels/source/test.dae': '../bad.dae'}, records=records)


if __name__ == '__main__':
    unittest.main()
