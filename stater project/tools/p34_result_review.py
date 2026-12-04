"""Review consumed P34 evidence into a NEW directory; never launch or repair it."""
import argparse
import importlib
import json
from pathlib import Path
import shutil
import zipfile

import p34_runtime as r
from p31_native_health import scene_failures


def records(text, marker):
    return [json.loads(line.split(marker, 1)[1]) for line in text.splitlines()
            if marker in line and '|GELua.nsjtP34Terrain.P34|' in line]


def yaw_agrees(observation, contract, tolerance=1e-5):
    columns = observation['transform']['columns'][:3]
    expected = contract['rotation_matrix']
    # Scene rotationMatrix is serialized as three basis columns.
    return max(abs(columns[i][j] - expected[i][j])
               for i in range(3) for j in range(3)) <= tolerance


def recover(output):
    output = Path(output)
    if output.exists():
        raise ValueError('New review directory required; preserve prior evidence')
    if output.resolve().parent != r.EVIDENCE:
        raise ValueError('Review must be a separate evidence sibling')
    p = r.load(r.PLAN)
    session = Path(p['sessions']['Diagnostic'])
    retained = r.fingerprints(sorted(f for f in session.rglob('*') if f.is_file()))
    r.scope(p)
    r.validate_discovery(r.load(session/'discovery_after.local.json'))
    before = r.load(session/'protected_before.local.json')
    after = r.load(session/'protected_after.local.json')
    current = r.protected_snapshot(r.load(session/'discovery_after.local.json'))
    r.assert_protected(r.load(p['reviews']['Bootstrap']['protected_snapshot']), before, p['allowed_identical_byte_ini'])
    r.assert_protected(before, after, p['allowed_identical_byte_ini'])
    r.assert_protected(after, current, p['allowed_identical_byte_ini'])
    assert p['launch_budget'] == {'Bootstrap': 0, 'Diagnostic': 0}
    assert not any(p['authorization'].values())
    assert r.sha(p['package']['destination']) == p['package']['sha256']
    assert r.sha(p['logger']['destination']) == p['logger']['sha256']
    assert {v.name for v in (r.PROFILE/'current/mods').iterdir()} == {'db.json', 'nsjt_p34_terrain.zip'}
    assert r.sha(session/'runtime/beamng.log') == r.sha(r.PROFILE/'current/beamng.log')
    closure = r.load(session/'closure.local.json')
    assert closure['ExitCode'] == 0 and closure['Failure'] is None
    text = r.read_runtime_log(session/'runtime/beamng.log')
    observations = records(text, 'P34_OBSERVATION|')
    views = records(text, 'P34_VIEW|')
    assert len(observations) == 9 and len(views) == 4
    assert 'P34_CAPTURE_COMPLETE|' in text and 'P34_STOP|' not in text
    with zipfile.ZipFile(p['package']['path']) as z:
        contract = json.loads(z.read('levels/not_so_japan_toge/p34_contract.json'))
    terrain = {o['name']: o for o in observations if o['kind'] == 'terrain'}
    assert set(terrain) == {t['name'] for t in contract['terrains']}
    comparisons = [{'name': c['name'], 'variant': c['kind'],
                    'submitted_matrix_retained': yaw_agrees(terrain[c['name']], c),
                    'expected_position_m': c['position_m'],
                    'native_position_m': terrain[c['name']]['transform']['position']}
                   for c in contract['terrains']]
    # Diagnose the frozen collector without running its mutating collect branch.
    health = importlib.import_module('p31_native_health')
    collector_symbol_available = callable(getattr(health, 'classify_mission_load', None))
    output.mkdir()
    screenshots = []
    for f in sorted((r.PROFILE/'current/screenshots').rglob('*.png')):
        r.assert_plain(f)
        target = output/'screenshots'/f.relative_to(r.PROFILE/'current/screenshots')
        target.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(f, target)
        screenshots.append({'source': str(f), 'path': str(target), 'sha256': r.sha(target)})
    r.dump(output/'observations.local.json', observations)
    r.dump(output/'views.local.json', views)
    r.dump(output/'screenshots.local.json', screenshots)
    r.dump(output/'protected_current.local.json', current)
    r.check_retention(retained)
    result = {'schema': 'nsjt-p34-supplemental-review/1', 'native_exit_code': closure['ExitCode'],
              'capture_records': len(observations), 'view_requests': len(views), 'screenshots': len(screenshots),
              'terrain_comparisons': comparisons, 'native_scene_failures': scene_failures(text),
              'frozen_collector_symbol_available': collector_symbol_available,
              'frozen_closure': closure, 'frozen_session_unchanged': True,
              'source_accepted_pins_verified': len(p['sources_and_accepted']),
              'protected_files_verified': len(current['files']),
              'terrain_yaw_acceptance': 'Failed: submitted yaw not retained in observed transforms',
              'terrain_collision_acceptance': 'Unknown: ray controls do not discriminate footprints',
              'visual_footprint_acceptance': 'Unknown: inspect images; view requests are not camera readback',
              'further_launch_authorized': False, 'staged_or_launched': False}
    r.dump(output/'frozen_session_manifest.local.json', retained)
    r.dump(output/'review.local.json', result)
    return result


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('output', type=Path)
    print(json.dumps(recover(parser.parse_args().output)))
