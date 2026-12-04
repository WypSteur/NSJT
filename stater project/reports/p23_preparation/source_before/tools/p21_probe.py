"""Build private metadata-only road probes. Never stage a profile or launch BeamNG.

DAE, texture and source ZIP bytes are only read. Derived source material/scene
metadata is written to ignored build/, not embedded in project source control.
"""
import argparse
import copy
import hashlib
import json
from pathlib import Path
import uuid
import zipfile

import numpy as np
from p1_geometry import parse_dae, apply_transform, load_scene_records
from p1_endpoints import vertical_hits

LEVEL = 'japan_p21_probe'
PILOTS = {
    'akina': ('gameproject_akina_day_dry', '77c4c49f70443f873c80d9c72af1a91ca44df4eca89817fd18d6e6d4d27d4b4e',
              'sm_akina_dry_road_00_0a4b6d79_01ad46b0.dae'),
    'akagi': ('gameproject_akagi', '8573b3f93ac05dd3aab333a59218518917544c6f3f0ec4fbcf1661bd207ff63f',
              'sm_akagi_dry_road_00_6a158619_61066039.dae'),
}
OVERLAYS = {
    'akina': 'sm_akina_dry_roadline_00_579f59ef_516383a2.dae',
    'akagi': 'sm_akagi_dry_roadlinea_00_4d4fb694_1d232bd6.dae',
}


def sha(path):
    h = hashlib.sha256()
    with Path(path).open('rb') as stream:
        for block in iter(lambda: stream.read(1024*1024), b''):
            h.update(block)
    return h.hexdigest()


def dump(path, data):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data, indent=2, sort_keys=True) + '\n', encoding='utf-8')


def uid(name):
    return str(uuid.uuid5(uuid.NAMESPACE_URL, 'beamng-japan/p21/' + name))


def record(name, cls, parent=None, **fields):
    result = dict(name=name, **{'class': cls}, persistentId=uid(name), **fields)
    if parent:
        result['__parent'] = parent
    return result


def ndjson(path, records):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(''.join(json.dumps(r, sort_keys=True) + '\n' for r in records), encoding='utf-8')


def resolve_texture(reference, members):
    """Retain original reference; report exact/case-folded or compiled DDS candidate."""
    ref = reference.lstrip('/').lower()
    if ref in members:
        return {'reference': reference, 'member': members[ref], 'resolution': 'casefold-exact'}
    if ref.endswith('.png') and ref[:-4] + '.dds' in members:
        return {'reference': reference, 'member': members[ref[:-4] + '.dds'],
                'resolution': 'compiled-dds-candidate; runtime resolution unverified'}
    raise ValueError('Unresolved texture: ' + reference)


def read_chain(directory, pilot, markings=False):
    stage, expected, leaf = PILOTS[pilot]
    if markings:
        leaf=OVERLAYS[pilot]
    source = Path(directory) / (stage + '.zip')
    if sha(source) != expected:
        raise ValueError('Source ZIP hash differs from P0: ' + stage)
    with zipfile.ZipFile(source) as z:
        members = {n.lower(): n for n in z.namelist()}
        shapes = [n for n in z.namelist() if n.lower().endswith('/' + leaf)]
        if len(shapes) != 1:
            raise ValueError('Ambiguous source shape')
        shape = shapes[0]
        scenes = [r for r in load_scene_records(z)
                  if r.get('shapeName', '').lstrip('/').lower() == shape.lower()]
        if len(scenes) != 1:
            raise ValueError('Expected one original road instance')
        original = scenes[0]
        expected_collision='None' if markings and pilot=='akina' else 'Visible Mesh Final'
        if original.get('collisionType') != expected_collision or original.get('isRenderEnabled') is not False:
            raise ValueError('Original road contract changed')
        for key, default in [('position', [0,0,0]), ('scale', [1,1,1]),
                             ('rotationMatrix', [1,0,0,0,1,0,0,0,1])]:
            if original.get(key, default) != default:
                raise ValueError('Revisit nonidentity source scene transform: ' + key)
        parsed = parse_dae(z.read(shape))
        if parsed['errors'] or parsed['unsupported']:
            raise ValueError('Unsupported road DAE')
        if parsed['unit_meter']!=1 or parsed['up_axis']!='Z_UP':
            raise ValueError('Source frame no longer metre/Z_UP')
        triangles, slots = [], set()
        for instance in parsed['instances']:
            geometry = parsed['geometries'][instance['geometry_id']]
            for primitive in geometry['primitives']:
                if len(primitive['triangles']):
                    triangles.append(apply_transform(primitive['triangles'], instance['matrix']))
                    target=instance['material_bindings'].get(primitive['material'],primitive['material'])
                    material=parsed['materials'].get(target)
                    if not material or not material.get('name'):
                        raise ValueError('Missing DAE material target/name')
                    slots.add(material['name'])
        triangles = np.concatenate(triangles)
        materials, origins, textures = {}, {}, []
        for member in z.namelist():
            if member.lower().endswith('materials.json'):
                for name, definition in json.loads(z.read(member)).items():
                    if definition.get('mapTo') in slots:
                        if name in materials:
                            raise ValueError('Ambiguous selected material definition')
                        materials[name] = definition
                        origins[name] = {'member': member, 'entry': name,
                                         'member_sha256': hashlib.sha256(z.read(member)).hexdigest()}
                        for layer, data in enumerate(definition.get('Stages', [])):
                            for field, value in data.items():
                                if isinstance(value, str) and field.endswith('Map') and value:
                                    item = resolve_texture(value, members)
                                    item.update(material=name, layer=layer, field=field,
                                                payload_sha256=hashlib.sha256(z.read(item['member'])).hexdigest())
                                    textures.append(item)
        if set(m['mapTo'] for m in materials.values()) != slots:
            raise ValueError('Incomplete material slot coverage')
        # Geometry-backed interior point, not an AI-only nominated road surface.
        area = np.linalg.norm(np.cross(triangles[:,1]-triangles[:,0], triangles[:,2]-triangles[:,0]), axis=1)
        normals = np.cross(triangles[:,1]-triangles[:,0], triangles[:,2]-triangles[:,0])
        centers = triangles.mean(axis=1)
        eligible = np.flatnonzero((area > (1e-8 if markings else 1)) & (np.abs(normals[:,2]) / np.maximum(area, 1e-12) > .8))
        if not len(eligible):
            raise ValueError('No supported near-horizontal spawn triangle')
        center = (triangles.min(axis=(0,1)) + triangles.max(axis=(0,1))) / 2
        index = int(eligible[np.argmin(np.linalg.norm(centers[eligible,:2]-center[:2], axis=1))])
        support = centers[index]
        return dict(pilot=pilot, role='markings' if markings else 'road', stage=stage, archive=str(source.resolve()), sha256=expected,
                    shape=shape, shape_sha256=hashlib.sha256(z.read(shape)).hexdigest(),
                    source_scene=original, slots=sorted(slots), materials=materials,
                    material_origins=origins, textures=textures, triangles=triangles,
                    support= support, support_triangle=index,
                    bounds=[triangles.min(axis=(0,1)).tolist(), triangles.max(axis=(0,1)).tolist()])


def spawn_rotation(forward_xy):
    """Empirically calibrated pure-yaw marker, not a general engine transform API.

    Control's old marker predicted [dx,-dy], matching the three-second sample
    within .087 degrees. Installed levels.lua and spawn.lua each add 180 yaw;
    native vehicle -Y and column-major interpretation explain that observation.
    This candidate therefore maps native -Y to [dx,dy]. Verify it in-game.
    """
    direction=np.asarray(forward_xy,float)
    if direction.shape!=(2,) or not np.isfinite(direction).all() or np.linalg.norm(direction)<1e-10:
        raise ValueError('Invalid spawn direction')
    dx,dy=(direction/np.linalg.norm(direction)).tolist()
    return [-dy,dx,0,-dx,-dy,0,0,0,1]


def placement(chain, target):
    # Yaw zero is intentional: preserve source road orientation and bank exactly.
    translation = np.asarray(target, float) - chain['support']
    matrix = np.eye(4); matrix[:3,3] = translation
    bounds = np.array(chain['bounds']) + translation
    points=chain['triangles'][:,:,:2].reshape(-1,2)
    _,vectors=np.linalg.eigh(np.cov(points.T));direction=vectors[:,-1]
    if direction[1]<0:direction=-direction
    marker_rotation=spawn_rotation(direction)
    return dict(translation_m=translation.tolist(), yaw_degrees=0, scale=[1,1,1],
                matrix_column_vectors=matrix.tolist(), world_bounds_m=bounds.tolist(),
                surface_support_m=list(target), spawn_position_m=(np.asarray(target)+[0,0,1.5]).tolist(),
                spawn_rotation_matrix=marker_rotation,proposed_spawn_forward_xy=direction.tolist(),
                spawn_orientation_status='Proposed correction calibrated against Control sample; two installed 180-yaw corrections and native -Y; verify first-update and settled heading',
                spawn_clearance_m=1.5, spawn_clearance_status='Proposed; vehicle settling unverified')


def instrumentation(pilots, slots):
    # APIs have concrete installed 0.40.4 callsites; see research/conventions.md.
    names = ','.join('"p21_' + p + '_' + role + '"' for p in pilots for role in ('road','markings'))
    return '''-- Generated read-only P2.1 diagnostics; no registration, physics mutation or source controller.
local M = {}
local elapsed, pending, initialPending = 0, false, false
local function inspect(sample)
  local result = {status="Observed", sample=sample, expectedSlots=''' + '{' + ','.join('"'+s+'"' for s in slots) + '}' + ''', roads={}}
  for _, name in ipairs({''' + names + '''}) do
    local r = {name=name}
    local ok, err = pcall(function()
      local obj = scenetree.findObject(name)
      assert(obj, "missing road object")
      r.renderEnabled = obj:isRenderEnabled()
      r.collisionType = obj:getField("collisionType", 0)
      r.shapeName = obj:getField("shapeName", 0)
      r.materials = {}
      for _, materialName in pairs(obj:getMaterialNames()) do
        local row = {name=materialName}
        local mat = scenetree.findObject(materialName)
        if mat and mat.___type == "class<Material>" then
          row.definitionFile = mat:getFileName()
          row.mapTo = mat:getField("mapTo",0)
          row.groundType = mat:getField("groundType",0)
          row.autoGenerated = mat:isAutoGenerated()
          row.layers = {}
          for layer=0,3 do
            local maps={}
            for _, field in ipairs({"baseColorMap","normalMap","opacityMap","roughnessMap"}) do
              local path=mat:getField(field,layer)
              local compiled=path and path:gsub("%.png$",".dds") or ""
              maps[field]={reference=path, vfsExists=(path and path~="" and FS:fileExists(path)) or false,
                compiledCandidate=compiled, compiledExists=(compiled~="" and FS:fileExists(compiled)) or false}
            end
            row.layers[tostring(layer)]=maps
          end
        else row.unresolved=true end
        table.insert(r.materials,row)
      end
    end)
    if not ok then r.inspectionError=tostring(err) end
    table.insert(result.roads,r)
  end
  local ok, err=pcall(function()
    local vehicle=getPlayerVehicle(0)
    if vehicle then
      local p=vehicle:getPosition(); local d=vehicle:getDirectionVector()
      result.vehicle={position={p.x,p.y,p.z},forward={d.x,d.y,d.z}}
    else result.vehicleMissing=true end
  end)
  if not ok then result.vehicleInspectionError=tostring(err) end
  log("I","P21_PROBE",jsonEncode(result))
end
function M.onClientStartMission() elapsed=0; pending=true; initialPending=true end
function M.onUpdate(dtReal)
  if not pending then return end
  elapsed=elapsed+dtReal
  if initialPending then initialPending=false; inspect("first-update") end
  if elapsed>=3 then pending=false; inspect("settled3s") end
end
return M
'''


def level_card(path, variant):
    """Project-authored technical selector card, no copied source artwork."""
    from matplotlib.figure import Figure
    from matplotlib.backends.backend_agg import FigureCanvasAgg
    figure=Figure(figsize=(6.4,3.6),dpi=100,facecolor='#162632')
    canvas=FigureCanvasAgg(figure)
    figure.text(.08,.74,'P2.1 ROAD PROBE',color='white',fontsize=22)
    figure.text(.08,.50,'Akina control' if variant=='control' else 'Akina + Akagi pair',color='#a8d6ef',fontsize=20)
    figure.text(.08,.23,'Technical fixture / no support floor / local only',color='white',fontsize=10)
    canvas.print_png(path,metadata={'Software':'beamng-japan p21 fixture'})


def build_variant(output, variant, chains, environment, template_hash):
    pilots = ['akina'] if variant == 'control' else ['akina','akagi']
    root = Path(output) / variant
    level = root / 'levels' / LEVEL
    if root.exists():
        raise ValueError('Output exists; choose a fresh output directory, never overwrite')
    # Selected patches are small; derive second X from both actual bounds plus 25 m gap.
    placements = {'akina': placement(chains['akina'], [0,0,30])}
    amax = max(c['bounds'][1][0] for c in (chains['akina'],chains['akina']['overlay'])) + placements['akina']['translation_m'][0]
    bmin_relative = min(c['bounds'][0][0] for c in (chains['akagi'],chains['akagi']['overlay'])) - chains['akagi']['support'][0]
    placements['akagi'] = placement(chains['akagi'], [amax+25-bmin_relative, 0, 30])
    info = dict(title='P2.1 Road Probe - '+variant, description='Private technical test; no support floor. Original source ZIP dependencies required.',
                authors='Local technical probe', defaultSpawnPointName='p21_spawn_akina',
                spawnPoints=[dict(objectname='p21_spawn_'+p, name=p.title()+' road patch') for p in pilots])
    dump(level/'info.json', info)
    level_card(level/'_preview.png',variant)
    ndjson(level/'main/items.level.json', [record('MissionGroup','SimGroup')])
    groups=[record('p21_roads','SimGroup','MissionGroup'),record('PlayerDropPoints','SimGroup','MissionGroup'),
            record('p21_environment','SimGroup','MissionGroup')]
    ndjson(level/'main/MissionGroup/items.level.json', groups)
    road_records=[]; spawns=[]; dependencies=[]; materials={}
    for p in pilots:
        pose=placements[p]
        for c in (chains[p],chains[p]['overlay']):
            road={k:copy.deepcopy(v) for k,v in c['source_scene'].items()
                  if not k.startswith('_') and k not in ('name','persistentId','position','rotationMatrix','scale')}
            road.update(record('p21_'+p+'_'+c['role'],'TSStatic','p21_roads',
                               position=pose['translation_m'], scale=[1,1,1],
                               rotationMatrix=[1,0,0,0,1,0,0,0,1]))
            road_records.append(road)
            materials.update(c['materials'])
            dependencies.append({k:v for k,v in c.items() if k not in ('triangles','materials','support','overlay')})
            dependencies[-1]['placement']=copy.deepcopy(pose)
            dependencies[-1]['placement']['world_bounds_m']=(np.array(c['bounds'])+pose['translation_m']).tolist()
            dependencies[-1]['placement']['surface_support_m']=(c['support']+pose['translation_m']).tolist()
            dependencies[-1]['support_triangle_vertices_source_m']=c['triangles'][c['support_triangle']].tolist()
        spawns.append(record('p21_spawn_'+p,'SpawnSphere','PlayerDropPoints',position=pose['spawn_position_m'],
                             rotationMatrix=pose['spawn_rotation_matrix'],dataBlock='SpawnSphereMarker',radius=1,enabled='1'))
    ndjson(level/'main/MissionGroup/p21_roads/items.level.json',road_records)
    ndjson(level/'main/MissionGroup/PlayerDropPoints/items.level.json',spawns)
    ndjson(level/'main/MissionGroup/p21_environment/items.level.json',environment)
    dump(level/'art/road_subset.materials.json',materials)
    (level/'mainLevel.lua').write_text(instrumentation(pilots,sorted(materials)),encoding='utf-8')
    manifest=dict(schema='p21-probe-2', status='Verified by static tests only; runtime Unknown',
                  variant=variant, level=LEVEL, dependencies=dependencies, template_sha256=template_hash,
                  terrain_or_floor=False, diagnostic_rendering_instances=False,
                  generated_fixture_changes=['Correct pure-yaw spawn marker using Control evidence','First-update and settled pose diagnostics','Project-authored selector card'],
                  rendering_semantics='Original isRenderEnabled:false preserved. Failure/invisibility stops the experiment; no auto-toggle.',
                  material_policy='Exact selected source definitions copied to active-level metadata; original names/mapTo/texture references unchanged.',
                  rights='Unknown; private local only; generated third-party metadata excluded from Git')
    dump(root/'manifest.json',manifest)
    files={str(p.relative_to(root)).replace('\\','/'):sha(p) for p in sorted(root.rglob('*')) if p.is_file()}
    dump(root/'files.sha256.json',files)
    return manifest


def build(directory, template, output):
    output=Path(output)
    if output.exists():
        raise ValueError('Build root exists; use a fresh output root')
    chains={p:read_chain(directory,p) for p in PILOTS}
    for p in PILOTS:
        chains[p]['overlay']=read_chain(directory,p,markings=True)
    with zipfile.ZipFile(template) as z:
        member='levels/template/main/MissionGroup/sky_and_sun/items.level.json'
        env=[]
        for line in z.read(member).decode('utf-8-sig').splitlines():
            r=json.loads(line)
            if r['class'] in ('LevelInfo','ScatterSky'):
                r['name']='theLevelInfo' if r['class']=='LevelInfo' else 'p21_sky'
                r['persistentId']=uid(r['name']);r['__parent']='p21_environment'
                if r['class']=='LevelInfo':
                    r['fogDensity']=0;r['visibleDistance']=1500
                env.append(r)
        if len(env)!=2:
            raise ValueError('Template environment convention changed')
    # Both sources are rehashed after parsing, before producing derived output.
    for c in chains.values():
        if sha(c['archive'])!=c['sha256']: raise ValueError('Source changed during read')
    manifests=[build_variant(output,v,chains,env,sha(template)) for v in ('control','pair')]
    verify(output)
    return manifests


def verify(output):
    """Validate actual generated metadata, source references and file ledger."""
    result={}
    for variant in ('control','pair'):
        root=Path(output)/variant
        manifest=json.loads((root/'manifest.json').read_text())
        files=json.loads((root/'files.sha256.json').read_text())
        actual={str(p.relative_to(root)).replace('\\','/') for p in root.rglob('*') if p.is_file()}
        if actual != set(files)|{'files.sha256.json'} or not all(sha(root/p)==h for p,h in files.items()):
            raise ValueError('Build file set or content differs from ledger')
        level=root/'levels'/LEVEL
        objects=[]
        for p in (level/'main').rglob('items.level.json'):
            objects.extend(json.loads(line) for line in p.read_text().splitlines() if line.strip())
        names=[o['name'] for o in objects]; ids=[o['persistentId'] for o in objects]
        if len(names)!=len(set(names)) or len(ids)!=len(set(ids)):
            raise ValueError('Duplicate probe names/IDs')
        if any(o.get('__parent') not in names for o in objects if '__parent' in o):
            raise ValueError('Missing parent')
        if any(o['class'] not in ('SimGroup','SpawnSphere','TSStatic','ScatterSky','LevelInfo') for o in objects):
            raise ValueError('Unexpected support/collision class')
        roads=[o for o in objects if o['class']=='TSStatic']
        mats=json.loads((level/'art/road_subset.materials.json').read_text())
        if len(roads)!=(2 if variant=='control' else 4): raise ValueError('Wrong road-chain count')
        for dep,road in zip(manifest['dependencies'],roads):
            if road['name']!='p21_'+dep['pilot']+'_'+dep['role']:
                road=next(o for o in roads if o['name']=='p21_'+dep['pilot']+'_'+dep['role'])
            if sha(dep['archive'])!=dep['sha256']: raise ValueError('Source archive changed')
            with zipfile.ZipFile(dep['archive']) as z:
                if hashlib.sha256(z.read(dep['shape'])).hexdigest()!=dep['shape_sha256']:
                    raise ValueError('Geometry reference changed')
                parsed=parse_dae(z.read(dep['shape']))
                source_triangles=np.concatenate([apply_transform(g['triangles'],i['matrix'])
                    for i in parsed['instances'] for g in parsed['geometries'][i['geometry_id']]['primitives'] if len(g['triangles'])])
                if not np.allclose(source_triangles[dep['support_triangle']],dep['support_triangle_vertices_source_m'],rtol=0,atol=1e-10):
                    raise ValueError('Support vertices are not the referenced source triangle')
                for texture in dep['textures']:
                    if hashlib.sha256(z.read(texture['member'])).hexdigest()!=texture['payload_sha256']:
                        raise ValueError('Texture payload reference changed')
                for name,origin in dep['material_origins'].items():
                    if mats[name]!=json.loads(z.read(origin['member']))[name]:
                        raise ValueError('Material definition mutated')
            for k,v in dep['source_scene'].items():
                if not k.startswith('_') and k not in ('name','persistentId','__parent','position','rotationMatrix','scale') and road.get(k)!=v:
                    raise ValueError('Source road relationship changed: '+k)
            pose=dep['placement'];matrix=np.array(pose['matrix_column_vectors'])
            actual_bounds=np.array([source_triangles.min(axis=(0,1)),source_triangles.max(axis=(0,1))])+matrix[:3,3]
            if not np.allclose(actual_bounds,pose['world_bounds_m'],rtol=0,atol=1e-8):
                raise ValueError('Bounds do not match original geometry placement')
            if (not np.allclose(matrix[:3,:3],np.eye(3)) or road['scale']!=[1,1,1]
                or not np.allclose(road['position'],matrix[:3,3])
                or not np.allclose(road['rotationMatrix'],np.eye(3).ravel())
                or not np.allclose(pose['translation_m'],matrix[:3,3])):
                raise ValueError('Non-rigid placement')
            tri=apply_transform(np.array(dep['support_triangle_vertices_source_m']),matrix)
            hits=vertical_hits(tri.reshape(1,3,3),pose['surface_support_m'][:2])
            if not hits or abs(hits[0]['point'][2]-pose['surface_support_m'][2])>1e-7:
                raise ValueError('Spawn has no source road triangle support')
            if dep['role']=='road':
                spawn=next(o for o in objects if o['name']=='p21_spawn_'+dep['pilot'])
                expected=np.array(pose['surface_support_m'])+[0,0,1.5]
                if (not np.allclose(spawn['position'],expected,rtol=0,atol=1e-8)
                    or not np.allclose(pose['spawn_position_m'],expected,rtol=0,atol=1e-8)
                    or not np.allclose(spawn['rotationMatrix'],pose['spawn_rotation_matrix'],rtol=0,atol=1e-10)):
                    raise ValueError('Actual spawn differs from geometry-supported placement')
            if min(np.array(pose['world_bounds_m'])[:,2]) <= 0:
                raise ValueError('Road placement below intended void clearance')
        if variant=='pair':
            amax=max(d['placement']['world_bounds_m'][1][0] for d in manifest['dependencies'] if d['pilot']=='akina')
            bmin=min(d['placement']['world_bounds_m'][0][0] for d in manifest['dependencies'] if d['pilot']=='akagi')
            if bmin-amax < 24.999999: raise ValueError('Patch bounds overlap')
        result[variant]=dict(roads=len(roads),materials=len(mats),runtime_verified=False,
                             source_hashes=True,ledger=True,geometry_supported_spawn=True,no_support_floor=True)
    return result


def main():
    p=argparse.ArgumentParser(description=__doc__)
    sub=p.add_subparsers(dest='command',required=True)
    b=sub.add_parser('build');b.add_argument('--sources',type=Path,required=True);b.add_argument('--template',type=Path,required=True);b.add_argument('--output',type=Path,required=True)
    v=sub.add_parser('verify');v.add_argument('output',type=Path)
    a=p.parse_args()
    if a.command=='build':
        build(a.sources,a.template,a.output);print('Built both metadata-only variants; no runtime staging or game start.')
    else: print(json.dumps(verify(a.output),indent=2))


if __name__=='__main__': main()
