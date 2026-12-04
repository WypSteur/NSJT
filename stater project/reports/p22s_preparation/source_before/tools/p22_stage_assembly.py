"""Complete private stage preparation, deliberately NOT a runnable map exporter.

Read ZIPs in memory; emit transformed scene/forest metadata and exhaustive
provenance. Ambiguous global/controller/material behavior prevents packaging.
"""
import argparse
import collections
import copy
import hashlib
import itertools
import json
import math
from pathlib import Path
import uuid
import zipfile

import numpy as np
from p1_geometry import load_scene_records
from p1_context import terrain_payload_summary

PILOTS = {
    'akina': ('gameproject_akina_day_dry', '77c4c49f70443f873c80d9c72af1a91ca44df4eca89817fd18d6e6d4d27d4b4e'),
    'akagi': ('gameproject_akagi', '8573b3f93ac05dd3aab333a59218518917544c6f3f0ec4fbcf1661bd207ff63f'),
}
SPATIAL = {'TSStatic', 'TerrainBlock', 'SpawnSphere', 'DecalRoad', 'SpotLight',
           'PointLight', 'SFXSpace', 'SFXEmitter', 'Precipitation', 'ScatterSky', 'TimeOfDay'}
CLASSES = SPATIAL | {'SimGroup', 'Forest', 'CloudLayer', 'LevelInfo', 'ForestWindEmitter'}
REF_FIELDS = {'__parent', 'cloneOrigin'}


def sha(path):
    h = hashlib.sha256()
    with Path(path).open('rb') as f:
        for block in iter(lambda: f.read(1024*1024), b''):
            h.update(block)
    return h.hexdigest()


def payload_sha(payload):
    return hashlib.sha256(payload).hexdigest()


def write_json(path, value):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(value, sort_keys=True, indent=2, allow_nan=False)+'\n', encoding='utf-8')


def write_lines(path, records):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(''.join(json.dumps(r, sort_keys=True, allow_nan=False)+'\n' for r in records), encoding='utf-8')


def rigid(placement):
    if placement.get('stage_scale') != 1:
        raise ValueError('Stage scale must remain exactly one')
    t = np.asarray(placement['translation_m'], dtype=float)
    a = float(placement['yaw_degrees'])*math.pi/180
    if t.shape != (3,) or not np.isfinite(t).all() or not math.isfinite(a):
        raise ValueError('Nonfinite/invalid rigid placement')
    c, s = math.cos(a), math.sin(a)
    return np.array([[c,-s,0],[s,c,0],[0,0,1]]), t


def point(value, placement):
    r, t = rigid(placement)
    p = np.asarray(value, dtype=float)
    if p.shape != (3,) or not np.isfinite(p).all():
        raise ValueError('Invalid point')
    return (r@p+t).tolist()


def rotation(value, placement):
    # Preserve bytes/numbers for zero yaw: flattening convention is unresolved
    # for general source rotations. Nonzero-yaw builds fail closed below.
    if float(placement['yaw_degrees']) != 0:
        raise ValueError('Nonzero yaw serialization needs targeted engine verification')
    if len(value) != 9 or not np.isfinite(np.asarray(value, float)).all():
        raise ValueError('Invalid source rotation')
    return copy.deepcopy(value)


def source_key(record):
    return record['_member']+':'+str(record['_line'])


def namespace(pilot, key):
    return 'p22_'+pilot+'_'+hashlib.sha256(key.encode()).hexdigest()[:20]


def remap_scene(records, pilot, placement, seed):
    """One generated record per source record; retain unknown nonreference fields."""
    rigid(placement)
    if float(placement['yaw_degrees']) != 0:
        raise ValueError('Yaw is an unverified serialization gate; use translation-only preparation')
    names = collections.defaultdict(list)
    ids = collections.defaultdict(list)
    mapping = []
    for r in records:
        key = source_key(r)
        new_name = namespace(pilot, key)
        if r.get('name'):
            names[r['name']].append(new_name)
        if r.get('persistentId'):
            ids[r['persistentId']].append(key)
        mapping.append({'source':key, 'source_name':r.get('name'), 'source_persistentId':r.get('persistentId'),
                        'generated_name':new_name, 'generated_persistentId':str(uuid.uuid5(uuid.NAMESPACE_URL,
                        'beamng-japan/p22/'+str(seed)+'/'+pilot+'/'+key))})
    output, refs, assumptions = [], [], []
    for original, m in zip(records, mapping):
        r = {k:copy.deepcopy(v) for k,v in original.items() if not k.startswith('_') or k=='__parent'}
        if r['class'] not in CLASSES:
            raise ValueError('Unreviewed source scene class: '+r['class'])
        r['name'], r['persistentId'] = m['generated_name'], m['generated_persistentId']
        for field in REF_FIELDS:
            if field in r:
                candidates = names.get(r[field], [])
                refs.append({'source':m['source'], 'field':field, 'original':r[field],
                             'targets':candidates, 'resolution':'unique' if len(candidates)==1 else 'unresolved-or-ambiguous'})
                if len(candidates)==1:
                    r[field] = candidates[0]
        if r['class'] in SPATIAL:
            if 'position' not in r:
                assumptions.append({'source':m['source'], 'field':'position', 'assumption':'omitted spatial position treated as [0,0,0]; engine default not established by this tool'})
            r['position'] = point(r.get('position',[0,0,0]), placement)
            if 'rotationMatrix' in r:
                r['rotationMatrix'] = rotation(r['rotationMatrix'], placement)
        if r['class']=='DecalRoad':
            r['nodes'] = [point(n[:3], placement)+copy.deepcopy(n[3:]) for n in r['nodes']]
        output.append(r)
    return output, {'objects':mapping, 'references':refs, 'default_assumptions':assumptions,
                    'duplicate_source_ids':{k:v for k,v in ids.items() if len(v)>1},
                    'duplicate_source_names':{k:v for k,v in names.items() if len(v)>1}}


def remap_forest(records, definitions, pilot, placement):
    result, mapped = [], {}
    for key, value in sorted(definitions.items()):
        name = namespace(pilot, 'forest:'+key)
        out = copy.deepcopy(value)
        out['name'] = out['internalName'] = name
        mapped[name] = out
    for record in records:
        if record['type'] not in definitions:
            raise ValueError('Missing forest type: '+record['type'])
        out = copy.deepcopy(record)
        out['type'] = namespace(pilot, 'forest:'+record['type'])
        out['pos'] = point(record['pos'], placement)
        if 'rotationMatrix' in out:
            out['rotationMatrix'] = rotation(out['rotationMatrix'], placement)
        result.append(out)
    return result, mapped


def transformed_box(box, placement):
    corners = [point(p, placement) for p in itertools.product(*zip(box['min_xyz'], box['max_xyz']))]
    return {'min_xyz':np.min(corners,axis=0).tolist(), 'max_xyz':np.max(corners,axis=0).tolist()}


def remap_info(original, remap):
    """Only verified name-reference fields; retain minimap coordinates as unknown."""
    info=copy.deepcopy(original)
    by_name={m['source_name']:m['generated_name'] for m in remap['objects'] if m['source_name']}
    if info.get('defaultSpawnPointName'):
        info['defaultSpawnPointName']=by_name[info['defaultSpawnPointName']]
    for spawn in info.get('spawnPoints',[]):
        spawn['objectname']=by_name[spawn['objectname']]
    return info


def inspect_stage(source_dir, pilot, geometry, dependencies):
    stage, expected = PILOTS[pilot]
    source = Path(source_dir)/(stage+'.zip')
    if sha(source) != expected:
        raise ValueError('Source archive differs from P0 pin: '+stage)
    if geometry['source_sha256']!=expected or dependencies['archive_sha256']!=expected:
        raise ValueError('P1 catalog/archive identity mismatch')
    with zipfile.ZipFile(source) as z:
        records = load_scene_records(z)
        definitions, forests, forest_sources = {}, [], []
        inventory, controllers, terrain, material_sources = [], [], [], []
        for member in sorted(n for n in z.namelist() if not n.endswith('/')):
            payload = z.read(member)
            inventory.append({'member':member, 'size_bytes':len(payload), 'compressed_bytes':z.getinfo(member).compress_size,
                              'sha256':payload_sha(payload)})
            if member.lower().endswith('manageditemdata.json'):
                definitions.update(json.loads(payload))
            if member.endswith('.forest4.json'):
                placements = [json.loads(line) for line in payload.decode('utf-8-sig').splitlines() if line.strip()]
                forest_sources.append({'member':member, 'offset':len(forests), 'count':len(placements), 'sha256':payload_sha(payload)})
                forests.extend(placements)
            if member.lower().endswith('.lua'):
                text = payload.decode('utf-8-sig',errors='replace')
                leads = [{'line':i, 'text':line.strip()} for i,line in enumerate(text.splitlines(),1)
                         if any(t in line for t in ['getCurrentLevelIdentifier','levelfolder','scenetree','groundType',
                                                    'setDryWetMaterials','jsonWriteFile','waypoint','onClient','onUpdate'])]
                controllers.append({'member':member,'sha256':payload_sha(payload),'executed':False,'lexical_leads':leads})
            if member.endswith('.ter'):
                terrain.append({'member':member,**terrain_payload_summary(payload)})
            if member.lower().endswith('materials.json'):
                material_sources.append({'member':member,'sha256':payload_sha(payload),
                                         'original_definitions':json.loads(payload)})
        if len(records) != geometry['coverage']['scene_records']:
            raise ValueError('P1 scene count differs')
        stats = {'scene_records':len(records), 'scene_classes':dict(sorted(collections.Counter(r['class'] for r in records).items())),
                 'forest_placements':len(forests), 'forest_types':len(definitions), 'forest_files':len(forest_sources),
                 'material_definitions':len(dependencies['materials']), 'dae_members':len(dependencies['dae']),
                 'archive_bytes':source.stat().st_size, 'uncompressed_member_bytes':sum(i['size_bytes'] for i in inventory),
                 'source_members':len(inventory)}
        material_slots = sorted({m['material_name'] for d in dependencies['dae'] for m in d['instance_materials'] if m.get('material_name')})
        groundtypes = [{'definition_id':m['definition_id'],'mapTo':m['mapTo'],'groundType':m.get('groundType')}
                       for m in dependencies['materials'] if m.get('groundType') is not None]
        return {'pilot':pilot,'stage':stage,'source_archive':source.name,'sha256':expected,'records':records,
                'forests':forests,'forest_definitions':definitions,'forest_sources':forest_sources,'inventory':inventory,
                'controllers':controllers,'terrain':terrain,'stats':stats,'geometry':geometry,
                'dependencies':dependencies,'material_slots':material_slots,'groundtypes':groundtypes,
                'material_sources':material_sources}


def blockers(stages, remaps):
    result = [
        {'code':'CONTROLLER_CURRENT_LEVEL_GLOBALS','status':'Unknown', 'reason':'Original Lua derives current-level paths and global scene names; generated names/level differ. Complete source Lua inventory retained, not copied or silently omitted from a runnable level.'},
        {'code':'ENVIRONMENT_OWNERSHIP','status':'Proposed','reason':'One Akina-owned global environment proposed; all original environment records retained in preparation, no duplicate-manager runtime policy implemented.'},
        {'code':'FOREST_MANAGER_OWNERSHIP','status':'Unknown','reason':'Current-level forest placement/type bridge prepared; one versus multiple Forest manager behavior not tested. All original Forest scene records retained.'},
        {'code':'TERRAIN_RUNTIME_SEMANTICS','status':'Unknown','reason':'Source terrain byte-identical 256-square flat arrays, maxHeight=0; material/global ownership and native maxHeight behavior not verified.'},
        {'code':'BACKGROUND_BOUNDS','status':'Observed','reason':'Original sky/distant meshes retained, their bounds overlap stage separation. Core-scene gap does not imply whole-source isolation.'},
        {'code':'DEPENDENCY_RUNTIME_CLOSURE','status':'Unknown','reason':'Exhaustive P1 graph retained; unresolved/source-external texture/controller references need runtime reachability evidence.'},
        {'code':'ENGINE_RESERVED_NAMES','status':'Observed','reason':'All source records namespaced for manifest integrity; eventual loader needs one reserved MissionGroup/theLevelInfo/PlayerDropPoints owner and reference adapter. No candidate scene is a loadable level.'},
        {'code':'LEVEL_METADATA_MINIMAP','status':'Unknown','reason':'Original info.json spawn object names remapped; minimap size/offset/previews retained as provenance only. Combined minimap coordinate semantics and merged metadata not implemented.'},
    ]
    if len(stages)>1:
        result.append({'code':'SHARED_MATERIAL_DEFINITIONS','status':'Observed','reason':'Conflicting common names/mapTo include reachable MI_Comn_car_A_00; P2.1B isolation gate must resolve before full-stage pair packaging.'})
    if any(m['default_assumptions'] for m in remaps):
        result.append({'code':'OMITTED_POSITION_DEFAULTS','status':'Unknown','reason':'Preparation explicitly records source omitted positions; assumed origin semantics require native confirmation before activation.'})
    if any(any(r['resolution']!='unique' for r in m['references']) for m in remaps):
        result.append({'code':'UNRESOLVED_SCENE_REFERENCES','status':'Observed','reason':'Source symbolic references without unique same-stage scene targets retained in remapping report; no guessed replacement.'})
    return result


def build(source_dir, p1_dir, config_path, output):
    output = Path(output)
    if output.exists() and any(output.iterdir()):
        raise ValueError('Refuse overwrite of existing preparation; use a new empty output')
    config = json.loads(Path(config_path).read_text(encoding='utf-8-sig'))
    if config.get('architecture')!='one-loaded-level-all-12-stages-continuous-world' or config.get('runtime_authorized') is not False:
        raise ValueError('Single-level architecture / no-runtime authorization contract required')
    geometry_path, deps_path = Path(p1_dir)/'pilot_geometry_catalog.json', Path(p1_dir)/'dependencies.json'
    geometry = {s['stage_id']:s for s in json.loads(geometry_path.read_text(encoding='utf-8-sig'))['stages']}
    deps = {s['stage_id']:s for s in json.loads(deps_path.read_text(encoding='utf-8-sig'))['stages']}
    stages = {pilot:inspect_stage(source_dir,pilot,geometry[stage],deps[stage]) for pilot,(stage,_) in PILOTS.items()}
    for variant, pilots in config['variants'].items():
        directory = output/variant
        all_scene, all_forest, all_defs, remaps, manifests = [], [], {}, [], []
        for pilot in pilots:
            s, placement = stages[pilot], config['placements'][pilot]
            scene, remap = remap_scene(s['records'], pilot, placement, config['seed'])
            forest, defs = remap_forest(s['forests'],s['forest_definitions'],pilot,placement)
            all_scene.extend(scene); all_forest.extend(forest); all_defs.update(defs); remaps.append(remap)
            write_json(directory/'manifests'/(pilot+'_source_members.json'), s['inventory'])
            write_json(directory/'manifests'/(pilot+'_dependencies.json'), s['dependencies'])
            write_json(directory/'manifests'/(pilot+'_scene_remapping.json'), remap)
            write_json(directory/'manifests'/(pilot+'_controllers.json'), s['controllers'])
            write_json(directory/'manifests'/(pilot+'_forest_sources.json'), s['forest_sources'])
            info=json.loads(zip_read(source_dir,s,'info.json'))
            write_json(directory/'manifests'/(pilot+'_original_info.json'), info)
            write_json(directory/'manifests'/(pilot+'_prepared_info.json'), remap_info(info,remap))
            write_json(directory/'manifests'/(pilot+'_terrain.json'),s['terrain'])
            write_json(directory/'manifests'/(pilot+'_groundtypes.json'),s['groundtypes'])
            write_json(directory/'manifests'/(pilot+'_material_sources.json'),s['material_sources'])
            manifests.append({k:s[k] for k in ['pilot','stage','source_archive','sha256','stats']})
            manifests[-1].update(placement=placement, transformed_geometry_bounds={k:transformed_box(v,placement) for k,v in s['geometry']['bounds'].items()},
                                 transformed_forest_bounds=transformed_box(s['geometry']['forest_transform_assessment']['conservative_source_scene_bounds'],placement))
        # Nonstandard filenames and no info/mainLevel/ZIP intentionally prevent
        # confusing a complete metadata preparation with a validated game level.
        write_lines(directory/'prepared_scene.jsonl', all_scene)
        write_lines(directory/'prepared_forest.jsonl', all_forest)
        write_json(directory/'prepared_forest_types.json', all_defs)
        write_json(directory/'manifest.json', {'schema_version':'p22-preparation-1','status':'Proposed','runtime_ready':False,
            'architecture':config['architecture'],'level':config['level'],'variant':variant,'seed':config['seed'],
            'stages':manifests,'counts':{'scene_records':len(all_scene),'forest_placements':len(all_forest),'forest_types':len(all_defs)},
            'blockers':blockers(pilots, remaps), 'p1_catalog_sha256':sha(geometry_path),'p1_dependency_sha256':sha(deps_path),
            'config_sha256':sha(config_path),'omitted_source_scene_records':0,'omitted_forest_placements':0,
            'runtime_package_created':False, 'environment_owner_proposal':config['environment_owner_proposal']})
    if any(sha(Path(source_dir)/(stage+'.zip'))!=expected for stage,expected in PILOTS.values()):
        raise ValueError('Source archive hash changed during analysis')
    files = [{'path':p.relative_to(output).as_posix(),'sha256':sha(p),'size_bytes':p.stat().st_size}
             for p in sorted(output.rglob('*')) if p.is_file()]
    write_json(output/'build_ledger.json', {'schema_version':'p22-ledger-1','files':files,'source_hashes_verified_after':True,
                                         'stageable':False,'no_runtime_actions':True})
    return {'files':len(files),'variants':list(config['variants']),'stageable':False}


def zip_read(source_dir, stage, relative):
    with zipfile.ZipFile(Path(source_dir)/stage['source_archive']) as z:
        return z.read('levels/'+stage['stage']+'/'+relative)


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--source-dir',required=True); p.add_argument('--p1-dir',default='reports/p1')
    p.add_argument('--config',default='configs/p22_stage_assembly.json'); p.add_argument('--output',required=True)
    a = p.parse_args(); print(json.dumps(build(a.source_dir,a.p1_dir,a.config,a.output),sort_keys=True))


if __name__=='__main__':
    main()
