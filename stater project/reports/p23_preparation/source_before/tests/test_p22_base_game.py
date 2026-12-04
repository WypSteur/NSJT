"""Declared installed closure, without a game process or installation writes."""
import hashlib
import json
from pathlib import Path
import sys
import unittest
from unittest import mock
import zipfile

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'tools'))
import p22_base_game as base


TEMPLATE = Path(r'D:\SteamLibrary\steamapps\common\BeamNG.drive\content\levels\template.zip')


class BaseGameContracts(unittest.TestCase):
    def test_observed_link_shape_and_unknown_fields(self):
        valid = {'path': '/art/special/BNG_sunFlare_3.color.png', 'type': 'normal'}
        self.assertEqual(base._link(json.dumps(valid).encode()), valid)
        for value in [dict(valid, unknown='untraced'), dict(valid, type='other'),
                      dict(valid, path='../outside.color.png'),
                      dict(valid, path='other.dds'), {'path': valid['path']}]:
            with self.subTest(value=value), self.assertRaises(ValueError):
                base._link(json.dumps(value).encode())

    def test_duplicate_json_keys_and_virtual_path_escapes_rejected(self):
        with self.assertRaises(ValueError):
            base._json(b'{"path":"a", "path":"b"}')
        for reference in ('../file', '/a/../file', 'C:/file', r'a\file', '/a//file', ''):
            with self.subTest(reference=reference), self.assertRaises(ValueError):
                base._member(reference)
        self.assertEqual(base._member('/art/file.dds'), 'art/file.dds')

    @unittest.skipUnless(TEMPLATE.exists(), 'Installed private game assets not available')
    def test_real_scope_is_deterministic_and_every_evidence_member_hash_matches(self):
        first = base.inspect(TEMPLATE)
        self.assertEqual(base.inspect(TEMPLATE), first)
        self.assertEqual(first['schema'], 'nsjt-base-game-dependencies-1')
        self.assertEqual(first['template_archive'], str(TEMPLATE.resolve()))
        self.assertEqual(len(first['paths']), 20)
        self.assertEqual(set(first['symbols']), {'BNG_Sky_02_cubemap', 'BNG_SunFlare_3',
                                                'Moon_Glow_Mat', 'nightCubemap', 'SpawnSphereMarker'})
        self.assertEqual(first['symbols']['nightCubemap']['identity'], 'NightCubemap')
        self.assertIn('unverified', first['symbols']['nightCubemap']['case_relation'])
        self.assertEqual(first['symbols']['BNG_SunFlare_3']['identity'], 'BNG_Sunflare_3')
        evidence = first['evidence']
        self.assertEqual(len(evidence), 29)
        self.assertEqual(len({(r['archive'], r['member']) for r in evidence}), len(evidence))
        for item in evidence:
            with zipfile.ZipFile(item['archive']) as archive:
                self.assertEqual(hashlib.sha256(archive.read(item['member'])).hexdigest(), item['sha256'])
        flare = first['paths']['art/special/BNG_sunFlare_3.png']
        self.assertEqual(len(flare['evidence_chain']), 2)
        self.assertTrue(flare['evidence_chain'][0]['member'].endswith('.png.link'))
        self.assertTrue(flare['evidence_chain'][1]['member'].endswith('.color.dds'))
        for path in first['paths'].values():
            self.assertTrue(path['evidence_chain'])
            self.assertTrue(all(item in evidence for item in path['evidence_chain']))

    @unittest.skipUnless(TEMPLATE.exists(), 'Installed private game assets not available')
    def test_unrecognized_material_dependency_and_known_path_substitution_fail_closed(self):
        original = base._json
        for altered_field, altered_value in [('normalMap', '/assets/untracked.png'),
                                             ('colorMap', '/art/sky_gradients/default/gradient_fog.png')]:
            def mutation(data):
                value = original(data)
                if isinstance(value, dict) and 'Moon_Glow_Mat' in value:
                    value['Moon_Glow_Mat']['Stages'][0][altered_field] = altered_value
                return value
            with self.subTest(field=altered_field), mock.patch.object(base, '_json', side_effect=mutation):
                with self.assertRaises(ValueError):
                    base.inspect(TEMPLATE)


if __name__ == '__main__':
    unittest.main()
