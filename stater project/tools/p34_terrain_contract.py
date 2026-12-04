"""Offline, version-specific native-terrain placement gate. Never repairs assets."""
import argparse
import json
from pathlib import Path

import p34_runtime as runtime
from p32_placement import validate

ROOT = Path(__file__).resolve().parents[1]
REVIEW = runtime.EVIDENCE/'recovery_diagnostic01'
SPATIAL = ROOT/'reports/p25_spatial01/spatial.local.json'


def _derive():
    """Reconstruct every contract field from the fixed retained evidence paths."""
    plan = runtime.load(runtime.PLAN)
    review = runtime.load(REVIEW/'review.local.json')
    observations = runtime.load(REVIEW/'observations.local.json')
    if (review['terrain_yaw_acceptance'] != 'Failed: submitted yaw not retained in observed transforms'
            or review['native_exit_code'] != 0):
        raise ValueError('This contract requires the exact reviewed P34 result')
    terrains = [o for o in observations if o['kind'] == 'terrain']
    if len(terrains) != 4:
        raise ValueError('Incomplete terrain evidence')
    spatial = runtime.load(SPATIAL)
    separation = {}
    for stage in ('akina', 'akagi'):
        row = spatial['stages'][stage]
        plane = row['terrain_conservative_256_cell_extent']
        road = row['retained_static_categories']['primary_semantic_road_surface']
        separation[stage] = {
            'terrain_min_y_m': plane['min_xyz'][1],
            'primary_road_max_y_m': road['max_xyz'][1],
            'source_y_separation_m': plane['min_xyz'][1]-road['max_xyz'][1],
            'scope': 'Retained source-relative road category bounds; not every source object or native contact',
        }
    pins = [REVIEW/n for n in ('review.local.json', 'observations.local.json', 'independent_qa.local.json')]
    pins += [SPATIAL, Path(plan['sessions']['Diagnostic'])/'runtime/beamng.log']
    result = {
        'schema': 'nsjt-native-terrain-contract/1', 'engine_sha256': plan['executable_sha256'],
        'engine_version': plan['version'], 'observed_stages': ['akina', 'akagi'],
        'inputs': runtime.fingerprints(pins),
        'native_json_nonzero_yaw': 'Rejected: not retained in actual native transforms',
        'native_post_registration_setter_yaw': 'Unknown: not tested',
        'terrain_collision': 'Unknown: P34 ray controls did not discriminate footprints',
        'terrain_visual_footprint': 'Unknown: no effective overhead camera evidence',
        'uniform_height_layer_orientation': 'Unknown: source samples cannot discriminate',
        'road_terrain_separation': separation,
        'default_witnesses': [o for o in observations if o['kind'] == 'default_witness'],
        'full_world_runtime_ready': False, 'source_or_layout_modified': False,
        'policy': 'Reject unsupported nonzero native TerrainBlock yaw. Do not zero stage yaw or replace terrain implicitly.',
    }
    return result


def record(output):
    output = Path(output)
    if output.exists():
        raise ValueError('Fresh contract directory required')
    runtime.assert_plain(output)
    runtime.scope(runtime.load(runtime.PLAN))
    result = _derive()
    output.mkdir(parents=True)
    runtime.dump(output/'contract.json', result)
    return result


def gate(placements, contract):
    """Returns explicit blockers; transform suitability is not native acceptance."""
    if (contract.get('schema') != 'nsjt-native-terrain-contract/1'
            or contract.get('engine_sha256') != runtime.EXE_SHA256
            or contract.get('native_json_nonzero_yaw') != 'Rejected: not retained in actual native transforms'):
        raise ValueError('Unknown or incompatible terrain contract')
    if contract != _derive():
        raise ValueError('Exact reviewed evidence identities and derived facts required')
    if set(placements) != {'akina', 'akagi'}:
        raise ValueError('Evidence covers exactly the two pilot stages')
    blocked = []
    for stage, placement in placements.items():
        validate(placement)
        # No fuzzy angular tolerance may silently turn a real yaw into zero.
        if placement['yaw_degrees'] != 0:
            blocked.append({'stage': stage, 'yaw_degrees': placement['yaw_degrees'],
                            'reason': 'Native TerrainBlock yaw not retained in reviewed scene-load path'})
    return {'schema': 'nsjt-native-terrain-placement-gate/1',
            'can_emit_native_terrain_transforms': not blocked, 'blockers': blocked,
            'full_world_runtime_ready': False,
            'remaining_native_limits': ['Terrain collision', 'Visual footprint', 'Other complete-world acceptance'],
            'placement_changed': False, 'asset_rebuilt': False, 'staged_or_launched': False}


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest='command', required=True)
    rec = sub.add_parser('record');rec.add_argument('output', type=Path)
    check = sub.add_parser('check');check.add_argument('contract', type=Path);check.add_argument('placements', type=Path)
    args = parser.parse_args()
    result = record(args.output) if args.command == 'record' else gate(runtime.load(args.placements), runtime.load(args.contract))
    print(json.dumps(result))
    if args.command == 'check' and not result['can_emit_native_terrain_transforms']:
        raise SystemExit(2)
