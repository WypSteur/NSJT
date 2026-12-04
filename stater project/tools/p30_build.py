"""Bounded connector overlays and stream packaging; never stage or launch.

Only an independently reviewed, obstruction-free candidate can be packaged.
Rejected engineering geometry remains useful but is labelled non-stageable.
"""
from __future__ import annotations
import argparse
import copy
import hashlib
import json
from pathlib import Path
import zipfile
import numpy as np
from p30_backend import generate_connection,object_record,json_bytes
from p30_contracts import fingerprint,make_world_graph
from p30_verification import surface_gate
from p25r_scene import folder_closure,safe_path,sha
from p22_registry import CanonicalRegistry

ROOT=Path(__file__).resolve().parents[1]
BASE=ROOT/'build/p25r_background/release01'
# Accepted hash includes the complete immutable shell-free package.
BASE_SHA='af1f50d1fe49974f175f446c95513f2c25bc805226d59c917e35361ca19d35b7'
REGISTRY_SHA='56da9665c522a09bb765d00e2291a016e913a7f85574f7d028acecc1787270f7'
GROUP_PATH='levels/not_so_japan_toge/main/MissionGroup/items.level.json'

def write_json(path,value):path.write_bytes(json_bytes(value))

def overlay_for(candidate,profile,ports):
    start=next(p for p in ports if p['id']==candidate['from_port'])
    end=next(p for p in ports if p['id']==candidate['to_port'])
    verification,sections=surface_gate(candidate['frames'],start,end,profile)
    geometry=generate_connection(candidate['frames'],profile,candidate['id'])
    files=dict(geometry['files']);name='p30_connections_'+candidate['id']
    group=object_record(name,'SimGroup')
    for row in geometry['scene_records']:row['__parent']=name
    files[GROUP_PATH[:-len('items.level.json')]+name+'/items.level.json']=b''.join(
        json.dumps(r,sort_keys=True,allow_nan=False).encode()+b'\n' for r in geometry['scene_records'])
    with zipfile.ZipFile(BASE/'not_so_japan_toge.zip') as z:
        original=z.read(GROUP_PATH)
        if name.encode() in original:raise ValueError('Connector group already present')
        files[GROUP_PATH]=original.rstrip(b'\r\n')+b'\n'+json.dumps(group,sort_keys=True).encode()+b'\n'
        scene={n:z.read(n) for n in z.namelist() if n.endswith('/items.level.json')}
    scene.update({n:b for n,b in files.items() if n.endswith('/items.level.json')})
    closure=folder_closure(scene)
    if closure['missing_child_files']:raise ValueError('Unclosed generated scene folders')
    return files,geometry,verification,closure

def register_additions(files,candidate,profile):
    """Append project-authored provenance; existing canonical records immutable.

    Registry canonical aliases are audit identities. Explicit runtime bindings
    point to the connector namespace; no accepted canonical path is overwritten.
    """
    registry=CanonicalRegistry.load(BASE/'registry.json')
    old=copy.deepcopy(registry.to_dict());bindings=[]
    design=fingerprint({'candidate':candidate['id'],'profile':profile,'author':'NSJT generated design'})
    material_id=None
    for path,payload in sorted(files.items(),key=lambda item:(not item[0].endswith('materials.json'),item[0])):
        if '/art/generated/' not in path:continue
        is_material=path.endswith('materials.json')
        origin=fingerprint({'project_namespace':'nsjt/connector/material-library','version':1}) if is_material else design
        semantic={'definitions':json.loads(payload)} if is_material else {'role':Path(path).name,'design_candidate':candidate['id']}
        record=registry.register(resource_type='generated_connector_materials' if is_material else 'generated_connector_mesh',archive_sha256=origin,
            virtual_path=path,content_sha256=hashlib.sha256(payload).hexdigest(),
            semantics=semantic,
            dependencies={} if is_material else {'material_definitions':material_id},
            extension=''.join(Path(path).suffixes),runtime_role='project_generated_connector',
            provenance={'origin':'Project-authored algorithmic design; not source archive','private_source_ports':True},
            equivalence='exact',evidence={'generated_payload':True})
        bindings.append({'registry_resource_id':record['canonical_id'],'runtime_path':path,
                         'content_sha256':hashlib.sha256(payload).hexdigest()})
        if is_material:material_id=record['canonical_id']
    updated=registry.to_dict()
    oldres={r['canonical_id']:r for r in old['resources']};newres={r['canonical_id']:r for r in updated['resources']}
    # Source aliases can only change for an existing resource if its exact
    # resource identity is shared; generated_connector is a separate type.
    if any(newres[k]!=r for k,r in oldres.items()):raise ValueError('Accepted registry record changed')
    oldsrc={r['source_id']:r for r in old['sources']};newsrc={r['source_id']:r for r in updated['sources']}
    if any(newsrc[k]!=r for k,r in oldsrc.items()):raise ValueError('Accepted source alias changed')
    registry.validate()
    return registry,bindings

def runtime_gate(candidate,surface,clearance,support,qa,profile=None,geometry_fingerprint=None):
    issues=[]
    if candidate['violations']:issues.append('Alignment constraints fail')
    if surface['violations']:issues.append('Full-width surface/seam constraints fail')
    allowed_clearance=('Verified static envelope clearance','Verified static envelope with bounded retained-source junction contacts')
    if clearance.get('status') not in allowed_clearance:issues.append('Source obstacle clearance not verified')
    if clearance.get('status')==allowed_clearance[1] and (not clearance.get('anticipated_junction_contacts') or clearance.get('unqualified_intersections',True)):
        issues.append('Retained-source junction contact qualification incomplete')
    if support.get('status')!='Verified static generated geometry clearance':issues.append('Full support geometry clearance not verified')
    if any(support.get('checks',{}).get(k) is not True for k in ('support_boundary_clear','closed_pier_volumes_clear','closed_girder_volumes_clear','actual_deck_surface_qualified','fingerprints_match')):
        issues.append('Actual deck/support geometry checks incomplete')
    if any(r.get('candidate_fingerprint')!=fingerprint(candidate) for r in (clearance,support)):issues.append('Clearance evidence does not identify exact candidate')
    if qa.get('verdict')!='Passed' or qa.get('candidate_fingerprint')!=fingerprint(candidate):issues.append('Independent candidate QA missing or mismatched')
    if profile is not None and any(r.get('profile_fingerprint')!=fingerprint(profile) for r in (clearance,support,qa)):issues.append('Evidence does not identify exact build profile')
    if geometry_fingerprint is not None and any(r.get('geometry_fingerprint')!=geometry_fingerprint for r in (support,qa)):issues.append('Evidence does not identify exact generated geometry')
    return issues

def stream_package(path,overlay,original_manifest):
    expected={r['path']:r for r in original_manifest['files']}
    with zipfile.ZipFile(BASE/'not_so_japan_toge.zip') as src,zipfile.ZipFile(path,'x',compression=zipfile.ZIP_DEFLATED,compresslevel=9) as out:
        if set(src.namelist())!=set(expected):raise ValueError('Baseline membership mismatch')
        for name in sorted(set(expected)|set(overlay)):
            safe_path(name);info=zipfile.ZipInfo(name,date_time=(2020,1,1,0,0,0));info.compress_type=zipfile.ZIP_DEFLATED;info._compresslevel=9
            if name in expected:
                h=hashlib.sha256();size=0
                with src.open(name) as f:
                    for b in iter(lambda:f.read(1024*1024),b''):h.update(b);size+=len(b)
                if h.hexdigest()!=expected[name]['sha256'] or size!=expected[name]['size_bytes']:raise ValueError('Accepted member changed: '+name)
            if name in overlay:out.writestr(info,overlay[name],compress_type=zipfile.ZIP_DEFLATED,compresslevel=9)
            else:
                with src.open(name) as f,out.open(info,'w') as target:
                    for b in iter(lambda:f.read(1024*1024),b''):target.write(b)

def verify_repeat(output):
    """Write one owned temporary repeat, prove byte equality, remove only it.

    Historical builds/evidence are never cleanup targets. A mismatching repeat
    remains available for diagnosis and is not deleted.
    """
    output=Path(output).resolve()
    if output.parent!=(ROOT/'build/p30_connector').resolve() or not output.name.startswith('release'):
        raise ValueError('Unexpected repeat scope')
    result=json.loads((output/'build_result.local.json').read_text())
    package=output/'not_so_japan_toge.zip'
    if not result.get('package_created') or sha(package)!=result['package_sha256']:raise ValueError('Pinned first package required')
    report=output/'repeat.local.json';temporary=output/'owned_repeat.tmp.zip'
    if report.exists() or temporary.exists():raise ValueError('Fresh repeat evidence/temporary only')
    overlay={}
    for name,expected in result['overlay_sha256'].items():
        path=output/'overlay'/name
        if sha(path)!=expected:raise ValueError('Frozen overlay changed')
        overlay[name]=path.read_bytes()
    manifest=json.loads((BASE/'manifest.json').read_text())
    stream_package(temporary,overlay,manifest)
    repeated=sha(temporary)
    if repeated!=result['package_sha256'] or temporary.stat().st_size!=package.stat().st_size:raise ValueError('Actual repeat package differs; preserve temporary')
    write_json(report,{'schema':'nsjt-connector-repeat-1','actual_repeat_written':True,
        'package_sha256':repeated,'repeat_package_sha256':repeated,'size_bytes':temporary.stat().st_size,
        'temporary_path':str(temporary),'cleanup_scope':'Only this newly generated exact-byte-equivalent repeat ZIP',
        'historical_files_removed':False})
    # Immediately re-check resolved target and bytes before one-file cleanup.
    if temporary.resolve().parent!=output or temporary.name!='owned_repeat.tmp.zip' or sha(temporary)!=sha(package):raise ValueError('Unsafe repeat cleanup')
    temporary.unlink()
    return json.loads(report.read_text())

def build(output,candidate_path,profile_path,clearance_path=None,support_path=None,qa_path=None,package=False):
    output=Path(output).resolve();allowed=(ROOT/'build/p30_connector').resolve()
    if output.parent!=allowed or output.exists() or not output.name.startswith('release'):raise ValueError('Fresh ignored build/p30_connector/release* required')
    if sha(BASE/'not_so_japan_toge.zip')!=BASE_SHA or sha(BASE/'registry.json')!=REGISTRY_SHA:raise ValueError('Accepted baseline changed')
    candidate=json.loads(Path(candidate_path).read_text());profile=json.loads(Path(profile_path).read_text())
    catalog=json.loads((ROOT/'reports/p30_ports01/catalog.json').read_text())
    ports=[dict(p,**p['world']) for p in catalog['ports']]
    overlay,geometry,surface,closure=overlay_for(candidate,profile,ports)
    registry,bindings=register_additions(overlay,candidate,profile)
    def read(path):return json.loads(Path(path).read_text()) if path else {}
    clearance,support,qa=map(read,(clearance_path,support_path,qa_path))
    geometry_fingerprint=fingerprint(geometry['report']['files'])
    blockers=runtime_gate(candidate,surface,clearance,support,qa,profile,geometry_fingerprint)
    if package and blockers:raise ValueError('Package gate blocked: '+str(blockers))
    output.mkdir(parents=True)
    for name,payload in overlay.items():
        target=output/'overlay'/name;target.parent.mkdir(parents=True,exist_ok=True);target.write_bytes(payload)
    for filename,value in [('candidate.json',candidate),('profile.json',profile),('geometry_report.json',geometry['report']),
        ('surface_verification.json',surface),('folder_closure.json',closure),('registry_bindings.json',bindings),
        ('clearance.json',clearance),('support_clearance.json',support),('independent_qa.json',qa)]:write_json(output/filename,value)
    registry.save(output/'registry.json')
    original=json.loads((BASE/'manifest.json').read_text());revised=copy.deepcopy(original)
    bypath={r['path']:r for r in revised['files']}
    for name,b in overlay.items():bypath[name]={'path':name,'size_bytes':len(b),'sha256':hashlib.sha256(b).hexdigest()}
    revised['files']=[bypath[k] for k in sorted(bypath)]
    revised['generated_scene_records']=closure['scene_records']
    revised['p30_connector']={'candidate':candidate['id'],'base_sha256':BASE_SHA,'blockers':blockers,
        'source_asset_changes':[],'changed_baseline_members':[GROUP_PATH],
        'stage_transforms_unchanged':True,'forest_placements_retained':69337,
        'native_acceptance':'Unknown','runtime_authorized':False}
    write_json(output/'manifest.json',revised)
    built_candidate=copy.deepcopy(candidate)
    built_candidate['feasibility']='StaticQualified_NativePending' if not blockers else 'Blocked'
    built_candidate['geometry_reference']=geometry['scene_records'][0]['shapeName']
    graph=make_world_graph(catalog['stages'],ports,[built_candidate],candidate['id'])
    write_json(output/'world_graph.json',graph)
    result={'schema':'nsjt-connector-build-1','candidate_id':candidate['id'],'candidate_fingerprint':fingerprint(candidate),
        'static_ready':not blockers,'blockers':blockers,'runtime_authorized':False,'package_created':False,
        'profile_fingerprint':fingerprint(profile),'geometry_fingerprint':geometry_fingerprint,
        'overlay_sha256':{k:hashlib.sha256(v).hexdigest() for k,v in sorted(overlay.items())},
        'accepted_baseline_sha256':BASE_SHA,'source_zip_runtime_dependencies':[],
        'unchanged_baseline_members':len(original['files'])-1,'source_canonical_mesh_payloads_unchanged':1355,
        'new_materials':list(__import__('p30_backend').material_definitions()),'native_result':'Unknown',
        'static_geometric_feasibility':built_candidate['feasibility'],
        'retained_source_junction_contacts':clearance.get('anticipated_junction_contacts',[])}
    result['build_fingerprint']=fingerprint({'candidate':fingerprint(candidate),'profile':fingerprint(profile),'geometry':geometry_fingerprint})
    # Pure generation repeated before writing a large package; full ZIP repeat
    # belongs to a package-ready release and cannot bypass any gate.
    repeat=overlay_for(candidate,profile,ports)[0]
    if repeat!=overlay:raise ValueError('Non-deterministic overlay')
    result['repeat_overlay_equal']=True
    if package:
        target=output/'not_so_japan_toge.zip';stream_package(target,overlay,original)
        result.update(package_created=True,package_path=str(target),package_sha256=sha(target),package_bytes=target.stat().st_size,
                      manifest_sha256=sha(output/'manifest.json'),registry_sha256=sha(output/'registry.json'),independent_qa_passed=True)
    write_json(output/'build_result.local.json',result)
    return result

if __name__=='__main__':
    ap=argparse.ArgumentParser(description=__doc__);ap.add_argument('--output',required=True);ap.add_argument('--candidate',required=True)
    ap.add_argument('--profile',default=str(ROOT/'configs/p30_technical_profile.json'));ap.add_argument('--clearance');ap.add_argument('--support-clearance');ap.add_argument('--qa');ap.add_argument('--package',action='store_true')
    a=ap.parse_args();print(json.dumps(build(a.output,a.candidate,a.profile,a.clearance,a.support_clearance,a.qa,a.package),indent=2))
