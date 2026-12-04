"""Actual environment generator behavior; synthetic terrain is labelled as such."""
import copy
import hashlib
import json
from pathlib import Path
import sys
import tempfile
import unittest

import numpy as np
from shapely.geometry import Point, box, shape

sys.path.insert(0, str(Path(__file__).resolve().parents[1]/'tools'))
import p40_environment as env


def flat_reference(xy, code=500, slope=3.):
    """Synthetic terrain adapter, no BeamNG/native contact claim."""
    xy = np.asarray(xy)
    n = len(xy)
    return {'z': np.ones(n)*42., 'normal': np.tile([0., 0., 1.], (n, 1)),
            'slope_degrees': np.ones(n)*slope, 'landuse_code': np.full(n, code),
            'source_lonlat': xy*.00001+[139., 36.], 'valid': np.ones(n, bool)}


def synthetic_catalog():
    rows = []
    for role, names in {'tree': ['sm_akina_dry_bunaa_001_test', 'sm_akagi_dry_treea01_00_test'],
                        'bush': ['sm_akina_dry_busha_100_test', 'sm_akagi_dry_busha_00_test'],
                        'grass': ['sm_akina_grass_13_test', 'sm_akagi_dry_grassa_00_test']}.items():
        for i, name in enumerate(names):
            key = role+str(i)
            rows.append({'canonical_type': key, 'role': role, 'source_names': [name],
                         'horizontal_radius_m': 1.5 if role == 'tree' else .5,
                         'definition': {'name': key, 'internalName': key, 'shapeFile': '/canonical/'+key+'.dae',
                                        'class': 'TSForestItemData', 'windScale': .8, 'mass': .1}})
    return {'types': rows}


class EnvironmentTests(unittest.TestCase):
    def setUp(self):
        self.domain = box(0, 0, 500, 500)
        self.road = box(240, -100, 260, 600)
        self.protected = box(0, 0, 60, 500)
        self.catalog = synthetic_catalog()
        self.config = {**env.DEFAULT, 'forest_cluster_probability': 1., 'open_cluster_probability': 1.}
        self.zones = env.zones(self.domain, flat_reference, self.road.union(self.protected), self.config)

    def test_native_column_serialization(self):
        serialized = np.array(env.native_column_yaw(90)).reshape(3, 3)
        # A native x basis column must point world +Y after +90 yaw.
        np.testing.assert_allclose(serialized[0], [0, 1, 0], atol=1e-15)
        np.testing.assert_allclose(serialized.T @ np.array([1., 0, 0]), [0, 1, 0], atol=1e-15)
        np.testing.assert_allclose(serialized @ serialized.T, np.eye(3), atol=1e-15)

    def test_actual_clustering_clearance_and_determinism(self):
        args = (self.domain, flat_reference, self.zones, {'features': []}, self.road, self.protected,
                np.empty((0, 2, 3)), self.catalog, self.config)
        first = env.vegetation(*args); second = env.vegetation(*args)
        self.assertGreater(len(first[2]), 20)
        self.assertEqual(env.encoded(first), env.encoded(second))
        for row in first[2]:
            envelope = Point(row['position'][:2]).buffer(row['horizontal_envelope_radius_m'])
            self.assertTrue(self.domain.covers(envelope))
            self.assertFalse(self.road.buffer(2).intersects(envelope))
            self.assertFalse(self.protected.intersects(envelope))
        for alias, definition in first[0].items():
            original = next(a for a in self.catalog['types'] if env.generated_alias(a)[0] == alias)
            expected = copy.deepcopy(original['definition']); expected.update(name=alias, internalName=alias)
            self.assertEqual(definition, expected)
        self.assertTrue(all(r['pos'][2] == 42 and r['ctxid'] == 0 for rows in first[1].values() for r in rows))

    def test_original_full_canopy_bounds_not_origin_only(self):
        original = np.array([[[100., 100., -50.], [400., 400., 100.]]])
        result = env.vegetation(self.domain, flat_reference, self.zones, {'features': []}, self.road,
                                self.protected, original, self.catalog, self.config)
        self.assertGreater(result[3]['rejections'].get('original_forest_envelope', 0), 0)
        for row in result[2]:
            envelope = Point(row['position'][:2]).buffer(row['horizontal_envelope_radius_m']+2)
            self.assertFalse(box(100, 100, 400, 400).intersects(envelope))

    def test_steep_invalid_water_and_field_interiors_reject(self):
        fields = {'features': [{'geometry': {'type': 'Polygon', 'coordinates': [[[0, 0], [500, 0], [500, 500], [0, 500], [0, 0]]]}}]}
        result = env.vegetation(self.domain, flat_reference, self.zones, fields, self.road,
                               self.protected, [], self.catalog, self.config)
        self.assertEqual(result[3]['accepted_count'], 0)
        def invalid(xy):
            r = flat_reference(xy); r['valid'][:] = False; r['z'][:] = np.nan
            return r
        result = env.vegetation(self.domain, invalid, self.zones, {'features': []}, self.road,
                               self.protected, [], self.catalog, self.config)
        self.assertEqual(result[3]['accepted_count'], 0)
        steep = lambda xy: flat_reference(xy, slope=70)
        result = env.vegetation(self.domain, steep, self.zones, {'features': []}, self.road,
                               self.protected, [], self.catalog, self.config)
        self.assertEqual(result[3]['accepted_count'], 0)
        water_zones = env.zones(self.domain, lambda xy: flat_reference(xy, code=1100), box(-20, -20, -10, -10), self.config)
        result = env.vegetation(self.domain, flat_reference, water_zones, {'features': []}, self.road,
                               self.protected, [], self.catalog, self.config)
        self.assertEqual(result[3]['accepted_count'], 0)

    def test_parcels_derived_varied_not_raw_cells(self):
        sampler = lambda xy: flat_reference(xy, code=100, slope=5)
        zones = env.zones(self.domain, sampler, self.road.union(self.protected), self.config)
        parcels = env.agricultural_parcels(zones, sampler, self.road, self.protected, self.config)
        self.assertGreater(len(parcels['features']), 3)
        areas = []
        for f in parcels['features']:
            p = shape(f['geometry']); areas.append(p.area)
            self.assertFalse(f['properties']['is_cadastral_boundary'])
            self.assertFalse(p.intersects(self.road))
            self.assertFalse(p.intersects(self.protected))
            self.assertGreaterEqual(p.area, self.config['parcel_min_area_m2'])
        self.assertGreater(np.std(areas), 100)
        steep = lambda xy: flat_reference(xy, code=100, slope=15)
        self.assertFalse(env.agricultural_parcels(zones, steep, self.road, self.protected, self.config)['features'])
        permitted = box(70, 10, 220, 400)
        restricted = env.agricultural_parcels(zones, sampler, self.road, self.protected, self.config, permitted)
        self.assertTrue(restricted['features'])
        self.assertTrue(all(permitted.covers(shape(f['geometry'])) for f in restricted['features']))

    def test_generated_type_persistent_identity_if_present(self):
        asset = copy.deepcopy(self.catalog['types'][0]); asset['definition']['persistentId'] = 'original-id'
        key, definition = env.generated_alias(asset)
        self.assertNotEqual(definition['persistentId'], 'original-id')
        self.assertEqual(env.generated_alias(asset), (key, definition))
        self.assertEqual(asset['definition']['persistentId'], 'original-id')

    def test_fresh_output_deterministic_manifest_and_alias_partitions(self):
        with tempfile.TemporaryDirectory() as t:
            outputs = [Path(t)/str(i) for i in range(2)]
            before = copy.deepcopy(self.catalog)
            reports = [env.generate(p, self.domain, flat_reference, self.road, self.protected, [],
                                    self.catalog, self.config, {'test_data': 'Synthetic terrain only'}) for p in outputs]
            self.assertEqual(reports[0], reports[1])
            self.assertEqual(self.catalog, before)
            for key, record in reports[0]['files'].items():
                self.assertEqual(hashlib.sha256((outputs[0]/key).read_bytes()).hexdigest(), record['sha256'])
                self.assertEqual((outputs[0]/key).read_bytes(), (outputs[1]/key).read_bytes())
            files = list((outputs[0]/'forest').glob('*.forest4.json'))
            for f in files:
                rows = [json.loads(s) for s in f.read_bytes().splitlines()]
                self.assertTrue(all(r['type'] == f.name.removesuffix('.forest4.json') for r in rows))
            with self.assertRaisesRegex(ValueError, 'Fresh output'):
                env.generate(outputs[0], self.domain, flat_reference, self.road, self.protected, [], self.catalog)

    def test_reject_invalid_adapter_and_bounds(self):
        bad = lambda xy: {**flat_reference(xy), 'normal': np.ones((len(xy), 2))}
        with self.assertRaisesRegex(ValueError, 'sample shape'):
            env.zones(self.domain, bad, self.protected, self.config)
        with self.assertRaisesRegex(ValueError, 'Forest bounds'):
            env.vegetation(self.domain, flat_reference, self.zones, {'features': []}, self.road,
                           self.protected, np.zeros((4, 3)), self.catalog, self.config)
        bad_catalog = copy.deepcopy(self.catalog); bad_catalog['types'].pop()
        with self.assertRaisesRegex(ValueError, 'selected canonical'):
            env.vegetation(self.domain, flat_reference, self.zones, {'features': []}, self.road,
                           self.protected, [], bad_catalog, self.config)

    def test_retained_actual_catalog_and_original_envelopes(self):
        """Actual 35type accepted-world regression, never a native execution."""
        catalog = env.vegetation_catalog()
        self.assertEqual(catalog['type_count'], 35)
        self.assertGreater(sum(a['role'] == 'grass' for a in catalog['types']), 5)
        assets = env._select_assets(catalog)
        self.assertEqual({k: len(v) for k, v in assets.items()}, {'tree': 2, 'bush': 2, 'grass': 2})
        envelopes, evidence = env.original_forest_envelopes(catalog)
        self.assertEqual(envelopes.shape, (69337, 2, 3))
        self.assertEqual(sum(r['count'] for r in evidence), 69337)
        self.assertTrue((envelopes[:, 1] >= envelopes[:, 0]).all())


if __name__ == '__main__':
    unittest.main()
