"""Private two-prop material fixtures; no staging, extraction or game launch.

Source mesh/texture bytes stay in immutable ZIPs. Source material dictionaries
and scene records are derived metadata, written only into the caller's ignored
build directory. Order variants characterize a conflict, never solve it.
"""
import argparse
import copy
import hashlib
import json
from pathlib import Path
import re
import uuid
import zipfile

import numpy as np

from p1_geometry import apply_transform, load_scene_records, parse_dae
from p21_probe import PILOTS, dump, ndjson, resolve_texture, sha, spawn_rotation

LEVEL = 'japan_p21b_material'
SLOT = 'MI_Comn_car_A_00'
LEAF = 'sm_comn_carg_00_47539089_31c6f84c.dae'
VARIANTS = ('order_ab', 'order_ba', 'skin')
CONFIG = Path(__file__).resolve().parents[1] / 'configs/p21b_material.json'


def canonical(value):
    return json.dumps(value, sort_keys=True, separators=(',', ':')).encode('utf-8')


def digest(data):
    return hashlib.sha256(data).hexdigest()


def record(name, cls, parent=None, **fields):
    result = dict(name=name, **{'class': cls}, persistentId=str(uuid.uuid5(
        uuid.NAMESPACE_URL, 'beamng-japan/p21b/' + name)), **fields)
    if parent:
        result['__parent'] = parent
    return result


def normalize_root(value):
    if isinstance(value, str):
        return re.sub(r'/levels/gameproject_(?:akina_day_dry|akagi)/',
                      '/levels/STAGE/', value, flags=re.IGNORECASE)
    if isinstance(value, list):
        return [normalize_root(x) for x in value]
    if isinstance(value, dict):
        return {k: normalize_root(v) for k, v in value.items()}
    return value


def read_consumer(sources, pilot):
    stage, pin, _ = PILOTS[pilot]
    source = Path(sources) / (stage + '.zip')
    if sha(source) != pin:
        raise ValueError('Source archive changed: ' + stage)
    with zipfile.ZipFile(source) as z:
        members = {n.lower(): n for n in z.namelist()}
        shapes = [n for n in z.namelist() if n.lower().endswith('/' + LEAF)]
        if len(shapes) != 1:
            raise ValueError('Expected unique carG mesh')
        shape = shapes[0]
        scenes = [r for r in load_scene_records(z)
                  if r.get('shapeName', '').lstrip('/').lower() == shape.lower()]
        if len(scenes) != 1:
            raise ValueError('Expected one source carG scene consumer')
        scene = scenes[0]
        if (scene.get('collisionType') != 'None' or scene.get('decalType') != 'None'
                or scene.get('isRenderEnabled') is not False):
            raise ValueError('Source consumer settings changed')
        dae = parse_dae(z.read(shape))
        if dae['errors'] or dae['unsupported'] or dae['unit_meter'] != 1 or dae['up_axis'] != 'Z_UP':
            raise ValueError('Unsupported source carG geometry')
        triangles, slots = [], set()
        for inst in dae['instances']:
            for primitive in dae['geometries'][inst['geometry_id']]['primitives']:
                triangles.append(apply_transform(primitive['triangles'], inst['matrix']))
                target = inst['material_bindings'].get(primitive['material'], primitive['material'])
                slots.add(dae['materials'][target]['name'])
        triangles = np.concatenate(triangles)
        if slots != {SLOT} or len(triangles) != 486:
            raise ValueError('Selected source consumer slot/geometry changed')
        material_member = 'levels/' + stage + '/art/gameproject/unrealengine.materials.json'
        definition = json.loads(z.read(material_member))[SLOT]
        if definition['name'] != SLOT or definition['mapTo'] != SLOT or definition['class'] != 'Material':
            raise ValueError('Unexpected original material identity')
        textures = []
        for layer, data in enumerate(definition.get('Stages', [])):
            for field, reference in data.items():
                if isinstance(reference, str) and field.endswith('Map') and reference:
                    item = resolve_texture(reference, members)
                    item.update(layer=layer, field=field, payload_sha256=digest(z.read(item['member'])))
                    textures.append(item)
        result = dict(pilot=pilot, archive=str(source.resolve()), archive_sha256=pin,
                      shape_member=shape, shape_sha256=digest(z.read(shape)),
                      source_scene=scene, material_member=material_member,
                      material_member_sha256=digest(z.read(material_member)),
                      definition=definition, definition_canonical_sha256=digest(canonical(definition)),
                      textures=textures, triangle_count=len(triangles), slots=sorted(slots),
                      local_bounds_m=[triangles.min((0, 1)).tolist(), triangles.max((0, 1)).tolist()],
                      triangle_numeric_sha256=digest(np.asarray(triangles, dtype='<f8').tobytes()))
    if sha(source) != pin:
        raise ValueError('Source changed while reading')
    return result


def source_comparison(consumers):
    a, b = consumers['akina'], consumers['akagi']
    an, bn = normalize_root(a['definition']), normalize_root(b['definition'])
    ac = copy.deepcopy(an)
    opacity = ac['Stages'][0].pop('opacityMap', None)
    common = ('baseColorMap', 'normalMap', 'roughnessMap')
    hashes = {p: {r['field']: r['payload_sha256'] for r in c['textures'] if r['layer'] == 0}
              for p, c in consumers.items()}
    return dict(status='Observed static source evidence; runtime untested',
                same_dae_payload=a['shape_sha256'] == b['shape_sha256'],
                same_numeric_triangles=a['triangle_numeric_sha256'] == b['triangle_numeric_sha256'],
                same_local_bounds=a['local_bounds_m'] == b['local_bounds_m'],
                normalized_equal=an == bn,
                normalized_equal_after_removing_akina_opacity=ac == bn,
                akina_normalized_opacity=opacity,
                akagi_opacity_field_present='opacityMap' in bn['Stages'][0],
                common_texture_payloads_equal={f: hashes['akina'][f] == hashes['akagi'][f] for f in common})


def material_target(pilot):
    return 'p21b_' + pilot + '_' + SLOT


def generated_material(consumer, isolated=False):
    definition = copy.deepcopy(consumer['definition'])
    if isolated:
        definition['name'] = definition['mapTo'] = material_target(consumer['pilot'])
    return definition


def instrumentation(variant, names):
    """Read-only compact records; never register/remap materials from Lua.

    getMaterialNames/getFileName have installed Material Editor call sites.
    getTargetCount/getTargetName are in official TSStatic docs; native coverage
    is explicitly guarded and failure remains evidence, not an inferred result.
    """
    template = r'''-- Generated P2.1B read-only diagnostics; scene skin is the ONLY remapping.
local M = {}
local elapsed, pending, initial = 0, false, false
local names = __NAMES__
local function material(name)
  local r={name=name}
  local ok,err=pcall(function()
    local m=scenetree.findObject(name)
    if not m or m.___type~="class<Material>" then r.unresolved=true; return end
    r.definitionFile=m:getFileName(); r.mapTo=m:getField("mapTo",0)
    r.autoGenerated=m:isAutoGenerated(); r.groundType=m:getField("groundType",0)
    r.layers={}
    for layer=0,3 do
      local maps={}
      for _,field in ipairs({"baseColorMap","normalMap","opacityMap","roughnessMap"}) do
        local path=m:getField(field,layer)
        local compiled=path and path:gsub("%.png$",".dds") or ""
        maps[field]={reference=path,vfsExists=(path and path~="" and FS:fileExists(path)) or false,
          compiledCandidate=compiled,compiledExists=(compiled~="" and FS:fileExists(compiled)) or false}
      end
      r.layers[tostring(layer)]=maps
    end
  end)
  if not ok then r.inspectionError=tostring(err) end
  return r
end
local function inspect(sample)
  for _,name in ipairs(names) do
    local r={status="Observed",variant="__VARIANT__",sample=sample,name=name}
    local ok,err=pcall(function()
      local obj=scenetree.findObject(name); assert(obj,"missing prop")
      r.shapeName=obj:getField("shapeName",0); r.skin=obj:getField("skin",0)
      r.renderEnabled=obj:isRenderEnabled(); r.collisionType=obj:getField("collisionType",0)
      r.decalType=obj:getField("decalType",0); r.materials={}
      for _,n in pairs(obj:getMaterialNames()) do table.insert(r.materials,material(n)) end
      local tok,terr=pcall(function()
        r.targets={}
        for i=0,obj:getTargetCount()-1 do table.insert(r.targets,obj:getTargetName(i)) end
      end)
      if not tok then r.targetInspectionError=tostring(terr) end
    end)
    if not ok then r.inspectionError=tostring(err) end
    log("I","P21B_PROP",jsonEncode(r))
  end
  for _,name in ipairs({"MI_Comn_car_A_00","p21b_akina_MI_Comn_car_A_00","p21b_akagi_MI_Comn_car_A_00"}) do
    local r=material(name);r.variant="__VARIANT__";r.sample=sample
    log("I","P21B_DEFINITION",jsonEncode(r))
  end
end
function M.onClientStartMission() elapsed=0;pending=true;initial=true end
function M.onUpdate(dtReal)
  if not pending then return end
  elapsed=elapsed+dtReal
  if initial then initial=false;inspect("first-update") end
  if elapsed>=3 then pending=false;inspect("callback-target-3s") end
end
return M
'''
    # Names and variants are closed generator constants, not arbitrary Lua text.
    return template.replace('__NAMES__', '{' + ','.join(json.dumps(n) for n in names) + '}').replace('__VARIANT__', variant)


def load_config(path):
    config = json.loads(Path(path).read_text(encoding='utf-8-sig'))
    if (config['schema'] != 'p21b-material-config-1' or config['level'] != LEVEL
            or tuple(config['variants']) != VARIANTS or config['consumer_slot'] != SLOT
            or not isinstance(config['seed'], int)):
        raise ValueError('Unsupported material fixture configuration')
    for value in (*config['targets_m'].values(), config['visibility_diagnostic_offset_m'], config['spawn_position_m']):
        if np.asarray(value).shape != (3,) or not np.isfinite(value).all():
            raise ValueError('Invalid placement vector')
    return config


def environment(template):
    member = 'levels/template/main/MissionGroup/sky_and_sun/items.level.json'
    with zipfile.ZipFile(template) as z:
        result = []
        for line in z.read(member).decode('utf-8-sig').splitlines():
            obj = json.loads(line)
            if obj['class'] not in ('LevelInfo', 'ScatterSky'):
                continue
            obj.update(record('theLevelInfo' if obj['class'] == 'LevelInfo' else 'p21b_sky',
                              obj['class'], 'p21b_environment'))
            if obj['class'] == 'LevelInfo':
                obj['fogDensity'] = 0
                obj['visibleDistance'] = 1500
            result.append(obj)
    if len(result) != 2:
        raise ValueError('Template environment convention changed')
    return result


def read_support(template):
    """Installed smallgrid convention, explicitly a diagnostic support plane."""
    archive = Path(template).parent / 'smallgrid.zip'
    scene_member = 'levels/smallgrid/main/MissionGroup/Groundplanes/items.level.json'
    material_member = 'levels/smallgrid/art/shapes/grid/main.materials.json'
    with zipfile.ZipFile(archive) as z:
        source = next(json.loads(line) for line in z.read(scene_member).decode('utf-8-sig').splitlines()
                      if json.loads(line).get('name') == 'GroundPlane_Original')
        definition = json.loads(z.read(material_member))['sg_grid_original']
        evidence = [dict(archive=str(archive.resolve()), member=n, sha256=digest(z.read(n)))
                    for n in (scene_member, material_member)]
    texture_archive = archive.parents[1] / 'assets/materials/baked_props.zip'
    reference = definition['Stages'][0]['baseColorMap']
    with zipfile.ZipFile(texture_archive) as z:
        resolved = resolve_texture(reference, {n.lower(): n for n in z.namelist()})
        evidence.append(dict(archive=str(texture_archive.resolve()), member=resolved['member'],
                             sha256=digest(z.read(resolved['member']))))
    plane = copy.deepcopy(source)
    plane.update(record('p21b_DIAGNOSTIC_SUPPORT_ONLY', 'GroundPlane', 'p21b_environment', position=[0, 0, 0]))
    return dict(source_scene=source, generated_scene=plane, definition=definition,
                texture=resolved, evidence=evidence,
                status='Observed installed GroundPlane convention; generated technical support, not source-road collision')


def build_variant(output, variant, consumers, config, env, support, template):
    root = Path(output) / variant
    level = root / 'levels' / LEVEL
    props, instances = [], []
    for pilot, consumer in consumers.items():
        for diagnostic in (False, True):
            name = 'p21b_' + pilot + ('_visibility_diagnostic' if diagnostic else '_original_flags')
            source = consumer['source_scene']
            obj = {k: copy.deepcopy(v) for k, v in source.items()
                   if not k.startswith('_') and k not in ('name', 'persistentId', 'position')}
            target = np.asarray(config['targets_m'][pilot], float)
            if diagnostic:
                target += config['visibility_diagnostic_offset_m']
                obj['isRenderEnabled'] = True
            obj.update(record(name, 'TSStatic', 'p21b_props', position=target.tolist()))
            if variant == 'skin':
                obj['skin'] = SLOT + '=' + material_target(pilot)
            props.append(obj)
            instances.append(dict(name=name, pilot=pilot, diagnostic_visibility=diagnostic,
                                  source_scene=copy.deepcopy(source),
                                  scene_translation_m=(target - source['position']).tolist(),
                                  generated_position_m=target.tolist(), added_yaw_degrees=0,
                                  original_rotation_preserved=True, scale=source.get('scale', [1, 1, 1]),
                                  skin=obj.get('skin', ''),
                                  modification='isRenderEnabled:true in labelled generated instance only' if diagnostic
                                  else 'Original source flags; placement/name/ID/parent are generated'))
    dump(level / 'info.json', dict(title='P2.1B material - ' + variant,
         description='Private two-prop diagnostic; labelled support plane only. No road/contact test. F8 inspection.',
         authors='Local technical probe', defaultSpawnPointName='p21b_spawn',
         spawnPoints=[dict(objectname='p21b_spawn', name='Material inspection entry')]))
    # Project-authored card only. This helper's typography is reused, but its
    # road-specific text would mislabel this fixture, so use a minimal SVG-free PNG.
    from matplotlib.figure import Figure
    from matplotlib.backends.backend_agg import FigureCanvasAgg
    figure = Figure(figsize=(6.4, 3.6), dpi=100, facecolor='#182b35')
    figure.text(.07, .72, 'P2.1B MATERIAL PROBE', color='white', fontsize=21)
    figure.text(.07, .45, variant, color='#b6e4f4', fontsize=24)
    figure.text(.07, .20, 'Two props / diagnostic support floor / no road test', color='white', fontsize=10)
    level.mkdir(parents=True, exist_ok=True)
    FigureCanvasAgg(figure).print_png(level / '_preview.png', metadata={'Software': 'p21b generator'})
    ndjson(level / 'main/items.level.json', [record('MissionGroup', 'SimGroup')])
    ndjson(level / 'main/MissionGroup/items.level.json', [
        record('p21b_props', 'SimGroup', 'MissionGroup'),
        record('PlayerDropPoints', 'SimGroup', 'MissionGroup'),
        record('p21b_environment', 'SimGroup', 'MissionGroup')])
    ndjson(level / 'main/MissionGroup/p21b_props/items.level.json', props)
    ndjson(level / 'main/MissionGroup/p21b_environment/items.level.json', env + [support['generated_scene']])
    ndjson(level / 'main/MissionGroup/PlayerDropPoints/items.level.json', [
        record('p21b_spawn', 'SpawnSphere', 'PlayerDropPoints',
               position=config['spawn_position_m'], rotationMatrix=spawn_rotation([0, 1]),
               dataBlock='SpawnSphereMarker', radius=1, enabled='1')])
    order = ('akagi', 'akina') if variant == 'order_ba' else ('akina', 'akagi')
    definitions = []
    for index, pilot in enumerate(order):
        definition = generated_material(consumers[pilot], isolated=variant == 'skin')
        path = level / 'art' / ('%03d_%s.materials.json' % (10 + index * 10, pilot))
        dump(path, {definition['name']: definition})
        definitions.append(dict(pilot=pilot, path=path.relative_to(root).as_posix(),
                                name=definition['name'], mapTo=definition['mapTo'],
                                source_definition_sha256=consumers[pilot]['definition_canonical_sha256'],
                                generated_definition_sha256=digest(canonical(definition)),
                                changed_fields=['name', 'mapTo'] if variant == 'skin' else []))
    dump(level / 'art/000_diagnostic_floor.materials.json',
         {'sg_grid_original': support['definition']})
    (level / 'mainLevel.lua').write_text(instrumentation(variant, [p['name'] for p in props]), encoding='utf-8')
    manifest = dict(schema='p21b-material-fixture-1', level=LEVEL, variant=variant,
                    status='Verified statically only; runtime Unknown', seed=config['seed'],
                    config=copy.deepcopy(config), config_sha256=digest(canonical(config)),
                    template_archive=str(Path(template).resolve()), template_sha256=sha(template),
                    dependencies=list(consumers.values()), instances=instances, materials=definitions,
                    material_load_order=[r['path'] for r in definitions],
                    no_source_assets_copied=True, no_support_floor=False,
                    diagnostic_support=copy.deepcopy(support),
                    visibility_diagnostic_instances=2, original_flag_instances=2,
                    terrain_environment_policy='Generated template lighting plus labelled installed-convention support plane; no source terrain/controllers/roads.',
                    source_mesh_material_slots_unchanged=True,
                    isolation_status='Proposed documented TSStatic.skin targeted experiment; unverified' if variant == 'skin'
                    else 'Characterization only; duplicate name/mapTo intentionally unresolved',
                    rights='Unknown; private local only; derived third-party metadata excluded from Git')
    dump(root / 'manifest.json', manifest)
    seal(root)
    return manifest


def seal(root):
    dump(Path(root) / 'files.sha256.json', {p.relative_to(root).as_posix(): sha(p)
         for p in sorted(Path(root).rglob('*')) if p.is_file() and p.name != 'files.sha256.json'})


def build(sources, template, output, config_path=CONFIG):
    output = Path(output)
    if output.exists():
        raise ValueError('Build output exists; never overwrite')
    config = load_config(config_path)
    consumers = {p: read_consumer(sources, p) for p in PILOTS}
    env = environment(template)
    support = read_support(template)
    for variant in VARIANTS:
        build_variant(output, variant, consumers, config, env, support, template)
    dump(output / 'source_comparison.json', source_comparison(consumers))
    result = verify(output)
    return result


def verify(output):
    result = {}
    for variant in VARIANTS:
        root = Path(output) / variant
        manifest = json.loads((root / 'manifest.json').read_text(encoding='utf-8-sig'))
        ledger = json.loads((root / 'files.sha256.json').read_text(encoding='utf-8-sig'))
        actual = {p.relative_to(root).as_posix(): sha(p) for p in root.rglob('*')
                  if p.is_file() and p.name != 'files.sha256.json'}
        if actual != ledger:
            raise ValueError('Build file/content ledger mismatch')
        if manifest['variant'] != variant or manifest['level'] != LEVEL:
            raise ValueError('Wrong variant identity')
        config = manifest['config']
        if digest(canonical(config)) != manifest['config_sha256'] or config['level'] != LEVEL:
            raise ValueError('Configuration identity mismatch')
        template = Path(manifest['template_archive'])
        if sha(template) != manifest['template_sha256']:
            raise ValueError('Installed template changed')
        objects = [json.loads(line) for p in (root / 'levels' / LEVEL / 'main').rglob('items.level.json')
                   for line in p.read_text(encoding='utf-8-sig').splitlines() if line.strip()]
        names = [o['name'] for o in objects]
        ids = [o['persistentId'] for o in objects]
        if len(names) != len(set(names)) or len(ids) != len(set(ids)):
            raise ValueError('Duplicate generated scene names/IDs')
        if any(o.get('__parent') not in names for o in objects if '__parent' in o):
            raise ValueError('Missing generated scene parent')
        if any(o['class'] not in ('TSStatic', 'SimGroup', 'SpawnSphere', 'LevelInfo', 'ScatterSky', 'GroundPlane') for o in objects):
            raise ValueError('Unexpected support/scene class')
        floors = [o for o in objects if o['class'] == 'GroundPlane']
        if floors != [manifest['diagnostic_support']['generated_scene']]:
            raise ValueError('Diagnostic support plane changed or duplicated')
        support = manifest['diagnostic_support']
        if support != read_support(template):
            raise ValueError('Diagnostic support differs from installed convention')
        env = [o for o in objects if o['class'] in ('LevelInfo', 'ScatterSky')]
        if env != environment(template):
            raise ValueError('Generated lighting differs from selected template convention')
        for row in support['evidence']:
            with zipfile.ZipFile(row['archive']) as z:
                if digest(z.read(row['member'])) != row['sha256']:
                    raise ValueError('Installed support convention/texture changed')
        floor_material = json.loads((root / 'levels' / LEVEL / 'art/000_diagnostic_floor.materials.json').read_text())
        if floor_material != {'sg_grid_original': support['definition']}:
            raise ValueError('Diagnostic floor material changed')
        props = {o['name']: o for o in objects if o['class'] == 'TSStatic'}
        if len(props) != 4:
            raise ValueError('Expected exactly four original/diagnostic prop instances')
        for dep in manifest['dependencies']:
            observed = read_consumer(Path(dep['archive']).parent, dep['pilot'])
            if observed != dep:
                raise ValueError('Source dependency metadata differs from actual source')
            rows = [r for r in manifest['instances'] if r['pilot'] == dep['pilot']]
            if len(rows) != 2:
                raise ValueError('Missing consumer provenance records')
            for row in rows:
                obj = props[row['name']]
                expected_name = 'p21b_' + dep['pilot'] + ('_visibility_diagnostic' if row['diagnostic_visibility'] else '_original_flags')
                if row['name'] != expected_name:
                    raise ValueError('Consumer diagnostic naming/provenance changed')
                allowed = {'name', 'persistentId', '__parent', 'position'}
                if row['diagnostic_visibility']:
                    allowed.add('isRenderEnabled')
                if variant == 'skin':
                    allowed.add('skin')
                src = dep['source_scene']
                expected = {k: v for k, v in src.items() if not k.startswith('_') and k not in allowed}
                if any(obj.get(k) != v for k, v in expected.items()):
                    raise ValueError('Original consumer settings/rotation changed')
                if any(k not in src and k not in allowed for k in obj):
                    raise ValueError('Undeclared generated consumer field')
                if obj['isRenderEnabled'] is not row['diagnostic_visibility']:
                    raise ValueError('Visibility diagnostic is not correctly labelled')
                if obj['position'] != row['generated_position_m'] or not np.allclose(
                        np.array(src['position']) + row['scene_translation_m'], obj['position'], rtol=0, atol=1e-10):
                    raise ValueError('Placement/provenance inconsistency')
                configured_position = np.asarray(config['targets_m'][dep['pilot']], float)
                if row['diagnostic_visibility']:
                    configured_position += config['visibility_diagnostic_offset_m']
                if not np.array_equal(configured_position, obj['position']):
                    raise ValueError('Placement differs from versioned config')
                expected_skin = SLOT + '=' + material_target(dep['pilot']) if variant == 'skin' else ''
                if obj.get('skin', '') != expected_skin or row['skin'] != expected_skin:
                    raise ValueError('Unexpected skin remapping')
            matrow = next(r for r in manifest['materials'] if r['pilot'] == dep['pilot'])
            generated = json.loads((root / matrow['path']).read_text(encoding='utf-8-sig'))
            expected_definition = generated_material(dep, isolated=variant == 'skin')
            if generated != {expected_definition['name']: expected_definition}:
                raise ValueError('Material definition mutated beyond declared isolation names')
        paths = sorted(r['path'] for r in manifest['materials'])
        if paths != manifest['material_load_order']:
            raise ValueError('Material load-order manifest mismatch')
        expected_order = ('akagi', 'akina') if variant == 'order_ba' else ('akina', 'akagi')
        expected_paths = ['levels/' + LEVEL + '/art/%03d_%s.materials.json' % (10 + i * 10, p)
                          for i, p in enumerate(expected_order)]
        if paths != expected_paths:
            raise ValueError('Characterization file order differs from variant')
        if any(p.suffix.lower() in ('.dae', '.dds', '.cdae', '.ter', '.forest4') for p in root.rglob('*')):
            raise ValueError('Source/binary asset copied into fixture')
        result[variant] = dict(status='Verified by static tests only', props=4, source_material_definitions=2,
                               diagnostic_support_materials=1,
                               runtime_verified=False, source_hashes=True, immutable_slots=True,
                               original_rotations_preserved=True, labelled_diagnostic_support=True)
    return result


def package(output, variant, destination):
    if variant not in VARIANTS:
        raise ValueError('Unknown fixture variant')
    verify(output)
    root = Path(output) / variant
    if Path(destination).exists():
        raise ValueError('Package exists; never overwrite')
    with zipfile.ZipFile(destination, 'x', compression=zipfile.ZIP_DEFLATED) as z:
        for path in sorted((root / 'levels').rglob('*')):
            if path.is_file():
                info = zipfile.ZipInfo(path.relative_to(root).as_posix(), (2020, 1, 1, 0, 0, 0))
                info.compress_type = zipfile.ZIP_DEFLATED
                z.writestr(info, path.read_bytes())
    return dict(path=str(Path(destination).resolve()), sha256=sha(destination), variant=variant)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest='command', required=True)
    b = sub.add_parser('build')
    b.add_argument('--sources', type=Path, required=True)
    b.add_argument('--template', type=Path, required=True)
    b.add_argument('--output', type=Path, required=True)
    b.add_argument('--config', type=Path, default=CONFIG)
    v = sub.add_parser('verify')
    v.add_argument('output', type=Path)
    p = sub.add_parser('package')
    p.add_argument('output', type=Path)
    p.add_argument('variant', choices=VARIANTS)
    p.add_argument('destination', type=Path)
    args = parser.parse_args()
    if args.command == 'build':
        print(json.dumps(build(args.sources, args.template, args.output, args.config), indent=2))
    elif args.command == 'package':
        print(json.dumps(package(args.output, args.variant, args.destination), indent=2))
    else:
        print(json.dumps(verify(args.output), indent=2))


if __name__ == '__main__':
    main()
