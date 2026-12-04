"""Finalize the approved experimental integrated world, without staging/launch.

One compressed standalone ZIP is streamed from immutable baseline+overlay.
No complete engineering tree is extracted; accepted resources are not edited.
"""
import argparse
import copy
import hashlib
import io
import json
from pathlib import Path
import uuid
import xml.etree.ElementTree as ET
import zipfile

import numpy as np
from p22_registry import CanonicalRegistry, fingerprint, material_semantics
from p30_backend import dae_mesh, json_bytes, NS
import p35_world as world

ROOT=world.ROOT
DATA=world.DATA/'p35i'
OVERLAY=world.DATA/'p35/integrated03'
OVERLAY_SHA='c54001f872b84da9e3637e1c2f9787f559eb42ac17af549922d5a02f5200f144'
APPROVAL=ROOT/'configs/p35_option_b_approval_20261126.json'
BASE=world.BASE
PARKING='p24_akina_27288423006793eedb93'


def digest(raw):return hashlib.sha256(raw).hexdigest()
def identifier(value):return str(uuid.uuid5(uuid.NAMESPACE_URL,'nsjt/p35i/'+value))


def box(x,y,zmin,zmax):
    v=np.array([[-x,-y,zmin],[x,-y,zmin],[x,y,zmin],[-x,y,zmin],
                [-x,-y,zmax],[x,-y,zmax],[x,y,zmax],[-x,y,zmax]],float)
    t=np.array([[0,2,1],[0,3,2],[4,5,6],[4,6,7],
                [0,1,5],[0,5,4],[1,2,6],[1,6,5],[2,3,7],[2,7,6],[3,0,4],[3,4,7]])
    return v,t


def diagnostic_assets(registry):
    """Explicit project-authored noncolliding markers and isolated ray control."""
    files={};scenes=[];resources=[]
    planar=world.load(world.PLANAR/'manifest.json')
    for role,color in [('akina',[1,.28,.02,1]),('akagi',[.02,.85,1,1]),('positive_control',[1,1,.05,1])]:
        semantics={'class':'Material','version':1.5,'groundType':'ASPHALT',
                   'Stages':[{'baseColorFactor':color,'roughnessFactor':1,'metallicFactor':0}]}
        source=fingerprint({'generator':'nsjt-p35i-diagnostic/1','role':role,'definition':semantics})
        material=registry.register(resource_type='material',archive_sha256=source,
            virtual_path='generated/p35i/diagnostics/'+role+'.materials.json',content_sha256=fingerprint(semantics),
            semantics=material_semantics(semantics),extension='.materials.json',
            provenance={'origin':'Project-authored diagnostic only; never source-equivalent production material'})
        definition=dict(semantics,name=material['runtime_name'],mapTo=material['runtime_name'],persistentId=identifier(material['canonical_id']))
        files[BASE+material['output_path']]=json_bytes({material['runtime_name']:definition})
        vertices,triangles=box(1,1,-1,0) if role=='positive_control' else box(10,10,0,2)
        payload=dae_mesh(vertices,triangles,material['runtime_name'],'p35i_'+role+'_diagnostic')
        mesh=registry.register(resource_type='generated_diagnostic_mesh',archive_sha256=source,
            virtual_path='generated/p35i/diagnostics/'+role+'.dae',content_sha256=digest(payload),
            semantics={'role':role,'diagnostic_only':True},dependencies={'surface_material':material['canonical_id']},
            extension='.dae',provenance={'origin':'Project-authored diagnostic; never replacement source road or landscape'})
        member=BASE+mesh['output_path'];files[member]=payload
        positions=[[10000,-10000,100]] if role=='positive_control' else [
            [p[0],p[1],p[2]+.2] for p in planar['stages'][role]['verification']['corners_world_m']]
        for i,p in enumerate(positions):
            name='p35i_positive_control' if role=='positive_control' else 'p35i_'+role+'_corner_'+str(i)
            scenes.append({'class':'TSStatic','name':name,'persistentId':identifier(name),'__parent':'P35IntegratedDiagnostics',
                'shapeName':'/'+member,'position':p,'scale':[1,1,1],'isRenderEnabled':True,
                'collisionType':'Visible Mesh Final' if role=='positive_control' else 'None','decalType':'None'})
        resources.append({'role':role,'mesh_id':mesh['canonical_id'],'material_id':material['canonical_id'],
                          'mesh_member':member,'scene_names':[r['name'] for r in scenes if r['shapeName']=='/'+member]})
    return files,scenes,resources


def prepare():
    if world.sha(OVERLAY/'manifest.json')!=OVERLAY_SHA:raise ValueError('Reviewed integrated overlay changed')
    adoption=world.load(APPROVAL)
    if (adoption.get('approved') is not True or adoption.get('option')!='B' or adoption.get('game_launch_authorized') is not False
        or adoption.get('runtime_staging_authorized') is not False or adoption.get('source_planar_manifest_sha256')!=world.PLANAR_PINS['manifest.json']):
        raise ValueError('Explicit bounded Option B adoption required; this is not runtime authorization')
    manifest=world.load(OVERLAY/'manifest.json')
    world.check_pins({Path(p):h for p,h in manifest['inputs'].items()})
    files={n:(OVERLAY/'overlay'/n).read_bytes() for n in manifest['files']}
    if any(digest(files[n])!=h for n,h in manifest['files'].items()):raise ValueError('Reviewed overlay payload changed')
    registry=CanonicalRegistry.load(OVERLAY/'registry.json');prior=copy.deepcopy(registry.to_dict())
    diag,scenes,resources=diagnostic_assets(registry)
    if set(diag)&set(files):raise ValueError('Diagnostic resource namespace collision')
    files.update(diag)
    group={'class':'SimGroup','name':'P35IntegratedDiagnostics','__parent':'MissionGroup','persistentId':identifier('P35IntegratedDiagnostics')}
    files[BASE+'main/MissionGroup/items.level.json']+=world.ndjson([group])
    files[BASE+'main/MissionGroup/P35IntegratedDiagnostics/items.level.json']=world.ndjson(scenes)
    info=json.loads(files[BASE+'info.json'])
    info.update(title='Not so Japan Toge - P3.5 Integrated Rural Test',defaultSpawnPointName=PARKING,
                description='One self-contained experimental world: complete rigid Akina and Akagi, generated rural connection and provisional side landscape.',
                features='Experimental source-plane mesh representation approved; native rendering/contact and landscape quality under evaluation.')
    files[BASE+'info.json']=json_bytes(info)
    lua=files[BASE+'mainLevel.lua'].decode()
    old='PROPOSED planar mesh, not accepted'
    if lua.count(old)!=1:raise ValueError('Unexpected world-controller adoption contract')
    files[BASE+'mainLevel.lua']=lua.replace(old,'Experimental Option B user-approved; native equivalence unknown').encode()
    # The retired connector is never active or packaged; accepted baseline remains intact.
    with zipfile.ZipFile(world.ACCEPTED/'not_so_japan_toge.zip') as base:
        excluded=set(manifest['removed_scene_members'])|{n for n in base.namelist() if '/art/generated/connectors/' in n}
        if set(files)&excluded:raise ValueError('Excluded obsolete resource reintroduced')
        composed_report=copy.deepcopy(manifest)
        composed_report.update(files={n:digest(v) for n,v in files.items()},removed_scene_members=sorted(excluded))
        closure=world.verify_overlay(files,composed_report,registry.to_dict(),base)
    registry.validate()
    now={r['canonical_id']:r for r in registry.to_dict()['resources']}
    if any(now[r['canonical_id']]!=r for r in prior['resources']):raise ValueError('Canonical identity migration not authorized')
    ledger=world.load(OVERLAY/'source_disposition.json')
    for row in ledger:
        if row['class']=='TerrainBlock':
            row.update(disposition='Approved experimental finite mesh representation; native equivalence Unknown',
                       adoption_record_sha256=world.sha(APPROVAL))
    provenance={'schema':'nsjt-p35i-portable-provenance/1','original_source_archives':'Immutable build inputs; absent from runtime dependency list',
                'source_terrain_representation':'Experimental Option B approved; originals retained in this resource library',
                'source_stage_scaling':1,'stage_placements':world.load(world.CANDIDATE/'placements.json'),
                'source_objects':2448,'source_DAE_resources':1355,'original_forest_placements':69337,
                'selected_route':'haruna_akagi_3_7500_3301','source_rights':'Unknown; private local technical use only',
                'native_material_collision_visual_acceptance':'Unknown'}
    files[BASE+'nsjt_build_provenance.json']=json_bytes(provenance)
    return files,sorted(excluded),registry.to_dict(),ledger,resources,closure


def write_zip(destination,base,files,excluded):
    """Fixed headers/order/compression; same function supports in-memory repeat."""
    members=sorted((set(base.namelist())-set(excluded))|set(files))
    hashes={};preserved=0
    with zipfile.ZipFile(destination,'w',compression=zipfile.ZIP_DEFLATED,compresslevel=6,allowZip64=True) as z:
        for n in members:
            if not n.startswith(BASE) or '..' in Path(n).parts or '\\' in n:raise ValueError('Unreviewed package path')
            raw=files[n] if n in files else base.read(n)
            item=zipfile.ZipInfo(n,date_time=(2020,1,1,0,0,0));item.compress_type=zipfile.ZIP_DEFLATED
            item.create_system=0;item.external_attr=0x20
            z.writestr(item,raw,compress_type=zipfile.ZIP_DEFLATED,compresslevel=6)
            hashes[n]=digest(raw)
            if n not in files:preserved+=1
    return hashes,preserved


def verify_package(package,manifest):
    if world.sha(package)!=manifest['package_sha256'] or Path(package).stat().st_size!=manifest['package_bytes']:
        raise ValueError('Final standalone package changed')
    with zipfile.ZipFile(package) as z,zipfile.ZipFile(world.ACCEPTED/'not_so_japan_toge.zip') as base:
        if len(z.namelist())!=len(set(z.namelist())) or set(z.namelist())!=set(manifest['files']):raise ValueError('Package member closure changed')
        for n,h in manifest['files'].items():
            if digest(z.read(n))!=h:raise ValueError('Packaged payload changed: '+n)
            if n in base.namelist() and n not in manifest['changed_or_new_members'] and z.read(n)!=base.read(n):
                raise ValueError('Inherited canonical payload changed')
        source_dae=[n for n in base.namelist() if '/art/canonical/mesh/' in n and n.endswith('.dae')]
        if any(n not in manifest['files'] or z.read(n)!=base.read(n) for n in source_dae):raise ValueError('Original canonical DAE changed')
        rows=[r for n in z.namelist() if n.endswith('/items.level.json') for r in world.lines(z.read(n))]
        counts={c:sum(r['class']==c for r in rows) for c in ('Forest','LevelInfo','ScatterSky','TimeOfDay','TerrainBlock','SpawnSphere','TSStatic')}
        if any(counts[k]!=v for k,v in {'Forest':1,'LevelInfo':1,'ScatterSky':1,'TimeOfDay':1,'TerrainBlock':0,'SpawnSphere':4,'TSStatic':2367}.items()):
            raise ValueError('Combined world ownership/count changed')
        forest=[n for n in z.namelist() if n.endswith('.forest4.json')]
        if len(forest)!=35 or sum(len(world.lines(z.read(n))) for n in forest)!=69337:raise ValueError('Forest placement coverage changed')
        if any(n.startswith('levels/') and not n.startswith(BASE) for n in z.namelist()):raise ValueError('Second level present')
        if any(r['name'].startswith('p30_') or r['name'] in world.backgrounds.PINS for r in rows):raise ValueError('Obsolete/excluded scene activated')
        for n in z.namelist():
            if n.endswith('.ter') and n in base.namelist() and z.read(n)!=base.read(n):raise ValueError('Original terrain binary changed')
    return {'package_members':len(manifest['files']),'canonical_DAE_payloads_unchanged':len(source_dae),
            'forest_placements':69337,'scene_counts':counts,'original_ZIP_runtime_dependencies':[],
            'runtime_accepted':False}


def build(output):
    output=Path(output)
    if output.exists():raise ValueError('Fresh release required; previous releases must remain unchanged')
    files,excluded,registry,ledger,resources,closure=prepare()
    output.mkdir(parents=True)
    package=output/'not_so_japan_toge.zip'
    with zipfile.ZipFile(world.ACCEPTED/'not_so_japan_toge.zip') as base:hashes,preserved=write_zip(package,base,files,excluded)
    for name,value in [('registry.json',registry),('source_disposition.json',ledger),('diagnostic_assets.json',resources),
                       ('forest_manifest.json',world.load(OVERLAY/'forest_manifest.json'))]:
        (output/name).write_bytes(json_bytes(value))
    report={'schema':'nsjt-p35i-integrated-release/1','level':'not_so_japan_toge','experimental_option_B_adopted':True,
            'native_accepted':False,'runtime_staging_authorized':False,'game_launch_authorized':False,
            'package_sha256':world.sha(package),'package_bytes':package.stat().st_size,'files':hashes,
            'changed_or_new_members':sorted(files),'excluded_obsolete_members':excluded,'inherited_payloads_unchanged':preserved,
            'registry_entries':len(registry['resources']),'dependency_verification':closure,
            'inputs':{str(OVERLAY/'manifest.json'):OVERLAY_SHA,str(APPROVAL):world.sha(APPROVAL),
                      str(world.ACCEPTED/'not_so_japan_toge.zip'):world.ACCEPTED_SHA,
                      str(world.ROOT/'tools/p35i_build.py'):world.sha(world.ROOT/'tools/p35i_build.py')},
            'original_ZIP_runtime_dependencies':[],'source_objects':2448,'original_DAE_resources':1355,
            'forest_placements':69337,'diagnostic_only_objects':9,'selected_route':'haruna_akagi_3_7500_3301',
            'diagnostic_collision_policy':'Eight marker instances collision None; one2x2m positive-control deck10000m away from driving corridor',
            'terrain_query_API_equivalence':'Not provided by TSStatic; no required direct source-controller query found; optional engine/editor helpers Unknown',
            'landscape_scope':'Verified P33 roadside strips only; broader valley and exposed voids remain under evaluation'}
    report['static_package_verification']=verify_package(package,report)
    (output/'manifest.json').write_bytes(json_bytes(report))
    return report


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--output',type=Path,required=True);a=p.parse_args()
    r=build(a.output);print(json.dumps({k:r[k] for k in ('package_sha256','package_bytes','registry_entries','static_package_verification')}))
