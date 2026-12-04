"""Bounded canonical road/marking preparation; never stage or launch BeamNG.

The four accepted P2.1 shapes and seven complete Material definitions are the
entire source scope. Source-span COLLADA editing is reused unchanged. Native
collision/ground behavior is Unknown for these derivatives until a new test.
"""
import argparse
import copy
import json
from pathlib import Path
import uuid
import zipfile

import numpy as np

from p1_geometry import parse_dae, apply_transform
from p21_probe import read_chain, placement, sha
from p21b_material import environment
from p22_dae import convert_dae, verify_dae, VERSION
from p22_registry import CanonicalRegistry, material_semantics, canonical_bytes
import p22_import as common

ROOT = Path(__file__).resolve().parents[1]
LEVEL = 'japan_p23_roads'
BASE = 'levels/' + LEVEL + '/'
CONFIG = ROOT/'configs/p23_roads.json'
REGISTRY = ROOT/'build/p22r/release01/registry.json'
ACCEPTED = ROOT/'build/p21/release03/pair/manifest.json'
TEMPLATE = Path('D:/SteamLibrary/steamapps/common/BeamNG.drive/content/levels/template.zip')
SOURCES = ROOT.parent/'Initial D The Arcade Map Ports'


def config_read(config=CONFIG):
    value = common.plain_json(Path(config).read_bytes()) if not isinstance(config, dict) else copy.deepcopy(config)
    expected = {'schema':'nsjt-canonical-roads-1','seed':2301,'level':LEVEL,
                'pilots':['akina','akagi'],'variants':['control','pair'],'yaw_degrees':0,
                'scale':[1,1,1],'akina_support_target_m':[0,0,30],'horizontal_gap_m':25,
                'terrain_or_floor':False,'diagnostic_visibility_instances':False}
    if value != expected:
        raise ValueError('Only the accepted bounded P2.1 placement/flags configuration is supported')
    return value


def obj(name, cls, parent=None, **fields):
    result = {'name':name,'class':cls,'persistentId':str(uuid.uuid5(uuid.NAMESPACE_URL,'nsjt/p23/2301/'+name)),**fields}
    if parent:result['__parent']=parent
    return result


def output_path(resource):
    return common.safe_member(BASE+resource['output_path'])


def triangles(data):
    parsed=parse_dae(data)
    if parsed['errors'] or parsed['unsupported']:
        raise ValueError('Invalid or unsupported road geometry references')
    result=[]
    for instance in parsed['instances']:
        for primitive in parsed['geometries'][instance['geometry_id']]['primitives']:
            if len(primitive['triangles']):result.append(apply_transform(primitive['triangles'],instance['matrix']))
    return np.concatenate(result)


def assemble(sources=SOURCES, template=TEMPLATE, config=CONFIG, registry_in=REGISTRY, accepted=ACCEPTED):
    """Return both in-memory candidates plus one append-only persistent registry."""
    cfg=config_read(config)
    registry=CanonicalRegistry.load(registry_in)
    initial=registry.to_dict()
    accepted_path=Path(accepted)
    accepted_meta=common.plain_json(accepted_path.read_bytes())
    accepted_rows={(r['pilot'],r['role']):r for r in accepted_meta['dependencies']}
    chains={p:read_chain(sources,p) for p in cfg['pilots']}
    for p in cfg['pilots']:chains[p]['overlay']=read_chain(sources,p,True)
    placements={'akina':placement(chains['akina'],cfg['akina_support_target_m'])}
    amax=max(c['bounds'][1][0] for c in (chains['akina'],chains['akina']['overlay']))+placements['akina']['translation_m'][0]
    bmin=min(c['bounds'][0][0] for c in (chains['akagi'],chains['akagi']['overlay']))-chains['akagi']['support'][0]
    placements['akagi']=placement(chains['akagi'],[amax+cfg['horizontal_gap_m']-bmin,0,30])
    assets={};meshes=[];materials=[];textures=[];instances=[];comparisons=[];active={p:set() for p in cfg['pilots']}
    def put(path,data):
        if path in assets and assets[path]!=data:raise ValueError('Conflicting canonical payload')
        assets[path]=data
    for pilot in cfg['pilots']:
        for chain in (chains[pilot],chains[pilot]['overlay']):
            role=chain['role'];old=accepted_rows[(pilot,role)]
            if any(chain[k]!=old[k] for k in ('shape','shape_sha256','sha256','source_scene','bounds','slots','material_origins','textures')):
                raise ValueError('Source road chain differs from accepted P2.1 evidence')
            if placements[pilot]['translation_m']!=old['placement']['translation_m']:
                raise ValueError('Placement differs from accepted road-pair evidence')
            common.source_archive(chain['archive'])
            mapping={};deps={}
            with zipfile.ZipFile(chain['archive']) as archive:
                for name,source in sorted(chain['materials'].items()):
                    origin=chain['material_origins'][name]
                    if common.plain_json(archive.read(origin['member']))[name]!=source:
                        raise ValueError('Source material parsing disagreement')
                    generated=copy.deepcopy(source);semantic=copy.deepcopy(source);matdeps={}
                    rows=[r for r in chain['textures'] if r['material']==name]
                    if {(i,f,v) for i,f,v in common.material_texture_edges(source)}!={(r['layer'],r['field'],r['reference']) for r in rows}:
                        raise ValueError('Incomplete typed material texture inventory')
                    for row in rows:
                        payload=archive.read(row['member']);ext=common.texture_extension(row['field'])
                        if payload[:4]!=b'DDS ' or len(payload)<128 or not row['member'].lower().endswith(ext):
                            raise ValueError('Unsupported DDS payload or interpretation')
                        resource=registry.register(resource_type='texture',archive_sha256=chain['sha256'],
                            virtual_path=row['member'],content_sha256=common.digest(payload),
                            semantics={'cooked_format':'dds','interpretation_suffix':ext},
                            context={'interpretation_suffix':ext},equivalence='exact',extension=ext,
                            provenance={**common.RIGHTS,'archive_name':Path(chain['archive']).name},
                            evidence={'status':'Verified by static test','basis':'identical DDS bytes and compatible suffix interpretation'},
                            transformation_history=[{'operation':'relocate unchanged payload','version':1}])
                        path=output_path(resource);put(path,payload);active[pilot].add(resource['canonical_id'])
                        logical='/'+path[:-4]+'.png'
                        generated['Stages'][row['layer']][row['field']]=logical
                        semantic['Stages'][row['layer']][row['field']]='canonical://'+resource['canonical_id']
                        matdeps['Stages/%s/%s'%(row['layer'],row['field'])]=resource['canonical_id']
                        textures.append({'pilot':pilot,'role':role,'source':row,'output':path,'logical_reference':logical,
                                         'canonical_id':resource['canonical_id'],'payload_bytes':len(payload),'sha256':common.digest(payload)})
                    material=registry.register(resource_type='material',archive_sha256=chain['sha256'],virtual_path=origin['member'],
                        original_name=name,content_sha256=common.digest(common.canonical(source)),semantics=material_semantics(semantic),
                        dependencies=matdeps,equivalence='semantic',extension='.materials.json',
                        provenance={**common.RIGHTS,'archive_name':Path(chain['archive']).name,'container_sha256':origin['member_sha256']},
                        evidence={'status':'Verified by static test','complete_semantics':True,'basis':'every property retained; only runtime identity and typed texture paths rewritten'},
                        transformation_history=[{'operation':'namespace identity and typed texture references','version':1}])
                    generated['name']=generated['mapTo']=material['runtime_name']
                    put(output_path(material),common.json_bytes({material['runtime_name']:generated}));active[pilot].add(material['canonical_id'])
                    mapping[source['mapTo']]=material['runtime_name'];deps['material/'+source['mapTo']]=material['canonical_id']
                    materials.append({'pilot':pilot,'role':role,'source_name':name,'source':source,'source_origin':origin,
                                      'generated':generated,'canonical_id':material['canonical_id'],'output':output_path(material)})
                original=archive.read(chain['shape'])
            mesh=registry.register(resource_type='mesh',archive_sha256=chain['sha256'],virtual_path=chain['shape'],
                content_sha256=chain['shape_sha256'],semantics={'source_payload_sha256':chain['shape_sha256'],
                'preservation':'strict identity attribute spans; every other byte unchanged','role':role},dependencies=deps,
                equivalence='unique',extension='.dae',provenance={**common.RIGHTS,'archive_name':Path(chain['archive']).name},
                evidence={'status':'Verified by static test','basis':'source-span and parsed-tree geometry/reference verification'},
                transformation_history=[{'operation':'material identities only','converter_version':VERSION}])
            derived,preservation=convert_dae(original,mapping);verify_dae(original,derived,mapping)
            actual=triangles(derived)
            if not np.array_equal(actual,chain['triangles']):raise ValueError('Road numeric triangle payload changed')
            put(output_path(mesh),derived);active[pilot].add(mesh['canonical_id'])
            numeric_sha=common.digest(np.asarray(actual,dtype='<f8').tobytes())
            meshes.append({'pilot':pilot,'role':role,'output':output_path(mesh),'source_archive':chain['archive'],
                           'source_archive_sha256':chain['sha256'],'source_member':chain['shape'],'source_sha256':chain['shape_sha256'],
                           'canonical_id':mesh['canonical_id'],'slot_map':mapping,'comparison':preservation,
                           'triangle_count':len(actual),'triangle_numeric_sha256':numeric_sha,'source_bounds_m':chain['bounds']})
            before=chain['source_scene']
            after={k:copy.deepcopy(v) for k,v in before.items() if not k.startswith('_') and k not in ('name','persistentId','__parent','position','shapeName')}
            after.update(obj('p23_'+pilot+'_'+role,'TSStatic','p23_roads',position=placements[pilot]['translation_m'],shapeName='/'+output_path(mesh)))
            instances.append({'pilot':pilot,'role':role,'source':before,'generated':after,'placement':placements[pilot]})
            comparisons.append({'pilot':pilot,'role':role,'accepted_shape_sha256':old['shape_sha256'],
                                'source_sha256_equal':True,'geometry_numeric_equal':True,'triangle_numeric_sha256':numeric_sha,
                                'placement_equal':True,'original_flags_retained':True,'accepted_collisionType':before['collisionType']})
    for chain in chains.values():
        if sha(chain['archive'])!=chain['sha256']:
            raise ValueError('Source archive changed during bounded conversion')
    registry.validate()
    # Do not reassign any previous canonical source mapping/resource identity.
    for old in initial['sources']:
        new=next(r for r in registry.to_dict()['sources'] if r['source_id']==old['source_id'])
        if {k:v for k,v in new.items() if k!='decision'}!={k:v for k,v in old.items() if k!='decision'}:
            raise ValueError('Existing registry source record changed')
    for old in initial['resources']:
        new=next(r for r in registry.to_dict()['resources'] if r['canonical_id']==old['canonical_id'])
        if {k:v for k,v in new.items() if k!='source_aliases'}!={k:v for k,v in old.items() if k!='source_aliases'}:
            raise ValueError('Existing registry resource identity changed')
    candidates={}
    for variant in cfg['variants']:
        pilots=['akina'] if variant=='control' else cfg['pilots']
        selected=[r for r in instances if r['pilot'] in pilots]
        mids=[r for r in materials if r['pilot'] in pilots];trows=[r for r in textures if r['pilot'] in pilots];mrows=[r for r in meshes if r['pilot'] in pilots]
        paths={r['output'] for r in mids+trows+mrows};files={p:assets[p] for p in paths}
        env=environment(template)
        for r in env:r.update(obj('theLevelInfo' if r['class']=='LevelInfo' else 'p23_sky',r['class'],'p23_environment'))
        spawns=[obj('p23_spawn_'+p,'SpawnSphere','PlayerDropPoints',position=placements[p]['spawn_position_m'],
                    rotationMatrix=placements[p]['spawn_rotation_matrix'],dataBlock='SpawnSphereMarker',radius=1,enabled='1') for p in pilots]
        scene={'main/items.level.json':[obj('MissionGroup','SimGroup')],
            'main/MissionGroup/items.level.json':[obj('p23_roads','SimGroup','MissionGroup'),obj('p23_environment','SimGroup','MissionGroup'),obj('PlayerDropPoints','SimGroup','MissionGroup')],
            'main/MissionGroup/p23_roads/items.level.json':[r['generated'] for r in selected],
            'main/MissionGroup/p23_environment/items.level.json':env,
            'main/MissionGroup/PlayerDropPoints/items.level.json':spawns}
        for p,rows in scene.items():files[BASE+p]=b''.join(common.canonical(r)+b'\n' for r in rows)
        files[BASE+'info.json']=common.json_bytes({'title':'NSJT P2.3 canonical roads '+variant,'authors':'Local technical experiment',
            'description':'Private self-contained road/marking test. No terrain or support floor. No connector.',
            'defaultSpawnPointName':'p23_spawn_akina','spawnPoints':[{'objectname':'p23_spawn_'+p,'name':p.title()+' patch'} for p in pilots]})
        files[BASE+'mainLevel.lua']=common.instrumentation([r['generated']['name'] for r in selected],[r['generated']['name'] for r in mids]).replace('P22_CANONICAL_','P23_ROADS_').encode()
        meta={'schema':'nsjt-canonical-road-build-1','status':'Verified by static tests only; native rendering/collision/ground behavior Unknown',
            'config':cfg,'variant':variant,'pilots':pilots,'registry_input':str(Path(registry_in).resolve()),'registry_input_sha256':sha(registry_in),
            'accepted_evidence':str(accepted_path.resolve()),'accepted_evidence_sha256':sha(accepted_path),
            'accepted_comparison':[r for r in comparisons if r['pilot'] in pilots],
            'source_zip_runtime_dependencies':[],'terrain_or_floor':False,'diagnostic_visibility_instances':False,
            'meshes':mrows,'materials':mids,'textures':trows,'instances':selected,'placements':{p:placements[p] for p in pilots},
            'environment':env,'active_resource_ids':sorted(set().union(*(active[p] for p in pilots))),
            'rights':common.RIGHTS,'template':str(Path(template).resolve()),'template_sha256':sha(template),
            'source_directory':str(Path(sources).resolve()),'runtime_dependencies':'Only packaged canonical assets plus inspected installed core sky/environment/spawn',
            'unknowns':['Native canonical road mesh import','Effective shader bindings','Collision and ground-model equivalence','All material-region contact','Performance'],
            'counts':{'mesh_count':len(mrows),'material_count':len({r['canonical_id'] for r in mids}),'texture_reference_count':len(trows),
                      'DDS_payload_count':len({r['output'] for r in trows}),'TSStatic_count':len(selected),'triangle_count':sum(r['triangle_count'] for r in mrows)}}
        candidates[variant]=(files,meta)
    return candidates,registry


def validate(files,meta,base):
    """Verify actual dependency closure and exact scene/material preservation."""
    materials={};edges=[];objects=[]
    for path,data in files.items():
        common.safe_member(path)
        if not path.startswith(BASE):raise ValueError('Foreign level resource')
        if path.endswith('.materials.json'):
            for name,mat in common.plain_json(data).items():
                if name!=mat.get('name') or mat.get('mapTo')!=name or name in materials:raise ValueError('Invalid/duplicate material identity')
                materials[name]=mat
                for layer,field,ref in common.material_texture_edges(mat):
                    target=ref.lstrip('/')[:-4]+'.dds'
                    if target not in files:raise ValueError('Unresolved texture dependency')
                    edges.append({'owner':path,'field':'Stages/%s/%s'%(layer,field),'target':target,'kind':'packaged-cooked-dds'})
        if path.endswith('/items.level.json'):objects.extend(common.plain_json(x) for x in data.splitlines() if x)
    names=[r['name'] for r in objects];ids=[r['persistentId'] for r in objects]
    if len(names)!=len(set(names)) or len(ids)!=len(set(ids)):raise ValueError('Duplicate object names/IDs')
    allowed={'SimGroup','TSStatic','ScatterSky','LevelInfo','SpawnSphere'}
    actual_roads=[]
    for r in objects:
        if r['class'] not in allowed:raise ValueError('Unsupported/support collision scene object')
        if r.get('__parent') and r['__parent'] not in names:raise ValueError('Unresolved parent')
        if r['class']=='TSStatic':
            actual_roads.append(r);path=r['shapeName'].lstrip('/')
            if path not in files:raise ValueError('Unresolved mesh dependency')
            parsed=parse_dae(files[path])
            if parsed['errors'] or parsed['unsupported']:raise ValueError('Invalid mesh references')
            edges.append({'owner':r['name'],'field':'shapeName','target':path,'kind':'packaged-canonical-mesh'})
            for m in parsed['materials'].values():
                if m['name'] not in materials:raise ValueError('Unresolved mesh material')
                edges.append({'owner':path,'field':'DAE/material-name','target':m['name'],'kind':'packaged-canonical-material'})
        for field in ('globalEnviromentMap','flareType','moonMat','nightCubemap','dataBlock'):
            if r.get(field):
                if r[field] not in base['symbols']:raise ValueError('Unresolved installed symbol')
                edges.append({'owner':r['name'],'field':field,'target':r[field],'kind':'verified-installed-symbol'})
        for field,value in r.items():
            if field.lower().endswith('gradientfile') and value:
                if value not in base['paths']:raise ValueError('Unresolved installed path')
                edges.append({'owner':r['name'],'field':field,'target':value,'kind':'verified-installed-path'})
    expected=[r['generated'] for r in meta['instances']]
    if sorted(actual_roads,key=common.canonical)!=sorted(expected,key=common.canonical):raise ValueError('Source flags/placement changed')
    for row in meta['materials']:
        if materials[row['generated']['name']]!=row['generated']:raise ValueError('Generated material preservation mismatch')
    if len(materials)!=meta['counts']['material_count']:raise ValueError('Unexpected material definitions')
    for row in meta['textures']:
        if common.digest(files[row['output']])!=row['sha256']:raise ValueError('DDS payload changed')
    for row in meta['meshes']:
        data=files[row['output']]
        with zipfile.ZipFile(row['source_archive']) as z:original=z.read(row['source_member'])
        verify_dae(original,data,row['slot_map'])
        if common.digest(np.asarray(triangles(data),dtype='<f8').tobytes())!=row['triangle_numeric_sha256']:
            raise ValueError('Geometry numeric comparison differs')
    info=common.plain_json(files[BASE+'info.json'])
    if any(n not in names for n in [info['defaultSpawnPointName']]+[r['objectname'] for r in info['spawnPoints']]):raise ValueError('Unresolved spawn')
    if any('/levels/gameproject_' in d.decode('utf-8','ignore').lower() for p,d in files.items() if not p.endswith(('.dds','.png'))):
        raise ValueError('Original stage runtime dependency')
    return {'schema':'nsjt-road-dependency-1','status':'Verified by static test only','required_unresolved':[],
            'edges':sorted(edges,key=common.canonical),'original_stage_zip_dependencies':0,'scene_count':len(objects),
            'TSStatic_count':len(actual_roads),'materials':len(materials),'terrain_or_floor':False,'runtime_verified':False}


def build(sources,template,output,base_game_file,config=CONFIG,registry_in=REGISTRY,accepted=ACCEPTED):
    output=Path(output).resolve()
    if output.exists() or not output.is_relative_to(ROOT/'build/p23_roads'):raise ValueError('Use fresh ignored build/p23_roads output; never overwrite')
    base=common.plain_json(Path(base_game_file).read_bytes());common.check_base_game(base)
    candidates,registry=assemble(sources,template,config,registry_in,accepted)
    output.mkdir(parents=True)
    results={}
    for variant,(files,meta) in candidates.items():
        graph=validate(files,meta,base);out=output/variant;out.mkdir()
        for p,data in files.items():
            target=out/p;target.parent.mkdir(parents=True,exist_ok=True);target.write_bytes(data)
        payload=common.package_bytes(files)
        meta['counts']['package_bytes']=len(payload);meta['counts']['runtime_file_count']=len(files)
        for p,data in [('manifest.json',meta),('dependency_report.json',graph),('mesh_verification.json',meta['meshes']),
                       ('base_game_dependencies.json',base),('accepted_p21_comparison.json',meta['accepted_comparison'])]:
            (out/p).write_bytes(common.json_bytes(data))
        registry.save(out/'registry.json');(out/'japan_p23_roads.zip').write_bytes(payload)
        ledger={p.relative_to(out).as_posix():sha(p) for p in sorted(out.rglob('*')) if p.is_file()}
        (out/'files.sha256.json').write_bytes(common.json_bytes(ledger))
        results[variant]={'package_sha256':sha(out/'japan_p23_roads.zip'),**meta['counts']}
    return results


def verify(output):
    root=Path(output);results={};rebuilt=None
    for variant in ('control','pair'):
        out=root/variant
        ledger=common.plain_json((out/'files.sha256.json').read_bytes())
        actual={p.relative_to(out).as_posix():sha(p) for p in out.rglob('*') if p.is_file() and p.name!='files.sha256.json'}
        if actual!=ledger:raise ValueError('File ledger differs')
        meta=common.plain_json((out/'manifest.json').read_bytes());base=common.plain_json((out/'base_game_dependencies.json').read_bytes())
        common.check_base_game(base)
        files={p.relative_to(out).as_posix():p.read_bytes() for p in (out/'levels').rglob('*') if p.is_file()}
        if validate(files,meta,base)!=common.plain_json((out/'dependency_report.json').read_bytes()):raise ValueError('Dependency report differs')
        if common.package_bytes(files)!=(out/'japan_p23_roads.zip').read_bytes():raise ValueError('Deterministic package differs')
        if rebuilt is None:rebuilt=assemble(meta['source_directory'],meta['template'],meta['config'],meta['registry_input'],meta['accepted_evidence'])
        expected,expected_meta=rebuilt[0][variant]
        expected_meta['counts'].update(package_bytes=len(common.package_bytes(expected)),runtime_file_count=len(expected))
        if expected!=files or expected_meta!=meta:raise ValueError('Source-generated reproduction differs')
        if canonical_bytes(rebuilt[1].to_dict())+b'\n'!=(out/'registry.json').read_bytes():raise ValueError('Persistent registry differs')
        results[variant]={'status':'Verified by static tests only','native_collision_and_ground_behavior':'Unknown',
                          'effective_material_binding':'Unknown','runtime_staged_or_launched':False,
                          'package_sha256':sha(out/'japan_p23_roads.zip'),**meta['counts']}
    return results


def main():
    p=argparse.ArgumentParser(description=__doc__);s=p.add_subparsers(dest='command',required=True)
    b=s.add_parser('build')
    for name in ('sources','template','output','base-game'):b.add_argument('--'+name,type=Path,required=True)
    b.add_argument('--config',type=Path,default=CONFIG);b.add_argument('--registry-in',type=Path,default=REGISTRY)
    v=s.add_parser('verify');v.add_argument('output',type=Path)
    a=p.parse_args()
    result=verify(a.output) if a.command=='verify' else build(a.sources,a.template,a.output,a.base_game,a.config,a.registry_in)
    print(json.dumps(result,indent=2))


if __name__=='__main__':main()
