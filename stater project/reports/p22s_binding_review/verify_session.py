"""Reproduce completed Binding integrity/telemetry checks; never launch or stage.

Mechanical checks do not replace review of actual screenshots for a rendered
material verdict. Camera samples are aligned to asynchronous screenshot SAVE
events, not asserted to be exact exposure/trigger poses or native LOD readings.
"""
import argparse
import copy
import json
import math
from pathlib import Path
import re
import sys

ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT/'tools'))
from p21_probe import sha,dump
from p21_runtime import load,read_runtime_log,fingerprints
from p21b_runtime import assert_protected
from p2_runtime import protected_snapshot
import p22s_runtime as runtime
import p22s_binding as binding

PIN='37bd17484161fbe9bb2982a57ecd345ab5584ad1123747fdbf6c26334c66f53d'
LOG='7067cda95fe6c73c9ceac73f02fb3c448de1195bb1bc1f6ee824e57208f9e617'


def review():
    p=load(runtime.EVIDENCE/'plan.local.json');s=Path(p['sessions']['Binding'])
    current=Path(p['effective_userpath']);checks={}
    def check(name,value):
        checks[name]=bool(value)
        if not value:raise ValueError('Binding review failed: '+name)
    closure=load(s/'closure.local.json');exit=load(s/'exit.local.json');launch=load(s/'launch.local.json')
    integrity=load(s/'integrity_closure.local.json')
    check('exit0_clean_collection',closure['Launched'] is True and closure['ExitCode']==exit['ExitCode']==0 and not closure['Failure'] and not closure['CollectionErrors'])
    check('exact_native_context',launch['Args']==p['argv'] and launch['Executable']==p['executable'] and launch['WorkingDirectory']==p['cwd'])
    check('both_starts_consumed_disabled',all(x is False for x in p['authorization'].values()) and all(x==0 for x in p['launch_budget'].values()))
    check('approved_scope',load(runtime.EVIDENCE/'authorization.local.json')['answer']=='Approve bootstrap + conditional material diagnostic' and p['reviews']['Bootstrap']['verified'] is True)
    check('source13_unchanged',runtime.source_check(p['source_archives'])==13)
    runtime.check_history_engine(p['retention'],p['engine_code']);checks['retained1758_engine21_match']=True
    runtime.check_toolchain(p['toolchain']);checks['toolchain104_match']=True
    d=load(runtime.EVIDENCE/'binding_review_discovery.local.json')
    check('no_game_running',not d['running_beamng_processes'])
    fresh=protected_snapshot(d)
    before=load(s/'protected_before.local.json');after=load(s/'protected_after.local.json')
    for a,b in [(load(p['reviews']['Bootstrap']['protected_snapshot']),before),(before,after),(after,fresh)]:
        assert_protected(a,b,p['allowed_identical_byte_ini'])
    check('protected35_contents_registry_match',len(fresh['files'])==35)
    index={r['path']:r for r in before['files']}
    timestamps=[r['path'] for r in after['files'] if r['mtime_ns']!=index[r['path']]['mtime_ns']]
    check('only_allowed_identical_byte_timestamp',set(timestamps)<={p['allowed_identical_byte_ini']})
    check('bootstrap_log_preserved',sha(s/'previous_runtime_preserved/beamng.log')==p['reviews']['Bootstrap']['log_sha256']==sha(Path(p['sessions']['Bootstrap'])/'runtime/beamng.log'))
    check('raw_log_frozen_and_current',sha(s/'runtime/beamng.log')==sha(current/'beamng.log')==LOG)
    log=read_runtime_log(s/'runtime/beamng.log')
    check('version_renderer_isolation',re.findall(r'Virtual Filesystem: user path: (.*?) \(Command line',log)==[str(current)+'\\'] and 'v 0.40.5.0 - x64 - build 302427' in log and 'd3d12 render initialized' in log)
    check('suppression_context',all(x in log for x in ['Steam not in use','SaveData cloud sync status: inactive','Command listener disabled']))
    level='/levels/japan_p22_canonical/main.level.json'
    check('single_level_loaded_ended',[x.strip() for x in re.findall(r'\|GELua.levelLoading\| Level loaded: (.*)',log)]==[level] and ('*** Level ended: '+level) in log)
    check('no_native_shape_or_material_fallback_error',all(x not in log for x in ['Collada Shape error','Failed to load Collada shape','Unable to load shape','[NO-MATERIAL]','NoMesh']))
    check('one_pinned_package_only',{x.name for x in (current/'mods').iterdir()}=={'db.json','japan_p22_canonical.zip'} and sha(current/'mods/japan_p22_canonical.zip')==p['package']['sha256']==PIN)
    database=load(current/'mods/db.json')['mods']
    check('only_canonical_mod_active',set(database)=={'japan_p22_canonical'} and database['japan_p22_canonical']['active'] is True and not (current/'levels').exists())
    check('integrity_closure_pass',not integrity['errors'] and integrity['source_archives']==13 and integrity['retention_and_engine'] is True and integrity['toolchain'] is True)
    check('deterministic_build_and_registry',binding.verify(p['build'])['package_sha256']==PIN)
    meta=load(Path(p['build'])/'manifest.json');reference=load(binding.REFERENCE/'manifest.json')
    instances=reference['derivative_instances']+reference['source_control']['instances']
    byname={r['generated']['name']:r for r in instances}
    expected={r['identity']:(r['definition_file'],r['fixture_definition']) for r in meta['overlays']}
    expected['MI_Comn_car_A_00']=(reference['source_control']['material_output'],reference['source_control']['material'])
    events={kind:[] for kind in ['P22S_BINDING_CONSUMER','P22S_BINDING_DEFINITION','P22S_VIEW']}
    for line in log.splitlines():
        for kind in events:
            if '|GELua.'+kind+'|' in line:
                events[kind].append({'log_seconds':float(line.split('|')[0]),'data':json.loads(line.split('|',3)[3])})
    definitions=events['P22S_BINDING_DEFINITION'];consumers=events['P22S_BINDING_CONSUMER'];views=events['P22S_VIEW']
    check('complete_observations',len(definitions)==3 and len(consumers)==6 and len(views)==68)
    colors={r['identity']:'Red' if r['pilot']=='akina' else 'Blue' for r in meta['overlays']};colors['MI_Comn_car_A_00']='White'
    for event in definitions:
        r=event['data'];path,mat=expected[r['name']]
        check('definition_'+r['name'],not r.get('inspectionError') and r['definitionFile']=='/'+path and r['mapTo']==mat['mapTo'] and r['autoGenerated'] is False and r['groundType']=='' and r['layers']['0']['baseColorFactor']==colors[r['name']])
        for layer in range(4):
            for field in ['baseColorMap','normalMap','roughnessMap','opacityMap']:
                value=mat['Stages'][layer].get(field,'');observed=r['layers'][str(layer)][field]
                if observed['reference']!=value or (value and observed['compiledExists'] is not True):
                    raise ValueError('Material texture field/provenance mismatch')
    checks['all11_texture_occurrences_resolve_opacity_absence_retained']=True
    for event in consumers:
        r=event['data'];row=byname[r['name']];pilot=row['pilot']
        identity='MI_Comn_car_A_00' if r['name'].startswith('nsjt_SOURCE_CONTROL') else next(x['identity'] for x in meta['overlays'] if x['pilot']==pilot)
        check('consumer_'+r['name'],not r.get('inspectionError') and r['shapeName']==row['generated']['shapeName'] and r['targets']==[identity] and [m['name'] for m in r['materials']]==[identity] and r['materials'][0]==next(x['data'] for x in definitions if x['data']['name']==identity) and r['collisionType']=='None' and r['skin']=='' and r['instanceColor']=='White' and r['useInstanceRenderData']=='1')
    for event in views:
        r=event['data']
        if r.get('cameraInspectionError') or len(r['targets'])!=6 or not all(math.isfinite(x) for x in r['cameraPositionM'].values()):
            raise ValueError('Camera observation failed')
        for t in r['targets']:
            if t.get('inspectionError') or t['configuredForceDetail']!='-1' or t['instanceColor']!='White' or t['skin']!='':raise ValueError('Target read/setting mismatch')
            a=[r['cameraPositionM'][x] for x in 'xyz'];b=[t['worldBoundsCenterM'][x] for x in 'xyz']
            if abs(math.dist(a,b)-t['cameraToBoundsCenterM'])>1e-6:raise ValueError('Camera distance inconsistent')
            if [t['objectOriginM'][x] for x in 'xyz']!=byname[t['name']]['generated']['position']:raise ValueError('World target position differs')
    check('68_camera_samples_consistent',all(x['data']['sample']==i+1 for i,x in enumerate(views)))
    captures=load(s/'screenshots.local.json');check('five_hash_verified_captures',len(captures)==5 and all(sha(r['source'])==sha(r['copy'])==r['sha256']==r['copy_sha256'] for r in captures))
    matched=[]
    for capture in captures:
        leaf=Path(capture['source']).name
        matches=[line for line in log.splitlines() if '|D|engine::sProcessBitmap| Saved screenshot ' in line and leaf in line]
        if len(matches)!=1:raise ValueError('Screenshot SAVE event missing/ambiguous')
        saved=float(matches[0].split('|')[0]);nearest=min(views,key=lambda e:abs(e['log_seconds']-saved))
        check('camera_match_'+leaf,abs(nearest['log_seconds']-saved)<=0.55)
        matched.append({'capture':capture,'save_log_seconds':saved,'nearest_sample_log_seconds':nearest['log_seconds'],
            'sample_offset_seconds':nearest['log_seconds']-saved,'camera':nearest['data'],
            'limitation':'Nearest1Hz sample to asynchronous SAVE event; actual exposure/trigger pose can differ'})
    errors=[line for line in log.splitlines() if re.match(r'^\s*[\d.]+\|E\|',line)]
    warnings=[line for line in log.splitlines() if re.match(r'^\s*[\d.]+\|W\|',line)]
    end=float(next(line.split('|')[0] for line in log.splitlines() if '*** Level ended:' in line))
    shutdown=[line for line in errors if '|E|d3d12ma|' in line]
    ui=[line for line in errors if line not in shutdown]
    check('all_error_records_classified',len(errors)==15 and len(shutdown)==8 and len(ui)==7 and all(float(x.split('|')[0])>end for x in shutdown) and all('_preview.png' in x or 'Error: Failed to load image' in x for x in ui))
    summary={'status':'Verified runtime integrity/provenance; rendered verdict requires visual review',
        'checks':checks,'errors':[],'launch':launch,'exit':exit,'log_sha256':LOG,'log_bytes':(s/'runtime/beamng.log').stat().st_size,
        'record_counts':{k:len(v) for k,v in events.items()},'severity_errors':errors,'warnings':warnings,
        'classified_error_counts':{'known_selector_preview':7,'late_shutdown_d3d12ma':8},
        'protected_mtime_changes':timestamps,'camera_distance_consistent':True,
        'renderEnabled_getter_limitation':'All6 query false despite6 visible objects. Not a verified draw-state measure; do not infer visibility from this field.',
        'active_native_detail':'Unknown','source_equivalent_visual_acceptance':'Unknown; diagnostic tints are not source-equivalent',
        'no_further_start_authorized':True,'no_launch_staging_or_profile_write_by_coordinator':True}
    return summary,events,matched


if __name__=='__main__':
    parser=argparse.ArgumentParser();parser.add_argument('--write',action='store_true');args=parser.parse_args()
    summary,events,matched=review()
    if args.write:
        out=Path(__file__).resolve().parent
        for path,data in [('verification.local.json',summary),('runtime_probe.local.json',events),('capture_camera_matches.local.json',matched)]:
            if (out/path).exists():raise ValueError('Review output exists; retain without overwrite')
            dump(out/path,data)
    print(json.dumps({'status':summary['status'],'checks':len(summary['checks']),
        'counts':summary['record_counts'],'log_sha256':LOG,'integrity':'Passed','effective_binding':'See independent screenshot review; no pixel verdict from this script'},indent=2))
