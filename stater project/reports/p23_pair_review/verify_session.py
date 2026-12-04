"""Recheck frozen road Pair runtime evidence; no launch/stage/profile write.

Mechanical checks cannot establish human driving behavior or every draw call.
Human observations and independent screenshot review are separate evidence.
"""
import argparse
import json
from pathlib import Path
import re
import sys

ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT/'tools'))
from p21_probe import sha,dump
from p21_runtime import load,read_runtime_log
from p21b_runtime import assert_protected
from p2_runtime import protected_snapshot
import p23_runtime as runtime
from p23_roads import verify

LOG='ee7901e29b6ee81a7727428ab3ad4c48a04e1fa9da9b756de7d014292bef542a'


def review():
    p=load(runtime.EVIDENCE/'plan.local.json');s=Path(p['sessions']['Pair'])
    current=Path(p['effective_userpath']);checks={}
    def check(name,value):
        checks[name]=bool(value)
        if not value:raise ValueError('Pair review failed: '+name)
    c=load(s/'closure.local.json');exit=load(s/'exit.local.json');launch=load(s/'launch.local.json')
    integrity=load(s/'integrity_closure.local.json')
    check('exit0_clean_collection',c['Launched'] is True and c['ExitCode']==exit['ExitCode']==0 and not c['Failure'] and not c['CollectionErrors'])
    check('native_context',launch['Args']==p['argv'] and launch['Executable']==p['executable'] and launch['WorkingDirectory']==p['cwd'])
    check('all_three_starts_consumed_disabled',all(p['authorization'][k] is False and p['launch_budget'][k]==0 for k in ['Bootstrap','Control','Pair']))
    check('conditional_approval',load(runtime.EVIDENCE/'authorization.local.json')['answer']=='Approve Bootstrap + conditional Control and Pair' and p['reviews']['Control']['verified'] is True and all(p['reviews']['Control']['human_acceptance'].values()))
    check('source13_unchanged',runtime.source_check(p['source_archives'])==13)
    runtime.check_history_engine(p['retention'],p['engine_code']);checks['history2441_engine21_match']=True
    runtime.check_toolchain(p['toolchain']);checks['toolchain173_match']=True
    runtime.validate_stock_vehicle(p['stock_vehicle']);checks['installed_stock_vehicle_unchanged']=True
    d=load(runtime.EVIDENCE/'pair_review_discovery.local.json')
    check('no_game_process',not d['running_beamng_processes'])
    fresh=protected_snapshot(d)
    before=load(s/'protected_before.local.json');after=load(s/'protected_after.local.json')
    for a,b in [(load(p['reviews']['Control']['protected_snapshot']),before),(before,after),(after,fresh)]:
        assert_protected(a,b,p['allowed_identical_byte_ini'])
    check('protected35_contents_registry',len(fresh['files'])==35)
    index={r['path']:r for r in before['files']}
    changed=[r['path'] for r in after['files'] if r['mtime_ns']!=index[r['path']]['mtime_ns']]
    check('only_allowed_identical_byte_timestamp',set(changed)<={p['allowed_identical_byte_ini']})
    check('control_log_preserved',sha(s/'previous_runtime_preserved/beamng.log')==p['reviews']['Control']['log_sha256']==sha(Path(p['sessions']['Control'])/'runtime/beamng.log'))
    check('control_zip_archived_exact_outside_mods',sha(runtime.archived_control(p))==p['packages']['Control']['sha256']==runtime.PINS['Control'] and not runtime.archived_control(p).resolve().is_relative_to((current/'mods').resolve()))
    check('frozen_current_log_match',sha(s/'runtime/beamng.log')==sha(current/'beamng.log')==LOG)
    log=read_runtime_log(s/'runtime/beamng.log')
    check('isolation_version_renderer',re.findall(r'Virtual Filesystem: user path: (.*?) \(Command line',log)==[str(current)+'\\'] and 'v 0.40.5.0 - x64 - build 302427' in log and 'd3d12 render initialized' in log)
    check('suppression_context',all(x in log for x in ['Steam not in use','SaveData cloud sync status: inactive','Command listener disabled']))
    level='/levels/japan_p23_roads/main.level.json'
    check('one_level_load_end',[x.strip() for x in re.findall(r'\|GELua.levelLoading\| Level loaded: (.*)',log)]==[level] and ('*** Level ended: '+level) in log)
    check('no_shape_fallback_errors',all(x not in log for x in ['Collada Shape error','Failed to load Collada shape','Unable to load shape','[NO-MATERIAL]','NoMesh']))
    database=runtime.assert_mods(p,'Pair');checks['only_pinned_pair_active']=True
    check('integrity_closure_pass',not integrity['errors'] and integrity['source_archives']==13 and integrity['retention_and_engine'] is True and integrity['toolchain'] is True)
    actual=verify(p['build'])
    check('existing_both_packages_verify',all(actual[k.lower()]['package_sha256']==runtime.PINS[k] for k in ['Control','Pair']))
    build=Path(p['build'])/'pair';meta=load(build/'manifest.json')
    scene=[load_line for file in (build/'levels').rglob('items.level.json') for load_line in [json.loads(x) for x in file.read_text().splitlines() if x.strip()]]
    check('packaged_only_four_source_shapes_no_floor',len([x for x in scene if x['class']=='TSStatic'])==4 and {x['class'] for x in scene}<={'SimGroup','TSStatic','LevelInfo','ScatterSky','SpawnSphere'} and meta['terrain_or_floor'] is False and meta['diagnostic_visibility_instances'] is False)
    definitions={r['generated']['name']:r for r in meta['materials']}
    events={k:[] for k in ['P23_ROADS_CONSUMER','P23_ROADS_DEFINITION']}
    for line in log.splitlines():
        for k in events:
            if '|GELua.'+k+'|' in line:events[k].append({'log_seconds':float(line.split('|')[0]),'data':json.loads(line.split('|',3)[3])})
    check('four_consumer_seven_definition_records',len(events['P23_ROADS_CONSUMER'])==4 and len(events['P23_ROADS_DEFINITION'])==7)
    native_mats={e['data']['name']:e['data'] for e in events['P23_ROADS_DEFINITION']}
    texture_uses=0
    for name,row in definitions.items():
        m=native_mats[name];expected=row['generated']
        check('material_'+row['source_name'],not m.get('inspectionError') and m.get('unresolved') is not True and m['definitionFile']=='/'+row['output'] and m['mapTo']==name and m['autoGenerated'] is False and m['groundType']==expected.get('groundType',''))
        for layer in range(4):
            for field in ['baseColorMap','normalMap','roughnessMap','opacityMap']:
                target=expected['Stages'][layer].get(field,'');observed=m['layers'][str(layer)][field]
                if target!=observed['reference'] or (target and observed['compiledExists'] is not True):raise ValueError('Texture reference/resolution differs')
                texture_uses+=bool(target)
    check('thirtyseven_texture_occurrences_resolve',texture_uses==37)
    for event in events['P23_ROADS_CONSUMER']:
        row=next(x for x in meta['instances'] if x['generated']['name']==event['data']['name']);r=event['data']
        expected_slots=next(x['slot_map'] for x in meta['meshes'] if x['role']==row['role'] and x['pilot']==row['pilot'])
        check('consumer_'+row['pilot']+'_'+row['role'],not r.get('inspectionError') and r['shapeName']==row['generated']['shapeName'] and r['collisionType']==row['generated']['collisionType'] and r['skin']=='' and set(r['targets'])==set(expected_slots.values()) and {m['name'] for m in r['materials']}==set(expected_slots.values()) and all(m==native_mats[m['name']] for m in r['materials']))
    vehicle_lines=[line for line in log.splitlines() if "|I|spawn| Spawning object 'vivace' with config: "+p['stock_vehicle']['configuration'] in line]
    manager_lines=[line for line in log.splitlines() if '|GELua.core_vehicle_manager.vehicleLoader|' in line and p['stock_vehicle']['configuration'] in line]
    check('actual_stock_config_spawn_manager',len(vehicle_lines)==1 and len(manager_lines)==1)
    captures=load(s/'screenshots.local.json');baseline=load(s/'screenshots_before.local.json')
    old_captures=load(Path(p['sessions']['Control'])/'screenshots.local.json')
    check('five_control_captures_retained_baseline',len(baseline)==5 and {r['sha256'] for r in baseline}=={r['sha256'] for r in old_captures} and all(sha(r['path'])==r['sha256'] for r in baseline))
    check('seven_new_hash_verified_pair_captures',len(captures)==7 and all(sha(r['source'])==sha(r['copy'])==r['sha256']==r['copy_sha256'] for r in captures) and not ({r['sha256'] for r in captures}&{r['sha256'] for r in baseline}))
    errors=[line for line in log.splitlines() if re.match(r'^\s*[\d.]+\|E\|',line)]
    warnings=[line for line in log.splitlines() if re.match(r'^\s*[\d.]+\|W\|',line)]
    check('all_errors_known_preview_only',len(errors)==8 and all('_preview.png' in x or 'Error: Failed to load image' in x for x in errors))
    return {'status':'Verified Pair native import/material/collision fields/integrity; human driving verdict separate',
        'checks':checks,'errors':[],'launch':launch,'exit':exit,'log_sha256':LOG,'log_bytes':(s/'runtime/beamng.log').stat().st_size,
        'record_counts':{k:len(v) for k,v in events.items()},'texture_occurrences':texture_uses,'severity_errors':errors,'warnings':warnings,
        'protected_mtime_changes':changed,'mod_database_stat_size':database['japan_p23_roads']['stat']['filesize'],'actual_pair_zip_bytes':(current/'mods/japan_p23_roads.zip').stat().st_size,'mod_database_metadata_note':'stat retains old Control size; actual file hash and native 4-consumer/7-definition records establish mounted Pair, no database repair performed','actual_vehicle':{'model':'vivace','configuration':p['stock_vehicle']['configuration'],'source':'installed-stock','native_spawn_lines':vehicle_lines,'native_manager_lines':manager_lines},
        'named_tire_ground_model':'Unknown; runtime Material.groundType verified only','exact_physical_equivalence':'Unknown',
        'road_material_draw_scope':'Definitions and targets verified; textured road/marking appearance needs actual PNG review, not every draw-call identity proof',
        'no_launch_staging_or_profile_write_by_coordinator':True},events


if __name__=='__main__':
    parser=argparse.ArgumentParser();parser.add_argument('--write',action='store_true');args=parser.parse_args()
    result,events=review()
    if args.write:
        for name,value in [('verification.local.json',result),('runtime_probe.local.json',events)]:
            target=Path(__file__).resolve().parent/name
            if target.exists():raise ValueError('Review exists; preserve')
            dump(target,value)
    print(json.dumps({'status':result['status'],'checks':len(result['checks']),'counts':result['record_counts'],
        'texture_occurrences':result['texture_occurrences'],'vehicle':result['actual_vehicle']['configuration'],
        'road_contact':'Human observation separate; no automatic pass','log_sha256':LOG},indent=2))
