"""Independent bounded interpretation checks against frozen native evidence.

No game calls, profile operations, archive writes or compiler changes.
"""
from pathlib import Path
import hashlib
import json

ROOT = Path(__file__).resolve().parents[2]
OUT = Path(__file__).parent


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def main():
    obs_path = ROOT / 'reports/p24r_reference_review/observation.local.json'
    old_path = ROOT / 'reports/p24r_environment/evidence.json'
    logger_path = ROOT / 'tools/nsjtP24rTerrainReference.lua'
    log_path = ROOT / 'reports/p24r_runtime01/session_reference01/runtime/beamng.log'
    obs = json.loads(obs_path.read_text(encoding='utf-8-sig'))
    prior = json.loads(old_path.read_text(encoding='utf-8-sig'))
    checks = {}

    def check(name, value):
        checks[name] = bool(value)
        if not value:
            raise AssertionError(name)

    check('original_source_mission', obs['mission'] == '/levels/gameproject_akina_day_dry/main.level.json')
    clouds = {c['sourceName']: c for c in obs['environment']['clouds']}
    check('three_original_clouds_observed', set(clouds) == {'clouds1', 'testclouds1', 'CloudLayer_1'})
    expected_dynamic = {'clouds1': {'cloneOrigin', 'persistentId'},
                        'testclouds1': {'cloneOrigin', 'cubemap0', 'persistentId'},
                        'CloudLayer_1': {'persistentId'}}
    for name, cloud in clouds.items():
        check(name + '_native_class', cloud['found'] and cloud['class'] == {'status': 'Observed', 'value': 'CloudLayer'})
        check(name + '_dynamic_names', set(cloud['dynamicFields']['value']) == expected_dynamic[name])
        for kind in ['staticFields', 'editorFields']:
            names = {r['name'] for r in cloud[kind]['value']}
            check(name + '_' + kind + '_no_dynamic_static_types', not {'cloneOrigin', 'cubemap0'} & names)
        check(name + '_blank_index0_getters_only', all(cloud['fields'][f] == {'status': 'Observed', 'value': ''}
                                                    for f in ['cloneOrigin', 'cubemap0']))
    airplane = obs['environment']['airplanes']['value']
    check('native_track_scan_bounded', airplane['count'] == 3307)
    check('no_exact_registered_match_observed', not airplane['exactMatches'])
    check('audio_not_classified_playback_or_binding', not airplane['provesAudiblePlayback'] and not airplane['provesEmitterBinding'])
    emitter = obs['environment']['airplanesEmitter']
    check('original_sfx_emitter_observed', emitter['found'] and emitter['class']['value'] == 'SFXEmitter')
    check('original_emitter_binding_not_inferred', emitter['trackField']['value'] == '' and not emitter['provesAudiblePlayback'])
    records = {r['record'].get('name', r['member'] + ':' + str(r['line'])): r for r in prior['source_records']}
    check('source_cubemap_literal_retained_in_evidence', records['testclouds1']['record']['cubemap0'] == 'cubemap_ckmorning')
    check('source_clone_literals_retained_in_evidence', records['clouds1']['record']['cloneOrigin'] == 'clouds' and
          records['testclouds1']['record']['cloneOrigin'] == 'clouds1')
    satellite = [r for r in records.values() if 'satview' in json.dumps(r)][0]['record']
    check('satellite_source_disabled_noncollision', satellite['hidden'] is True and satellite['isRenderEnabled'] is False and
          satellite['collisionType'] == 'None')
    check('no_installed_lua_consumers_in_prior_bounded_search', all(not v for v in prior['installed_lua_identifier_matches'].values()))
    controller = (ROOT / 'tools/p24_controller.py').read_text(encoding='utf-8')
    check('project_bigmap_operation_explicitly_disabled', "'bigmap': 'Source exported/bigmap visibility substitution" in controller and
          'context.disabled_operations[operation]' in controller)
    check('logger_index0_limitation_confirmed', "object:getField(field, 0)" in logger_path.read_text(encoding='utf-8'))
    log = log_path.read_text(encoding='utf-8-sig')
    check('native_satellite_import_attempt_logged', 'Importing COLLADA: satview.dae' in log)
    check('exactly_one_native_reference_capture', log.count('|GELua.nsjtP24rTerrainReference.P24R_REFERENCE|') == 1)
    result = {'scope': 'Independent native environment interpretation, no runtime operations',
              'status': 'Verified interpretation constraints; native effects explicitly Unknown',
              'checks': checks, 'passed': sum(checks.values()), 'total': len(checks),
              'evidence_sha256': {str(p.relative_to(ROOT)): sha(p) for p in [obs_path, old_path, logger_path, log_path]},
              'mandatory_geometry_dependency_demonstrated_by_these_unknowns': False,
              'full_source_behavior_accepted': False}
    (OUT / 'checks.json').write_text(json.dumps(result, sort_keys=True, indent=2) + '\n', encoding='utf-8')
    print(json.dumps({'passed': result['passed'], 'total': result['total'], 'output': str(OUT / 'checks.json')}))


if __name__ == '__main__':
    main()
