import copy
import hashlib
import json
from pathlib import Path
import sys
import tempfile
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'tools'))
from p22_registry import CanonicalRegistry, canonical_bytes, material_semantics, source_id


def sha(value):
    return hashlib.sha256(value.encode()).hexdigest()


def resource(registry, stage='a', **overrides):
    values = dict(resource_type='texture', archive_sha256=sha(stage),
                  virtual_path='levels/' + stage + '/color.dds', original_name='',
                  content_sha256=sha('payload'), semantics={'format': 'DDS'},
                  context={'interpretation': 'baseColor', 'color_space': 'source_unchanged'},
                  extension='.dds')
    values.update(overrides)
    return registry.register(**values)


class CanonicalRegistryTests(unittest.TestCase):
    def test_exact_texture_payload_shares_only_compatible_context(self):
        registry = CanonicalRegistry()
        a = resource(registry)
        b = resource(registry, 'b')
        self.assertEqual(a['canonical_id'], b['canonical_id'])
        c = resource(registry, 'c', context={'interpretation': 'normal'})
        self.assertNotEqual(a['canonical_id'], c['canonical_id'])
        self.assertEqual(sorted(len(r['source_aliases']) for r in registry.to_dict()['resources']), [1, 2])
        registry.validate()

    def test_different_payload_and_uncertainty_do_not_merge(self):
        registry = CanonicalRegistry()
        a = resource(registry)
        self.assertNotEqual(a['canonical_id'], resource(registry, 'b', content_sha256=sha('other'))['canonical_id'])
        u = resource(registry, 'u', equivalence='unique')
        v = resource(registry, 'v', equivalence='unique')
        self.assertNotEqual(u['canonical_id'], v['canonical_id'])

    def test_complete_materials_ignore_only_runtime_identity(self):
        raw = {'name': 'a', 'mapTo': 'a', 'Stages': [{'baseColorMap': 'canonical_tex'}],
               'translucent': False, 'groundType': 'ASPHALT', 'version': 1.5}
        other = dict(copy.deepcopy(raw), name='b', mapTo='b')
        self.assertEqual(material_semantics(raw), material_semantics(other))
        other['Stages'][0]['opacityMap'] = None
        self.assertNotEqual(material_semantics(raw), material_semantics(other))
        other['Stages'][0].pop('opacityMap')
        other['Stages'].append({})
        self.assertNotEqual(material_semantics(raw), material_semantics(other))

    def test_semantically_identical_renamed_materials_share_and_opacity_variant_does_not(self):
        registry = CanonicalRegistry()
        texture = resource(registry)['canonical_id']
        base = dict(resource_type='material', semantics={'Stages': [{'baseColorMap': texture}]},
                    dependencies={'Stages[0].baseColorMap': texture}, equivalence='semantic',
                    evidence={'complete_semantics': True}, extension='.materials.json')
        a = resource(registry, 'mat_a', **base)
        b = resource(registry, 'mat_b', **dict(base, content_sha256=sha('different JSON identity')))
        self.assertEqual(a['canonical_id'], b['canonical_id'])
        variant = copy.deepcopy(base)
        variant['semantics']['Stages'][0]['opacityMap'] = texture
        variant['dependencies']['Stages[0].opacityMap'] = texture
        c = resource(registry, 'mat_c', **variant)
        self.assertNotEqual(a['canonical_id'], c['canonical_id'])
        bad = dict(base, evidence={})
        with self.assertRaisesRegex(ValueError, 'complete material'):
            resource(registry, 'bad', **bad)

    def test_dependency_identity_changes_semantics_and_unresolved_fails(self):
        registry = CanonicalRegistry()
        a = resource(registry)['canonical_id']
        b = resource(registry, 'b', content_sha256=sha('second'))['canonical_id']
        m1 = resource(registry, 'm1', resource_type='material', dependencies={'map': a})
        m2 = resource(registry, 'm2', resource_type='material', dependencies={'map': b})
        self.assertNotEqual(m1['canonical_id'], m2['canonical_id'])
        with self.assertRaisesRegex(ValueError, 'resolve'):
            resource(registry, 'broken', dependencies={'map': 'missing'})

    def test_same_source_identity_cannot_be_silently_reassigned(self):
        registry = CanonicalRegistry()
        original = resource(registry)
        self.assertEqual(original, resource(registry))
        with self.assertRaisesRegex(ValueError, 'migration'):
            resource(registry, content_sha256=sha('changed'))
        self.assertEqual(len(registry.sources), 1)
        self.assertEqual(len(registry.resources), 1)

    def test_deterministic_import_order_and_persistent_extension(self):
        a, b = CanonicalRegistry(), CanonicalRegistry()
        for stage in ('a', 'b', 'c'):
            resource(a, stage)
        for stage in ('c', 'b', 'a'):
            resource(b, stage)
        self.assertEqual(canonical_bytes(a.to_dict()), canonical_bytes(b.to_dict()))
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / 'registry.json'
            a.save(path)
            before = path.read_bytes()
            loaded = CanonicalRegistry.load(path)
            loaded.save(path)
            self.assertEqual(before, path.read_bytes())
            ids = set(loaded.resources)
            resource(loaded, 'd', content_sha256=sha('new'))
            self.assertTrue(ids <= set(loaded.resources))
            loaded.save(path)
            self.assertEqual(loaded.to_dict(), CanonicalRegistry.load(path).to_dict())

    def test_source_qualified_identity_and_invalid_inputs(self):
        self.assertNotEqual(source_id(sha('a'), 'a.dae', 'same'), source_id(sha('b'), 'a.dae', 'same'))
        self.assertNotEqual(source_id(sha('a'), 'a.dae', 'x'), source_id(sha('a'), 'a.dae', 'y'))
        for path in ('../escape', '/absolute', 'a//b', 'a/./b', 'C:/bad', 'a\\b'):
            with self.assertRaises(ValueError):
                source_id(sha('a'), path)
        for kwargs in ({'archive_sha256': 'bad'}, {'extension': '/../x'},
                       {'resource_type': 'bad/type'}, {'context': {}},
                       {'semantics': {'nan': float('nan')}}):
            with self.assertRaises(ValueError):
                resource(CanonicalRegistry(), **kwargs)

    def test_unknown_version_tampering_and_split_history_rejected(self):
        registry = CanonicalRegistry()
        resource(registry)
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / 'r.json'
            for mutate in (lambda d: d.update(schema_version=999),
                           lambda d: d['resources'][0]['semantics'].update(context={'bad': True}),
                           lambda d: d.update(split_history=[{'proposed': 'split'}])):
                data = registry.to_dict()
                mutate(data)
                path.write_text(json.dumps(data), encoding='utf-8')
                with self.assertRaises(ValueError):
                    CanonicalRegistry.load(path)

    def test_actual_carg_source_semantics_and_texture_equivalence(self):
        from p21b_material import read_consumer
        source_root = Path(__file__).resolve().parents[2] / 'Initial D The Arcade Map Ports'
        if not all((source_root / p).exists() for p in
                   ('gameproject_akina_day_dry.zip', 'gameproject_akagi.zip')):
            self.skipTest('Private pilot ZIPs not locally supplied')
        registry = CanonicalRegistry()
        materials = {}
        texture_aliases = 0
        for pilot in ('akina', 'akagi'):
            consumer = read_consumer(source_root, pilot)
            definition = copy.deepcopy(consumer['definition'])
            deps = {}
            for texture in consumer['textures']:
                canonical = registry.register(resource_type='texture',
                    archive_sha256=consumer['archive_sha256'], virtual_path=texture['member'],
                    content_sha256=texture['payload_sha256'], semantics={'payload_format': 'DDS'},
                    context={'interpretation': texture['field'], 'encoding': 'unchanged source'},
                    extension='.dds')
                texture_aliases += 1
                role = 'Stages[%d].%s' % (texture['layer'], texture['field'])
                deps[role] = canonical['canonical_id']
                definition['Stages'][texture['layer']][texture['field']] = canonical['canonical_id']
            materials[pilot] = registry.register(resource_type='material',
                archive_sha256=consumer['archive_sha256'], virtual_path=consumer['material_member'],
                original_name=consumer['definition']['name'], content_sha256=consumer['material_member_sha256'],
                semantics=material_semantics(definition), dependencies=deps,
                equivalence='semantic', evidence={'complete_semantics': True}, extension='.materials.json')
        self.assertEqual(texture_aliases, 7)
        self.assertEqual(sum(r['resource_type'] == 'texture' for r in registry.resources.values()), 4)
        self.assertNotEqual(materials['akina']['canonical_id'], materials['akagi']['canonical_id'])
        self.assertIn('opacityMap', materials['akina']['semantics']['value']['Stages'][0])
        self.assertNotIn('opacityMap', materials['akagi']['semantics']['value']['Stages'][0])
        registry.validate()


if __name__ == '__main__':
    unittest.main()
