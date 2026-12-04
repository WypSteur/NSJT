"""Runtime plan/evidence tools. This module NEVER launches BeamNG or stages mods.

All writes are report metadata or local evidence copies under the chosen output.
User-data creation and game launches remain an explicit authorization boundary.
"""
import argparse
from collections import Counter
import hashlib
import json
import re
import shutil
from pathlib import Path
import numpy as np
from p1_geometry import parse_dae,apply_transform,load_scene_records
from p1_endpoints import vertical_hits
import zipfile


def sha(path):
    digest=hashlib.sha256()
    with Path(path).open('rb') as stream:
        for block in iter(lambda:stream.read(1024*1024),b''):digest.update(block)
    return digest.hexdigest()


def inside(path,root):
    try:Path(path).resolve().relative_to(Path(root).resolve());return True
    except ValueError:return False


def isolated_path(path,normal,installation):
    p=Path(path).resolve()
    if p==p.parent or inside(p,normal) or inside(normal,p) or inside(p,installation) or inside(installation,p):
        raise ValueError('isolated environment must be disjoint from profile and installation')
    return p


def protected_snapshot(discovery):
    """Hash existing profile settings and control files, never change them."""
    normal=Path(discovery['normal_profile'])
    paths=[Path(discovery['global_ini'])]
    paths += [Path(i['startup_ini']) for i in discovery['installs']]
    if normal.exists():
        paths += list(normal.glob('*.log')) + list(normal.glob('*.json'))
        settings=normal/'settings'
        if settings.exists():paths += [p for p in settings.rglob('*') if p.is_file() and not p.is_symlink()]
    records=[]
    for p in sorted(set(paths)):
        if p.is_file():
            st=p.stat();records.append({'path':str(p.resolve()),'size_bytes':st.st_size,'mtime_ns':st.st_mtime_ns,'sha256':sha(p)})
    return {'status':'Observed','files':records,'registry_userpath_override':discovery.get('registry_userpath_override'),
        'scope':'global INI, installation startup.ini, normal profile root logs/JSON and settings files; not a complete OS write sandbox'}


def sample_midstage(directory,stage):
    """AI fraction selects zone; exact source triangles establish surface point."""
    triangles=[];origins=[]
    with zipfile.ZipFile(Path(directory)/stage['source_archive']) as z:
        records=load_scene_records(z)
        ai=next(r for r in records if r.get('class')=='DecalRoad' and '/airoads/' in r['_member'])
        nodes=np.asarray(ai['nodes'],float)[:,:3]
        dist=np.r_[0,np.cumsum(np.linalg.norm(np.diff(nodes,axis=0),axis=1))]
        def relevant(p):
            return p['primary_road_material'] or any('asphalt' in g.lower() for g in p['groundType'])
        for asset in stage['assets']:
            if not any(relevant(p) for p in asset['primitives']):continue
            parsed=parse_dae(z.read(asset['member']))
            for instance in asset['scene_instances']:
                pmeta=next(p for p in asset['primitives'] if p['geometry_id']==instance['geometry_id'] and p['primitive_index']==instance['primitive_index'] and p['node_path']==instance['node_path'])
                if not relevant(pmeta):continue
                di=next(i for i in parsed['instances'] if i['geometry_id']==instance['geometry_id'] and i['node_path']==instance['node_path'])
                primitive=parsed['geometries'][instance['geometry_id']]['primitives'][instance['primitive_index']]
                world=apply_transform(primitive['triangles'],np.asarray(instance['transform'])@di['matrix'])
                for index,tri in enumerate(world):
                    triangles.append(tri);origins.append({'asset_member':asset['member'],'geometry_id':instance['geometry_id'],
                        'primitive_index':instance['primitive_index'],'node_path':instance['node_path'],'triangle_index':index,
                        'scene':instance['scene'],'material_slot':pmeta['material_slot'],'declared_groundType':pmeta['groundType'],
                        'surface_classification':'primary road slot' if pmeta['primary_road_material'] else 'additional asphalt-labelled source triangle'})
        result=[]
        for fraction in (.25,.5,.75):
            requested=int(np.argmin(abs(dist-dist[-1]*fraction)))
            trials=sorted(range(max(0,requested-8),min(len(nodes),requested+9)),key=lambda i:(abs(dist[i]-dist[-1]*fraction),i))
            near=[];index=requested
            for index in trials:
                seed=nodes[index]
                hits=vertical_hits(np.asarray(triangles),seed[:2])
                near=[h for h in hits if abs(h['point'][2]-seed[2])<20]
                if near:break
            if not near:
                result.append({'sample_id':stage['stage_id']+':mid-'+str(fraction),'status':'Unknown','position_m':None,'reason':'no triangle support'});continue
            hit=min(near,key=lambda h:abs(h['point'][2]-seed[2]))
            result.append({'sample_id':stage['stage_id']+':mid-'+str(fraction),'status':'Observed',
                'position_m':hit['point'].tolist(),'surface_normal_unit':hit['normal'].tolist(),
                'support_origin':origins[hit['triangle_index']],'barycentric':list(map(float,hit['barycentric'])),
                'ai_seed_index':index,'ai_fraction_nomination':fraction,'actual_ai_fraction':float(dist[index]/dist[-1]),
                'requested_ai_index':requested,'nomination_shift_along_ai_m':float(dist[index]-dist[requested]),
                'ai_vertical_offset_m':float(hit['point'][2]-seed[2]),
                'runtime_verified':False})
        return result


def make_plan(discovery,catalog,directory):
    if len(discovery['installs'])!=1:raise ValueError('select exactly one observed installation before planning')
    if discovery.get('running_beamng_processes'):raise ValueError('existing BeamNG process must close before planning an isolated run')
    install=discovery['installs'][0];root=Path(discovery['proposed_isolation_root']);normal=Path(discovery['normal_profile'])
    stages=[]
    for stage in catalog['stages']:
        short='akina' if 'akina' in stage['stage_id'] else 'akagi'
        isolation=isolated_path(root/short,normal,install['install_root'])
        if isolation.exists():raise ValueError('proposed fresh isolation directory already exists; choose new run directory')
        # Installed 0.40.4 -windowed hit setFullScreen=nil in the authorized
        # bootstrap; D3D11 also logged a shader-model failure. New proposals
        # leave display/renderer defaults alone; this is not a proven fix.
        args=[install['executable'],'-userpath',str(isolation),'-notelemetry','-nosubmitcrashreport','-nocmdlistener','-nosteam']
        terminal=[{'sample_id':e['endpoint_id'],'status':'Observed','position_m':e['position_m'],
            'support_origin':e['support_origin'],'runtime_verified':False,'role':'terminal zone; external clearance unknown'} for e in stage['endpoints']]
        stages.append({'stage_id':stage['stage_id'],'source_archive':str((Path(directory)/stage['source_archive']).resolve()),
            'source_sha256':stage['source_sha256'],'isolation_root':str(isolation),'profile_exists':False,
            'bootstrap_argv':args,'baseline_argv':args+['-level',stage['stage_id'],'-vehicle','pickup','-useDefaultPc'],
            'mod_destination':'<observed-effective-userpath>/mods/'+stage['source_archive'],
            'samples':terminal+sample_midstage(directory,stage),
            'run_status':'Not run; authorization required'})
    return {'schema_version':'p2-runtime-plan-1','status':'Proposed','authorization_received':False,
        'version':install['product_version'],'executable_sha256':install['executable_sha256'],
        'normal_profile':str(normal),'stages':stages,
        'authorization_actions':['Create two fresh isolation roots','Launch each root once to main menu and confirm effective userpath from local log, then close normally',
            'Copy one hash-verified original source ZIP to each observed isolated userpath mods directory',
            'Launch each source stage separately with baseline_argv; allow game-authored settings/caches/logs within isolation',
            'Interactively inspect local rendering/contact/barriers and collect local screenshots/logs; source map Lua runs as part of normal loading',
            'Compare protected controls before/after; stop on isolation mismatch or unexpected normal-profile change'],
        'launch_budget':'up to four starts: bootstrap plus baseline for each stage; no connector/coexistence map',
        'baseline_controls':{'vehicle':'stock pickup default configuration; record exact resolved config at runtime','renderer':'record game-selected default after bootstrap; same setting for both sources','traffic':0,'VR':False,
            'graphics_preset':'record observed fresh-profile setting; use same setting for both; not yet measured'},
        'unknowns':['Actual userpath/current layout until first log','Render-disabled field behavior','Material load and physical contact','OS/global bookkeeping isolation beyond documented per-session userpath'],
        'game_launched':False}


def parse_log(text):
    lines=text.splitlines();severities=Counter();issues=Counter();events=[]
    for line in lines:
        match=re.match(r'^\s*[^|]+\|([A-Z])\|([^|]*)\|(.*)$',line)
        severity=match.group(1) if match else 'unparsed'
        severities[severity]+=1
        if severity in ('E','W') or re.search(r'missing|failed|error|warning|nomaterial|no material',line,re.I):
            # Keep message text; only remove time prefix for repeated-log comparison.
            signature=re.sub(r'^\s*[^|]+\|','',line) if match else line
            issues[signature]+=1
        if re.search(r'userpath|user folder|build|version|level|groundtype|groundmodel',line,re.I):
            events.append(line)
    return {'line_count':len(lines),'severity_counts':dict(sorted(severities.items())),
        'issue_counts':dict(sorted(issues.items())),'context_events':events,
        'limitations':['Warnings and keyword matches are leads, not pass/fail decisions','No physical or visual acceptance derived from a clean log']}


def compare_logs(first,second):
    a=first['issue_counts'];b=second['issue_counts']
    return {'new_issue_signatures':sorted(set(b)-set(a)),'removed_issue_signatures':sorted(set(a)-set(b)),
        'count_changes':{key:{'before':a.get(key,0),'after':b.get(key,0)} for key in sorted(set(a)|set(b)) if a.get(key,0)!=b.get(key,0)},
        'acceptance':'Unknown: manual contextual assessment required'}


def compare_protected(first,second):
    a={p['path']:p for p in first['files']};b={p['path']:p for p in second['files']}
    result={'added':sorted(set(b)-set(a)),'removed':sorted(set(a)-set(b)),
        'changed':[key for key in sorted(set(a)&set(b)) if a[key]!=b[key]],
        'registry_observation_changed':first.get('registry_userpath_override')!=second.get('registry_userpath_override')}
    result['unchanged']=not any(result.values())
    return result


def collect_evidence(userpath,output):
    userpath=Path(userpath).resolve();output=Path(output).resolve()
    if inside(output,userpath):raise ValueError('evidence output must not be inside game userpath')
    output.mkdir(parents=True,exist_ok=True);records=[]
    for name in ('beamng.log','beamng-launcher.log'):
        path=userpath/name
        if not path.is_file():continue
        before=path.stat()
        shutil.copyfile(path,output/name)
        after=path.stat()
        summary=parse_log((output/name).read_text(encoding='utf-8',errors='replace'))
        (output/(name+'.summary.json')).write_text(json.dumps(summary,indent=2)+'\n',encoding='utf-8')
        records.append({'name':name,'sha256':sha(output/name),'size_bytes':(output/name).stat().st_size,
            'source_stable_during_copy':before.st_size==after.st_size and before.st_mtime_ns==after.st_mtime_ns,
            'source_hash_matches_copy':sha(path)==sha(output/name)})
    result={'status':'Observed' if records else 'Unknown','files':records,'userpath':str(userpath),
        'note':'No logs found is not a passing runtime test' if not records else 'Collected existing local logs; no game API invoked'}
    (output/'evidence_manifest.json').write_text(json.dumps(result,indent=2)+'\n',encoding='utf-8')
    return result


def main():
    p=argparse.ArgumentParser(description=__doc__);sub=p.add_subparsers(dest='command',required=True)
    plan=sub.add_parser('plan');plan.add_argument('--discovery',type=Path,default=Path('reports/p2/runtime/discovery.local.json'))
    plan.add_argument('--catalog',type=Path,default=Path('reports/p1/pilot_geometry_catalog.json'))
    plan.add_argument('--archives',type=Path,default=Path('../Initial D The Arcade Map Ports'))
    plan.add_argument('--output',type=Path,default=Path('reports/p2/runtime'))
    collect=sub.add_parser('collect');collect.add_argument('userpath',type=Path);collect.add_argument('--output',type=Path,required=True)
    compare=sub.add_parser('compare');compare.add_argument('first',type=Path);compare.add_argument('second',type=Path);compare.add_argument('--output',type=Path,required=True)
    snap=sub.add_parser('snapshot');snap.add_argument('--discovery',type=Path,default=Path('reports/p2/runtime/discovery.local.json'));snap.add_argument('--output',type=Path,required=True)
    protected=sub.add_parser('compare-protected');protected.add_argument('first',type=Path);protected.add_argument('second',type=Path);protected.add_argument('--output',type=Path,required=True)
    args=p.parse_args()
    if args.command=='plan':
        d=json.loads(args.discovery.read_text(encoding='utf-8-sig'));c=json.loads(args.catalog.read_text())
        result=make_plan(d,c,args.archives);args.output.mkdir(parents=True,exist_ok=True)
        (args.output/'launch_plan.local.json').write_text(json.dumps(result,indent=2)+'\n',encoding='utf-8')
        (args.output/'protected_before.local.json').write_text(json.dumps(protected_snapshot(d),indent=2)+'\n',encoding='utf-8')
        print('Prepared plan only; no user-data directories created, mods copied or game launched. Samples:',sum(len(s['samples']) for s in result['stages']))
    elif args.command=='collect':print(json.dumps(collect_evidence(args.userpath,args.output),indent=2))
    elif args.command=='snapshot':
        result=protected_snapshot(json.loads(args.discovery.read_text(encoding='utf-8-sig')))
        args.output.parent.mkdir(parents=True,exist_ok=True);args.output.write_text(json.dumps(result,indent=2)+'\n')
        print('Read-only protected-file snapshot written.')
    else:
        fn=compare_protected if args.command=='compare-protected' else compare_logs
        result=fn(json.loads(args.first.read_text()),json.loads(args.second.read_text()))
        args.output.parent.mkdir(parents=True,exist_ok=True);args.output.write_text(json.dumps(result,indent=2)+'\n')
        print('Compared available log evidence; physical behavior remains unverified.')


if __name__=='__main__':main()
