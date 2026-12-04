"""Bounded self-contained carG import. Never stage a profile or launch the game.

Only the two pinned, completely inspected source consumers are supported. This
is not a general COLLADA exporter or a full-stage loader. All imported payloads
and source-derived reports must stay in ignored private build directories.
"""
import argparse
import copy
import hashlib
import json
from pathlib import Path, PurePosixPath
import re
import uuid
import zipfile

import numpy as np

from p1_geometry import parse_dae
from p21_probe import sha, spawn_rotation
from p21b_material import read_consumer, environment, read_support, source_comparison
# Historical v1 builder remains reproducible after the P2.2R converter revision.
# New builds/tests use p22r_import and the strict source-span p22_dae module.
from p22_dae_v1 import convert_dae, verify_dae
from p22_registry import CanonicalRegistry, material_semantics

ROOT = Path(__file__).resolve().parents[1]
LEVEL = 'japan_p22_canonical'
CONFIG = ROOT / 'configs/p22_canonical.json'
SLOT = 'MI_Comn_car_A_00'
RIGHTS = {'status': 'Unknown', 'intended_use': 'private local technical experimentation',
          'modification_permission': 'Unknown', 'redistribution_permission': 'Unknown'}


def canonical(value):
    return json.dumps(value, sort_keys=True, separators=(',', ':'), allow_nan=False).encode('utf-8')


def digest(value):
    return hashlib.sha256(value).hexdigest()


def json_bytes(value):
    return (json.dumps(value, sort_keys=True, indent=2, allow_nan=False) + '\n').encode('utf-8')


def plain_json(data):
    def unique(pairs):
        result = {}
        for key, value in pairs:
            if key in result:
                raise ValueError('Duplicate JSON key: ' + key)
            result[key] = value
        return result
    return json.loads(data, object_pairs_hook=unique,
                      parse_constant=lambda x: (_ for _ in ()).throw(ValueError('Nonfinite JSON')))


def config_read(path):
    cfg = copy.deepcopy(path) if isinstance(path,dict) else plain_json(Path(path).read_text(encoding='utf-8-sig'))
    if (cfg.get('schema') != 'nsjt-carg-prototype-1' or cfg.get('level') != LEVEL
            or cfg.get('pilots') != ['akina', 'akagi'] or not isinstance(cfg.get('seed'), int)
            or cfg.get('yaw_degrees') != 0 or cfg.get('stage_scale') != 1):
        raise ValueError('Unsupported prototype configuration, yaw or scale')
    expected = {'schema','seed','level','pilots','targets_m','visibility_diagnostic_offset_m',
                'spawn_position_m','yaw_degrees','stage_scale','rights'}
    if set(cfg) != expected or set(cfg['targets_m']) != {'akina','akagi'}:
        raise ValueError('Unknown or missing prototype configuration')
    for value in [*cfg['targets_m'].values(), cfg['visibility_diagnostic_offset_m'], cfg['spawn_position_m']]:
        if np.asarray(value).shape != (3,) or not np.isfinite(value).all():
            raise ValueError('Invalid finite placement vector')
    return cfg


def safe_member(name):
    p = PurePosixPath(name)
    if not name or '\\' in name or p.is_absolute() or '..' in p.parts or ':' in name:
        raise ValueError('Unsafe archive member/output path: ' + name)
    return name


def source_archive(path):
    """Reject path/case aliases before using any case-folded VFS lookup."""
    with zipfile.ZipFile(path) as z:
        names = [safe_member(n) for n in z.namelist() if not n.endswith('/')]
        if len({n.casefold() for n in names}) != len(names):
            raise ValueError('Ambiguous archive names/case aliases')


def output_path(resource):
    return safe_member('levels/' + LEVEL + '/' + resource['output_path'])


def texture_extension(field):
    return {'baseColorMap':'.color.dds', 'normalMap':'.normal.dds',
            'roughnessMap':'.data.dds', 'opacityMap':'.data.dds'}[field]


def material_texture_edges(definition):
    """Typed pilot dialect; never leave unknown resource-bearing strings behind."""
    allowed = {'baseColorMap','normalMap','roughnessMap','opacityMap'}
    result = []
    if definition.get('class') != 'Material' or not isinstance(definition.get('Stages'), list):
        raise ValueError('Unsupported material class/stage representation')
    for i, stage in enumerate(definition['Stages']):
        if not isinstance(stage, dict):
            raise ValueError('Unsupported material stage')
        for field, value in stage.items():
            if field.endswith('Map') and value:
                if field not in allowed or not isinstance(value, str):
                    raise ValueError('Unsupported texture field: ' + field)
                result.append((i,field,value))
    known = {('Stages', i, f) for i, f, _ in result}
    def walk(value, keys=()):
        if isinstance(value, dict):
            for k,v in value.items():
                if k in ('cubemap','customShader','shaderData','inherit','parent','soundProfile') and v:
                    raise ValueError('Unsupported symbolic material dependency: '+k)
                walk(v, keys+(k,))
        elif isinstance(value, list):
            for i,v in enumerate(value): walk(v, keys+(i,))
        elif isinstance(value, str) and (value.startswith(('/', 'levels/', 'art/','assets/'))
                or re.search(r'\.(png|dds|dae|json|cs|lua)$', value, re.I)):
            if keys not in known:
                raise ValueError('Unsupported material reference: ' + repr(keys))
    walk(definition)
    return result


def obj(cfg, name, cls, parent=None, **fields):
    r = {'name':name, 'class':cls, 'persistentId':str(uuid.uuid5(uuid.NAMESPACE_URL,
         'nsjt/p22/' + str(cfg['seed']) + '/' + name)), **fields}
    if parent: r['__parent'] = parent
    return r


def instrumentation(names, materials):
    """Reuse inspected read-only query calls, without native editor preview/focus."""
    script = r'''-- Project-authored read-only observations, no registration or remapping.
local M = {}
local elapsed, pending = 0, false
local names = __NAMES__
local definitions = __MATERIALS__
local function material(name)
  local r={name=name}
  local m=scenetree.findObject(name)
  if not m or m.___type~="class<Material>" then r.unresolved=true; return r end
  r.definitionFile=m:getFileName(); r.mapTo=m:getField("mapTo",0)
  r.autoGenerated=m:isAutoGenerated();r.groundType=m:getField("groundType",0)
  r.layers={}
  for layer=0,3 do
    local maps={}
    for _,field in ipairs({"baseColorMap","normalMap","roughnessMap","opacityMap"}) do
      local path=m:getField(field,layer)
      local compiled=path and path:gsub("%.png$",".dds") or ""
      maps[field]={reference=path,compiledCandidate=compiled,
        compiledExists=(compiled~="" and FS:fileExists(compiled)) or false}
    end
    r.layers[tostring(layer)]=maps
  end
  return r
end
local function inspect()
  for _,name in ipairs(names) do
    local r={status="Observed",name=name}
    local ok,err=pcall(function()
      local o=assert(scenetree.findObject(name),"missing instance")
      r.shapeName=o:getField("shapeName",0);r.skin=o:getField("skin",0)
      r.collisionType=o:getField("collisionType",0);r.renderEnabled=o:isRenderEnabled()
      r.materials={};for _,n in pairs(o:getMaterialNames()) do table.insert(r.materials,material(n)) end
      r.targets={};for i=0,o:getTargetCount()-1 do table.insert(r.targets,o:getTargetName(i)) end
    end)
    if not ok then r.inspectionError=tostring(err) end
    log("I","P22_CANONICAL_CONSUMER",jsonEncode(r))
  end
  for _,name in ipairs(definitions) do
    local ok,r=pcall(material,name)
    log("I","P22_CANONICAL_DEFINITION",jsonEncode(ok and r or {name=name,inspectionError=tostring(r)}))
  end
end
function M.onClientStartMission() elapsed=0;pending=true end
function M.onUpdate(dtReal)
  if not pending then return end
  elapsed=elapsed+dtReal
  if elapsed>=3 then pending=false;inspect() end
end
return M
'''
    lua_list = lambda xs: '{' + ','.join(json.dumps(x) for x in xs) + '}'
    return script.replace('__NAMES__', lua_list(names)).replace('__MATERIALS__',lua_list(materials))


def assemble(sources, template, config=CONFIG, registry_in=None):
    cfg = config_read(config)
    registry = CanonicalRegistry.load(registry_in) if registry_in else CanonicalRegistry()
    consumers, resources, files, meshes, material_rows, texture_rows, instances = {}, {}, {}, [], [], [], []
    def put(path, data):
        safe_member(path)
        if path in files and files[path] != data:
            raise ValueError('Canonical output collision: ' + path)
        files[path] = data
    for pilot in cfg['pilots']:
        # Strict path inventory is independent of the established consumer reader.
        from p21_probe import PILOTS
        archive = Path(sources) / (PILOTS[pilot][0] + '.zip')
        source_archive(archive)
        c = read_consumer(sources, pilot)
        consumers[pilot] = c
        parsed_edges = material_texture_edges(c['definition'])
        if {(i,f,r) for i,f,r in parsed_edges} != {(t['layer'],t['field'],t['reference']) for t in c['textures']}:
            raise ValueError('Incomplete source material texture inventory')
        semantic = copy.deepcopy(c['definition'])
        generated = copy.deepcopy(c['definition'])
        deps = {}
        with zipfile.ZipFile(archive) as z:
            # Read duplicate-key-sensitive material JSON independently.
            original = plain_json(z.read(c['material_member']).decode('utf-8-sig'))[SLOT]
            if original != c['definition']: raise ValueError('Source material parser disagreement')
            for t in c['textures']:
                payload = z.read(t['member'])
                if payload[:4] != b'DDS ' or len(payload) < 128:
                    raise ValueError('Invalid or unsupported DDS payload')
                ext = texture_extension(t['field'])
                if not t['member'].lower().endswith(ext):
                    raise ValueError('Texture interpretation/suffix changed')
                tex = registry.register(resource_type='texture', archive_sha256=c['archive_sha256'],
                    virtual_path=t['member'], content_sha256=digest(payload),
                    semantics={'cooked_format':'dds','interpretation_suffix':ext},
                    context={'interpretation_suffix':ext}, equivalence='exact', extension=ext,
                    provenance={**RIGHTS,'archive_name':archive.name},
                    evidence={'status':'Verified by static test','basis':'identical DDS bytes and suffix interpretation'},
                    transformation_history=[{'operation':'relocate unchanged payload','version':1}])
                path = output_path(tex)
                put(path,payload)
                logical = '/' + path[:-4] + '.png'
                generated['Stages'][t['layer']][t['field']] = logical
                semantic['Stages'][t['layer']][t['field']] = 'canonical://' + tex['canonical_id']
                deps['Stages/%s/%s'%(t['layer'],t['field'])] = tex['canonical_id']
                texture_rows.append(dict(pilot=pilot,source=copy.deepcopy(t),canonical_id=tex['canonical_id'],
                    output=path,logical_reference=logical,payload_bytes=len(payload),unchanged_sha256=digest(payload)))
                resources[tex['canonical_id']] = tex
            mat = registry.register(resource_type='material',archive_sha256=c['archive_sha256'],
                virtual_path=c['material_member'],original_name=SLOT,
                content_sha256=c['definition_canonical_sha256'],semantics=material_semantics(semantic),
                dependencies=deps,equivalence='semantic',extension='.materials.json',
                provenance={**RIGHTS,'archive_name':archive.name,'container_sha256':c['material_member_sha256']},
                evidence={'status':'Verified by static test','complete_semantics':True,
                          'basis':'all source fields retained; only name/mapTo and typed texture refs normalized'},
                transformation_history=[{'operation':'namespace name/mapTo and rewrite typed texture references','version':1}])
            generated['name'] = generated['mapTo'] = mat['runtime_name']
            put(output_path(mat),json_bytes({mat['runtime_name']:generated}))
            resources[mat['canonical_id']] = mat
            material_rows.append(dict(pilot=pilot,source=copy.deepcopy(c['definition']),generated=generated,
                canonical_id=mat['canonical_id'],output=output_path(mat),
                source_member=c['material_member'],source_member_sha256=c['material_member_sha256'],
                changed_fields=['name','mapTo'] + ['Stages/%s/%s'%(t['layer'],t['field']) for t in c['textures']]))
            mesh_source = z.read(c['shape_member'])
        mesh = registry.register(resource_type='mesh',archive_sha256=c['archive_sha256'],
            virtual_path=c['shape_member'],content_sha256=c['shape_sha256'],
            semantics={'source_payload_sha256':c['shape_sha256'],'material_binding':mat['canonical_id'],
                       'preservation':'strict XML identity-only conversion v1'},
            dependencies={'material/'+SLOT:mat['canonical_id']},equivalence='unique',extension='.dae',
            provenance={**RIGHTS,'archive_name':archive.name},
            evidence={'status':'Verified by static test','basis':'distinct models retained; no geometry-equivalence dedup claim'},
            transformation_history=[{'operation':'material identities only','version':1}])
        mesh_bytes, comparison = convert_dae(mesh_source,{SLOT:mat['runtime_name']})
        verify_dae(mesh_source,mesh_bytes,{SLOT:mat['runtime_name']})
        put(output_path(mesh),mesh_bytes)
        resources[mesh['canonical_id']] = mesh
        meshes.append(dict(pilot=pilot,source_member=c['shape_member'],source_sha256=c['shape_sha256'],
            output=output_path(mesh),generated_sha256=digest(mesh_bytes),canonical_id=mesh['canonical_id'],
            slot_map={SLOT:mat['runtime_name']},comparison=comparison))
        for diagnostic in (False,True):
            src = c['source_scene']
            name = 'nsjt_' + pilot + ('_visibility_diagnostic' if diagnostic else '_original_flags')
            target = np.asarray(cfg['targets_m'][pilot],float)
            if diagnostic: target += cfg['visibility_diagnostic_offset_m']
            after = {k:copy.deepcopy(v) for k,v in src.items() if not k.startswith('_')
                     and k not in ('name','persistentId','position','__parent')}
            after.update(obj(cfg,name,'TSStatic','nsjt_props',position=target.tolist(),shapeName='/'+output_path(mesh)))
            if diagnostic: after['isRenderEnabled'] = True
            if 'skin' in after: raise ValueError('Unexpected source skin; no skin remapping in prototype')
            instances.append(dict(pilot=pilot,diagnostic_visibility=diagnostic,source=src,generated=after,
                translation_m=(target-np.asarray(src['position'])).tolist(),added_yaw_degrees=0,stage_scale=1))
    env = environment(template)
    for e in env:
        name = 'theLevelInfo' if e['class']=='LevelInfo' else 'nsjt_sky'
        e.update(obj(cfg,name,e['class'],'nsjt_environment'))
    support = read_support(template)
    floor = copy.deepcopy(support['generated_scene'])
    floor.update(obj(cfg,'nsjt_DIAGNOSTIC_SUPPORT_ONLY','GroundPlane','nsjt_environment',material='NSJT_DIAGNOSTIC_FLOOR'))
    floor_mat = copy.deepcopy(support['definition'])
    floor_mat['name'] = floor_mat['mapTo'] = 'NSJT_DIAGNOSTIC_FLOOR'
    base = 'levels/' + LEVEL + '/'
    put(base+'art/diagnostic_floor.materials.json',json_bytes({floor_mat['name']:floor_mat}))
    scenes = {
        'main/items.level.json':[obj(cfg,'MissionGroup','SimGroup')],
        'main/MissionGroup/items.level.json':[obj(cfg,'nsjt_props','SimGroup','MissionGroup'),
            obj(cfg,'nsjt_environment','SimGroup','MissionGroup'),obj(cfg,'PlayerDropPoints','SimGroup','MissionGroup')],
        'main/MissionGroup/nsjt_props/items.level.json':[r['generated'] for r in instances],
        'main/MissionGroup/nsjt_environment/items.level.json':env+[floor],
        'main/MissionGroup/PlayerDropPoints/items.level.json':[obj(cfg,'nsjt_spawn','SpawnSphere','PlayerDropPoints',
            position=cfg['spawn_position_m'],rotationMatrix=spawn_rotation([0,1]),dataBlock='SpawnSphereMarker',radius=1,enabled='1')]
    }
    for path, records in scenes.items():
        put(base+path,b''.join(canonical(r)+b'\n' for r in records))
    put(base+'info.json',json_bytes({'title':'NSJT P2.2 self-contained carG',
        'description':'Private source-equivalent material test. Labelled visibility instances/support floor. No road test.',
        'authors':'Local technical experiment','defaultSpawnPointName':'nsjt_spawn',
        'spawnPoints':[{'objectname':'nsjt_spawn','name':'Material inspection entry'}]}))
    put(base+'mainLevel.lua',instrumentation([r['generated']['name'] for r in instances],
        [r['generated']['name'] for r in material_rows]).encode('utf-8'))
    # Reuse only installed/project-authored metadata conventions, never source controllers.
    metadata = {'schema':'nsjt-carg-build-1','seed':cfg['seed'],'config':cfg,
        'status':'Verified by static test only; BeamNG runtime Unknown',
        'source_consumers':consumers,'source_comparison':source_comparison(consumers),
        'materials':material_rows,'meshes':meshes,'textures':texture_rows,'instances':instances,
        'support':support,'environment':env,'source_zip_runtime_dependencies':[],
        'registry_input':registry_in is not None,'active_resource_ids':sorted(resources),
        'base_game_dependency_policy':'Only inspected installed sky/environment/spawn and floor resources; see base_game_dependencies.json',
        'rights':RIGHTS}
    return files,metadata,registry


def validate_graph(files,metadata,base_game):
    """Validate actual generated resources, not merely a hash ledger."""
    errors,edges = [],[]
    def edge(owner,field,target,kind):
        edges.append({'owner':owner,'field':field,'target':target,'kind':kind})
    materials = {}
    for path,data in files.items():
        safe_member(path)
        if not path.startswith('levels/'+LEVEL+'/'):raise ValueError('Foreign level path')
        if path.endswith('.materials.json'):
            for key,m in plain_json(data).items():
                if key!=m['name'] or m['name'] in materials or any(x['mapTo']==m['mapTo'] for x in materials.values()):
                    raise ValueError('Duplicate or inconsistent runtime material identity')
                materials[key]=m
                for layer,field,ref in material_texture_edges(m):
                    target=ref.lstrip('/')
                    candidate=target[:-4]+'.dds' if target.endswith('.png') else target
                    if candidate in files: resolution='packaged-cooked-dds'
                    elif ref in base_game.get('paths',{}):resolution='verified-base-game'
                    else:raise ValueError('Unresolved required texture: '+ref)
                    edge(path,'Stages/%s/%s'%(layer,field),candidate,resolution)
    objects=[]
    for path,data in files.items():
        if path.endswith('/items.level.json'):
            objects.extend(plain_json(line) for line in data.decode().splitlines() if line)
    names=[o['name'] for o in objects]; ids=[o['persistentId'] for o in objects]
    if len(names)!=len(set(names)) or len(ids)!=len(set(ids)):
        raise ValueError('Duplicate scene names or persistent IDs')
    for o in objects:
        if o['class'] not in ('TSStatic','SimGroup','SpawnSphere','LevelInfo','ScatterSky','GroundPlane'):
            raise ValueError('Unsupported generated scene class: '+o['class'])
        if o.get('__parent') and o['__parent'] not in names:raise ValueError('Unresolved scene parent')
        if o['class']=='TSStatic':
            path=o['shapeName'].lstrip('/')
            if path not in files:raise ValueError('Unresolved shape reference')
            edge(o['name'],'shapeName',path,'packaged-mesh')
            parsed=parse_dae(files[path])
            if parsed['errors'] or parsed['unsupported']:raise ValueError('Generated DAE parsing/reference error')
            for m in parsed['materials'].values():
                if m['name'] not in materials or materials[m['name']]['mapTo']!=m['name']:
                    raise ValueError('Unresolved mesh material binding')
                edge(path,'DAE/material-name',m['name'],'packaged-material')
        if o['class']=='GroundPlane' and o['material'] not in materials:raise ValueError('Missing floor material')
        for field in ('globalEnviromentMap','flareType','moonMat','nightCubemap','dataBlock'):
            if o.get(field):
                if o[field] not in base_game.get('symbols',{}):raise ValueError('Unresolved base-game symbol: '+o[field])
                edge(o['name'],field,o[field],'verified-base-game-symbol')
        for field,value in o.items():
            if field.lower().endswith('gradientfile') and value:
                if value not in base_game.get('paths',{}):raise ValueError('Unresolved sky gradient')
                edge(o['name'],field,value,'verified-base-game')
    info=plain_json(files['levels/'+LEVEL+'/info.json'])
    for name in [info['defaultSpawnPointName']]+[x['objectname'] for x in info['spawnPoints']]:
        if name not in names:raise ValueError('Unresolved spawn metadata')
    if len([o for o in objects if o['class']=='TSStatic'])!=4:
        raise ValueError('Expected four labelled original/visibility instances')
    if any('/levels/gameproject_' in data.decode('utf-8','ignore').lower() for p,data in files.items()
           if not p.endswith(('.dds','.png'))):
        raise ValueError('Original level VFS dependency remains in generated runtime content')
    return {'status':'Verified by static test','required_unresolved':errors,'edges':sorted(edges,key=canonical),
            'scene_objects':len(objects),'materials':len(materials),'original_stage_zip_dependencies':0,
            'runtime_verified':False}


def check_base_game(base_game):
    """Every accepted external dependency needs installed byte evidence."""
    if base_game.get('schema')!='nsjt-base-game-dependencies-1':raise ValueError('Unknown dependency declaration')
    for r in base_game['evidence']:
        with zipfile.ZipFile(r['archive']) as z:
            if digest(z.read(r['member']))!=r['sha256']:raise ValueError('Base-game evidence changed')
    if not base_game['evidence']:raise ValueError('No base-game dependency evidence')
    from p22_base_game import inspect
    if base_game != inspect(Path(base_game['template_archive'])):
        raise ValueError('Base-game dependency declaration differs from installed typed inspection')


def package_bytes(files):
    import io
    out=io.BytesIO()
    with zipfile.ZipFile(out,'w',compression=zipfile.ZIP_DEFLATED,compresslevel=9) as z:
        for path,data in sorted(files.items()):
            info=zipfile.ZipInfo(safe_member(path),(2020,1,1,0,0,0))
            info.compress_type=zipfile.ZIP_DEFLATED;info.create_system=0;info.external_attr=0
            z.writestr(info,data,compresslevel=9)
    return out.getvalue()


def build(sources,template,output,base_game_file,config=CONFIG,registry_in=None):
    output=Path(output).resolve()
    # Refuse writing private derivatives outside the dedicated ignored build tree.
    if not output.is_relative_to(ROOT/'build/p22_canonical') or output.exists():
        raise ValueError('Use a new output under ignored build/p22_canonical; never overwrite')
    base_game=plain_json(Path(base_game_file).read_text(encoding='utf-8-sig'));check_base_game(base_game)
    files,metadata,registry=assemble(sources,template,config,registry_in)
    graph=validate_graph(files,metadata,base_game)
    payload=package_bytes(files)
    unique={r['output']:r for r in metadata['textures']}
    stats={'source_texture_references':len(metadata['textures']),'unique_texture_payloads':len(unique),
           'source_texture_bytes_including_repeated_uses':sum(r['payload_bytes'] for r in metadata['textures']),
           'packaged_texture_bytes':sum(r['payload_bytes'] for r in unique.values()),
           'texture_bytes_saved':sum(r['payload_bytes'] for r in metadata['textures'])-sum(r['payload_bytes'] for r in unique.values()),
           'source_meshes':2,'canonical_meshes':2,'source_material_variants':2,'canonical_material_variants':2,
           'level_file_count':len(files),'package_bytes':len(payload),'runtime_RAM_VRAM_FPS':'Unknown'}
    metadata['resource_counts']=stats
    output.mkdir(parents=True)
    for path,data in files.items():
        dest=output/path;dest.parent.mkdir(parents=True,exist_ok=True);dest.write_bytes(data)
    (output/'manifest.json').write_bytes(json_bytes(metadata))
    (output/'dependency_report.json').write_bytes(json_bytes(graph))
    (output/'deduplication_report.json').write_bytes(json_bytes(stats))
    (output/'mesh_verification.json').write_bytes(json_bytes(metadata['meshes']))
    (output/'base_game_dependencies.json').write_bytes(json_bytes(base_game))
    registry.save(output/'registry.json')
    (output/'japan_p22_canonical.zip').write_bytes(payload)
    ledger={p.relative_to(output).as_posix():sha(p) for p in sorted(output.rglob('*')) if p.is_file()}
    (output/'files.sha256.json').write_bytes(json_bytes(ledger))
    return verify(output)


def verify(output):
    output=Path(output)
    ledger=plain_json((output/'files.sha256.json').read_text())
    actual={p.relative_to(output).as_posix():sha(p) for p in sorted(output.rglob('*'))
            if p.is_file() and p.name!='files.sha256.json'}
    if ledger!=actual:raise ValueError('Build ledger mismatch')
    meta=plain_json((output/'manifest.json').read_text());base=plain_json((output/'base_game_dependencies.json').read_text())
    check_base_game(base)
    files={p.relative_to(output).as_posix():p.read_bytes() for p in (output/'levels').rglob('*') if p.is_file()}
    if validate_graph(files,meta,base)!=plain_json((output/'dependency_report.json').read_text()):
        raise ValueError('Dependency report does not match actual graph')
    with zipfile.ZipFile(output/'japan_p22_canonical.zip') as z:
        if len(z.namelist())!=len(set(z.namelist())) or {n:z.read(n) for n in z.namelist()}!=files:
            raise ValueError('Package differs from verified tree')
    if package_bytes(files)!=(output/'japan_p22_canonical.zip').read_bytes():
        raise ValueError('Noncanonical ZIP representation')
    reg=CanonicalRegistry.load(output/'registry.json')
    # Rebuild from actual immutable source inputs and persisted registry. This
    # independently checks scene/material fields and source-to-generated mapping.
    first=next(iter(meta['source_consumers'].values()))
    cfg=meta['config']
    config_read(cfg)
    template=Path(meta['support']['evidence'][0]['archive']).parent/'template.zip'
    expected,expected_meta,expected_reg=assemble(Path(first['archive']).parent,template,cfg,output/'registry.json')
    if expected!=files:raise ValueError('Source-to-generated content differs from exact approved transformations')
    for key in ('materials','meshes','textures','instances','source_consumers','source_comparison','active_resource_ids','support','environment'):
        if expected_meta[key]!=meta[key]:raise ValueError('Source manifest mismatch: '+key)
    return {'status':'Verified by static test only','runtime_status':'Unknown; no launch or staging',
            'package_sha256':sha(output/'japan_p22_canonical.zip'),'counts':meta['resource_counts'],
            'source_archive_hashes_unchanged':True,'source_geometry_verified':True,
            'original_source_zip_runtime_dependencies':0,'required_unresolved_references':0}


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    sub=parser.add_subparsers(dest='command',required=True)
    b=sub.add_parser('build')
    for k in ('sources','template','output','base-game'):b.add_argument('--'+k,type=Path,required=True)
    b.add_argument('--config',type=Path,default=CONFIG);b.add_argument('--registry-in',type=Path)
    v=sub.add_parser('verify');v.add_argument('output',type=Path)
    a=parser.parse_args()
    result=verify(a.output) if a.command=='verify' else build(a.sources,a.template,a.output,a.base_game,a.config,a.registry_in)
    print(json.dumps(result,indent=2))


if __name__=='__main__':main()
