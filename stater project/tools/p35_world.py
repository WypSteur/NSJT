"""Experimental integrated-world overlay. No staging, native calls or asset export.

Reuses immutable canonical meshes, updates world-coordinate scene/forest data,
and references the selected frozen P33 resources. Terrain substitution is a
proposed engineering variant ONLY and is never promoted to an approved release.
"""
import argparse
import collections
import copy
import hashlib
import json
import math
from pathlib import Path
import uuid
import zipfile
import xml.etree.ElementTree as ET

import numpy as np
from p1_geometry import load_scene_records
from p22_registry import CanonicalRegistry
from p24_controller import lua_value
from p30_backend import json_bytes
from p32_placement import point, rotation, validate, transform_forest
from p33_pipeline import ROOT, load, sha
from p33_resources import verify as verify_roads, qualified_landscape
import p25r_background_policy as backgrounds

BASE = 'levels/not_so_japan_toge/'
ACCEPTED = ROOT/'build/p31_lod_fix/release01'
ACCEPTED_SHA = '77fd6c91836803652e8bdb70140bb14896c12e0c1f79af3785c39beeac1d5de3'
DATA = Path(r'D:\NotSoJapanToge_Geodata')
CANDIDATE = DATA/'p33/engineering03/haruna_akagi_3_7500_3301'
ROAD = DATA/'p33/resources01'
LAND = DATA/'p33/resources_landscape01'
PLANAR = DATA/'p35/planar01'
SOURCE = Path(r'D:\Initial D The Arcade Map Ports')
SOURCES = {'akina': 'gameproject_akina_day_dry', 'akagi': 'gameproject_akagi'}
SCENES = {'akina': ROOT/'build/p24r_akina/release03/manifests/scene.json',
          'akagi': ROOT/'build/p25_combined/release03/manifests/akagi_scene.json'}
FORESTS = {'akina': ROOT/'build/p24r_akina/release03/manifests/forest_terrain.json',
           'akagi': ROOT/'build/p25_combined/release03/manifests/forest_terrain.json'}
WITNESSES = Path(r'D:\NotSoJapanToge_RuntimeEvidence\p34_terrain02\recovery_diagnostic01\observations.local.json')
SPATIAL = {'TSStatic', 'SpawnSphere', 'SpotLight', 'PointLight', 'SFXEmitter', 'SFXSpace', 'DecalRoad'}
WORLD = {'Forest', 'ForestWindEmitter', 'CloudLayer', 'LevelInfo', 'ScatterSky', 'TimeOfDay', 'Precipitation'}
FIELDS = {'position', 'rotationMatrix', 'nodes'}
SOURCE_PINS = {'akina': '77c4c49f70443f873c80d9c72af1a91ca44df4eca89817fd18d6e6d4d27d4b4e',
               'akagi': '8573b3f93ac05dd3aab333a59218518917544c6f3f0ec4fbcf1661bd207ff63f'}
INPUT_PINS = {
    ACCEPTED/'registry.json': 'f68ac9c7377f45ee444ade3c994d3563005b7d20130c77f9cd653db83ed67229',
    CANDIDATE/'candidate.json': 'b65191d1196b2cdcf2418ead46e4a4b2aa6d438d04f38226564420a63a10d93f',
    CANDIDATE/'placements.json': '4835309d293a870dc3e357afc3601124d628d9529e2d6dd7e1907f7148a6002e',
    ROAD/'manifest.json': 'bf85e09b1fb9ddc7a1918143f78816307802ff542670a77da02e3bca1649b62b',
    ROAD/'scene_alternatives.json': 'f7bb3b92e48be3357eb219c38d03a1b9efab07de087c32062ab0266f959534c4',
    LAND/'manifest.json': '386092fa2663e7060bd2fd502560513fcd7a390905336389a00581a0b8f03a5e',
    LAND/'scene_patch.json': 'd7d07f01e8760981bcb1357d55ca195e03446570cbc0681f327500a6d2a745f7',
    WITNESSES: '5cd14ad4b8a5db995e5ff1fcb1a90d50bf15fc4b47086e98a2399d744c620deb',
    SCENES['akina']: '4860e3ca868f14a7cab7c251b3736916c5c196f3f7b23413fe7e75eb6a815df0',
    SCENES['akagi']: 'c5a0ca9c01a3299822e6c292e743d48c78e9139ef724d8d2df027b47121f0292',
    FORESTS['akina']: 'e81f226bffc6d4a77f1603e5ee4309fe8d77d3f0092810aa88808884a7f49788',
    FORESTS['akagi']: 'c3611e87137c666a28a314cfd83d303ce84fe222453c975f988780472556d98d',
    ROOT/'build/p25_combined/release03/manifests/controller.json': '6272c4207c8972ea77daab8b10cb787c3ad734627d0058efc03033d0860bdd70',
}
PLANAR_PINS = {'manifest.json': '3450e54e25679d5f5139023efa93129083973e2eaddbbdc9f83bd6c37b7a1a9c',
               'registry.json': 'df6a812e1debf36a1afe86107f06736277d0fbc899d16f8cf39d18462ef6bb62'}


def check_pins(pins):
    for path, expected in pins.items():
        if sha(path) != expected:
            raise ValueError('Pinned input changed: '+str(path))


def lines(payload):
    return [json.loads(line) for line in payload.splitlines() if line.strip()]


def ndjson(records):
    return b''.join(json.dumps(r, sort_keys=True, separators=(',', ':'), allow_nan=False).encode()+b'\n' for r in records)


def defaults():
    check_pins({WITNESSES: INPUT_PINS[WITNESSES]})
    rows = load(WITNESSES)
    evidence = {}
    for row in rows:
        if row.get('kind') != 'default_witness':
            continue
        cls = row['class'];entry = evidence.setdefault(cls, {})
        if not row['found']:
            raise ValueError('Missing native constructor witness')
        columns = row['transform']['columns']
        if 'position' in row['sourceOmitted']:
            if row['transform']['position'] != [0, 0, 0]:
                raise ValueError('Native position contract changed')
            entry['position'] = [0, 0, 0]
        if 'rotationMatrix' in row['sourceOmitted']:
            if columns[:3] != np.eye(3).tolist():
                raise ValueError('Native rotation contract changed')
            entry['rotationMatrix'] = np.eye(3).ravel().tolist()
    return evidence


def spatial_record(canonical, source, placement, evidence):
    """Restore source-local transforms, then apply exactly one rigid placement."""
    validate(placement)
    out = copy.deepcopy(canonical);cls = source['class'];used = []
    if cls not in SPATIAL:
        raise ValueError('Unsupported class in spatial dispatcher: '+cls)
    p = source.get('position')
    if p is None:
        p = evidence.get(cls, {}).get('position')
        if p is None:
            raise ValueError('Unobserved missing position for '+cls)
        used.append('position')
    out['position'] = point(p, placement)
    matrix = source.get('rotationMatrix')
    if matrix is None:
        if cls in {'DecalRoad', 'PointLight'}:
            # Road nodes are world coordinates; PointLight is omnidirectional.
            # Preserve their omitted orientation instead of inventing a default.
            out.pop('rotationMatrix', None)
        else:
            matrix = evidence.get(cls, {}).get('rotationMatrix')
            if matrix is None:
                raise ValueError('Unobserved missing rotation for '+cls)
            used.append('rotationMatrix')
    if matrix is not None:
        out['rotationMatrix'] = rotation(matrix, placement)
    if cls == 'DecalRoad':
        if not source.get('nodes') or any(len(n) != 4 for n in source['nodes']):
            raise ValueError('Unsupported original DecalRoad dialect')
        out['nodes'] = [point(n[:3], placement)+copy.deepcopy(n[3:]) for n in source['nodes']]
    if any(out.get(k) != v for k, v in canonical.items() if k not in FIELDS):
        raise ValueError('Nontransform canonical field changed')
    return out, used


def yaw_quaternion(value, degrees):
    if len(value) != 4 or not np.isfinite(value).all():
        raise ValueError('Invalid source parking quaternion')
    x, y, z, w = value;s = math.sin(math.radians(degrees)/2);c = math.cos(math.radians(degrees)/2)
    # q_yaw * q_source, xyzw convention; do not normalize authored values.
    return [c*x-s*y, c*y+s*x, c*z+s*w, c*w-s*z]


def compile_overlay(planar=PLANAR):
    sourcezip = ACCEPTED/'not_so_japan_toge.zip'
    if sha(sourcezip) != ACCEPTED_SHA:
        raise ValueError('Accepted crossing package changed')
    check_pins(INPUT_PINS)
    check_pins({Path(planar)/n: h for n, h in PLANAR_PINS.items()})
    check_pins({SOURCE/(SOURCES[s]+'.zip'): h for s, h in SOURCE_PINS.items()})
    verify_roads(ROAD);qualified_landscape(DATA/'p33/landscape03')
    placements = load(CANDIDATE/'placements.json')
    candidate = load(CANDIDATE/'candidate.json')
    if candidate['id'] != 'haruna_akagi_3_7500_3301' or candidate['placements'] != placements:
        raise ValueError('Only selected frozen candidate supported')
    pm = load(Path(planar)/'manifest.json')
    if pm.get('schema') != 'nsjt-p35-planar/1':
        raise ValueError('Planar experimental component required')
    evidence = defaults();output = {};ledger = [];forest_ledger = [];omissions = []
    inputs = {str(p): sha(p) for p in [sourcezip, ACCEPTED/'registry.json', CANDIDATE/'candidate.json', CANDIDATE/'placements.json',
              ROAD/'manifest.json', LAND/'manifest.json', Path(planar)/'manifest.json', Path(planar)/'registry.json', WITNESSES,
              *SCENES.values(), *FORESTS.values()]}
    inputs.update({str(p): digest for p, digest in INPUT_PINS.items()})
    with zipfile.ZipFile(sourcezip) as base:
        base_names = set(base.namelist())
        if json.loads(base.read(BASE+'main.decals.json')).get('instances'):
            raise ValueError('Nonempty decal instances need typed transform support')
        buckets = {n: lines(base.read(n)) for n in sorted(base_names) if n.endswith('/items.level.json')}
        by_name = {row['name']: row for rows in buckets.values() for row in rows}
        retained = {};stage_for_name = {};source_records = {}
        for stage, label in SOURCES.items():
            archive = SOURCE/(label+'.zip');inputs[str(archive)] = sha(archive)
            scene_report = load(SCENES[stage])
            with zipfile.ZipFile(archive) as z:
                source = load_scene_records(z)
                expected_count = 1047 if stage == 'akina' else 1401
                if len(source) != expected_count:
                    raise ValueError('Complete source scene coverage changed')
                index = {r['_member']+':'+str(r['_line']): r for r in source}
                if set(index) != {r['source'] for r in scene_report['objects']}:
                    raise ValueError('Source-to-canonical mapping incomplete')
                source_records[stage] = index
                for item in scene_report['objects']:
                    src = index[item['source']];name = item['generated_name'];canonical = by_name.get(name)
                    record = {'stage': stage, 'source': item['source'], 'class': src['class'], 'generated_name': name,
                              'source_omissions': [k for k in ('position', 'rotationMatrix') if k not in src]}
                    if name in backgrounds.PINS:
                        record['disposition'] = 'Approved background shell excluded; immutable resource retained'
                    elif stage == 'akagi' and item.get('active_record') is False:
                        record['disposition'] = 'Existing source world-owner unification retained'
                    elif canonical is None:
                        raise ValueError('Unexplained missing canonical object: '+name)
                    elif src['class'] == 'TerrainBlock':
                        proposal = pm['stages'][stage]
                        if proposal['stage_transform'] != placements[stage]:
                            raise ValueError('Terrain proposal uses different rigid stage placement')
                        retained[name] = None
                        record.update(disposition='Proposed planar representation; adoption NOT approved',
                                      proposed_generated_name=proposal['scene']['name'], original_native_record=canonical)
                    elif src['class'] in WORLD or src.get('name') in {'Rain_Sound', 'thndr_rain'}:
                        retained[name] = canonical
                        record['disposition'] = 'Existing single world environment/audio owner retained'
                    elif src['class'] == 'SimGroup':
                        if any(k in src for k in FIELDS):
                            raise ValueError('Spatial SimGroup semantics unresolved')
                        retained[name] = canonical;record['disposition'] = 'Organizational source group retained'
                    else:
                        moved, used = spatial_record(canonical, src, placements[stage], evidence)
                        retained[name] = moved;stage_for_name[name] = stage
                        record.update(disposition='Canonical source asset unchanged; rigid scene transform',
                                      effective_position=moved['position'], effective_rotation=moved.get('rotationMatrix'),
                                      collisionType_source_serialized='collisionType' in src,
                                      collisionType=moved.get('collisionType'), scale=moved.get('scale', 'Source omitted'),
                                      defaults_used=used)
                        if used:omissions.append(record)
                    ledger.append(record)
                forest_report = load(FORESTS[stage])
                for file in forest_report['forest_files']:
                    member = file['canonical_member'];old = lines(base.read(member));src = lines(z.read(file['source_member']))
                    if len(old) != len(src) or len(src) != file['count']:
                        raise ValueError('Forest count mismatch')
                    changed = []
                    for i, (a, b) in enumerate(zip(src, old), 1):
                        if any(a.get(k) != v for k, v in b.items() if k not in {'type', 'pos', 'rotationMatrix'}):
                            raise ValueError('Canonical forest nontransform source metadata differs')
                        moved = copy.deepcopy(b);rigid = transform_forest(a, placements[stage])
                        moved['pos'] = rigid['pos'];moved['rotationMatrix'] = rigid['rotationMatrix'];changed.append(moved)
                    output[member] = ndjson(changed)
                    forest_ledger.append({'stage': stage, 'source': file['source_member'], 'canonical_member': member,
                                          'count': len(src), 'source_sha256': hashlib.sha256(z.read(file['source_member'])).hexdigest(),
                                          'generated_sha256': hashlib.sha256(output[member]).hexdigest(),
                                          'scale_ctxid_type_and_other_metadata_unchanged': True})
                # Both retained site files have empty locations/zones; reject unhandled nonempty dialects.
                site = BASE+('akagi.city.sites.json' if stage == 'akagi' else 'city.sites.json')
                oldsite = json.loads(base.read(site));source_site = json.loads(z.read('levels/'+label+'/city.sites.json'))
                if oldsite['locations'] or oldsite['zones'] or source_site['locations'] or source_site['zones']:
                    raise ValueError('Nonempty sites locations/zones require typed transform support')
                if len(oldsite['parkingSpots']) != len(source_site['parkingSpots']):
                    raise ValueError('Parking records not one-to-one')
                for a, b in zip(source_site['parkingSpots'], oldsite['parkingSpots']):
                    b['pos'] = point(a['pos'], placements[stage]);b['rot'] = yaw_quaternion(a['rot'], placements[stage]['yaw_degrees'])
                    if a['scl'] != b['scl']:raise ValueError('Parking scale changed')
                output[site] = json_bytes(oldsite)
        # Preserve source hierarchy paths, excluding only obsolete diagnostic/connector additions.
        for member, records in buckets.items():
            rows = []
            for row in records:
                name = row['name']
                if name.startswith('p30_') or name == 'p25_omitted_position_witness':
                    continue
                if name in retained:
                    if retained[name] is not None:rows.append(retained[name])
                elif name in {'MissionGroup', 'PlayerDropPoints'}:
                    rows.append(row)
                else:
                    raise ValueError('Unclassified baseline object: '+name)
            if '/p30_' not in member:output[member] = ndjson(rows)
        group = {'class': 'SimGroup', 'name': 'P33GeneratedCorridors', '__parent': 'MissionGroup',
                 'persistentId': str(uuid.uuid5(uuid.NAMESPACE_URL, 'nsjt/p35/P33GeneratedCorridors'))}
        group_member = BASE+'main/MissionGroup/items.level.json'
        output[group_member] += ndjson([group])
        selected = next(r for r in load(ROAD/'scene_alternatives.json')['alternatives'] if r['candidate_id'] == candidate['id'])
        generated = [selected['scene'], load(LAND/'scene_patch.json')]+[pm['stages'][s]['scene'] for s in ('akina', 'akagi')]
        for row in generated:row['__parent'] = group['name']
        output[BASE+'main/MissionGroup/P33GeneratedCorridors/items.level.json'] = ndjson(generated)
        # Forest and environment managers retain the existing coherent ownership.
        all_rows = [r for n, b in output.items() if n.endswith('items.level.json') for r in lines(b)]
        names = {r['name'] for r in all_rows}
        if len(names) != len(all_rows) or len({r['persistentId'] for r in all_rows}) != len(all_rows):
            raise ValueError('Scene identity collision')
        groups = {r['name']: n for n, b in output.items() if n.endswith('items.level.json') for r in lines(b) if r['class'] == 'SimGroup'}
        for row in all_rows:
            if row.get('__parent') and row['__parent'] not in groups:raise ValueError('Missing parent')
        for name, member in groups.items():
            child = member.rsplit('/', 1)[0]+'/'+name+'/items.level.json'
            output.setdefault(child, b'')
        counts = collections.Counter(r['class'] for r in all_rows)
        if counts['Forest'] != 1 or counts['LevelInfo'] != 1 or counts['TerrainBlock'] != 0:
            raise ValueError('Proposed global ownership mismatch')
        if len(ledger) != 2448 or sum(r['count'] for r in forest_ledger) != 69337:
            raise ValueError('Complete source scene/forest coverage failed')
        if any(r['name'].startswith('p30_') or r['name'] in backgrounds.PINS for r in all_rows):
            raise ValueError('Old connector or approved excluded background reactivated')
        contexts = load(ROOT/'build/p25_combined/release03/manifests/controller.json')['contexts']
        for stage in contexts:
            contexts[stage]['scene']['theTerrain'] = pm['stages'][stage]['scene']['name']
        controller = '''-- P35 experimental one-world controller. No CK or terrain-height helper calls.
local M = {}
local contexts = %s
local function onClientStartMission()
  log('I','nsjtP35World','P35_WORLD_CONTEXT|'..jsonEncode({mission=getMissionFilename(),contexts=contexts,sourceTerrainRepresentation='PROPOSED planar mesh, not accepted',runtimeAccepted=false}))
end
M.onClientStartMission=onClientStartMission
return M
''' % lua_value(contexts)
        output[BASE+'mainLevel.lua'] = controller.encode()
        info = json.loads(base.read(BASE+'info.json'))
        info['title'] = 'Not so Japan Toge - P3.5 EXPERIMENTAL geographic assembly'
        info['features'] = 'NOT RUNTIME APPROVED. Proposed source-plane representation; source/material/contact gates remain.'
        output[BASE+'info.json'] = json_bytes(info)
        resource_layers = [ROAD, LAND]
        for layer in resource_layers:
            manifest = load(layer/'manifest.json')
            for member, digest in manifest['files'].items():
                payload = (layer/member).read_bytes()
                if hashlib.sha256(payload).hexdigest() != digest:raise ValueError('Resource overlay changed')
                # Only chosen road +its material; other frozen alternatives are not emitted/activated.
                if layer == ROAD and member.endswith('.dae') and member != selected['scene']['shapeName'].lstrip('/'):
                    continue
                output[member] = payload
        for member, meta in pm['files'].items():
            payload = (Path(planar)/meta['relative_file']).read_bytes()
            if hashlib.sha256(payload).hexdigest() != meta['sha256']:raise ValueError('Planar candidate changed')
            if member in output:raise ValueError('Generated namespace collision')
            output[member] = payload
        removed = sorted(n for n in base_names if '/p30_' in n and n.endswith('items.level.json'))
        available = (base_names-set(removed)) | set(output)
        for row in all_rows:
            if row.get('shapeName') and row['shapeName'].lstrip('/') not in available:
                raise ValueError('Shape dependency unresolved')
        registry = load(Path(planar)/'registry.json');accepted = load(ACCEPTED/'registry.json')
        CanonicalRegistry.load(Path(planar)/'registry.json').validate()
        old = {r['canonical_id']:r for r in accepted['resources']};new = {r['canonical_id']:r for r in registry['resources']}
        if any(new[k] != v for k, v in old.items()):raise ValueError('Accepted canonical identity changed')
        result = {'schema': 'nsjt-p35-integrated-overlay/1', 'level': 'not_so_japan_toge',
                  'experimental_only': True, 'source_representation_adopted': False, 'runtime_ready': False,
                  'mandatory_gates': ['Explicit active source-representation approval', 'Native material/render/contact/query verification'],
                  'visual_scope_limits': ['Side terrain is not a complete valley; wider landscape blend/hydrology unverified'],
                  'inputs': inputs, 'source_objects': 2448, 'original_DAE_resources_accounted': 1355,
                  'forest_placements': 69337, 'forest_types': len(forest_ledger), 'scene_counts': dict(counts),
                  'selected_route': candidate['id'], 'old_viaduct_active': False, 'rejected_5km_roads_active': False,
                  'accepted_registry_entries_unchanged': len(old), 'registry_entries': len(new),
                  'base_package': str(sourcezip), 'base_package_sha256': ACCEPTED_SHA,
                  'original_ZIP_runtime_dependencies': [], 'unchanged_asset_payloads_copied': 0,
                  'original_mesh_geometry_scale_and_TSStatic_collision_fields_unchanged': True,
                  'source_terrain_engine_representation': 'EXPERIMENTAL: two native TerrainBlocks represented by finite mesh candidates; contact/shader/query equivalence Unknown',
                  'omission_evidence': str(WITNESSES), 'spatial_records_with_observed_defaults': len(omissions),
                  'one_controller': True, 'one_forest': True,
                  'removed_scene_members': removed,
                  'unused_base_generated_viaduct_assets': 'Not active; immutable baseline only, may be excluded during future standalone packaging',
                  'files': {n: hashlib.sha256(b).hexdigest() for n, b in sorted(output.items())}}
        result['dependency_verification'] = verify_overlay(output, result, registry, base)
        result['proposed_plane_generated_corridor_separation'] = plane_corridor_separation(pm)
    check_pins({Path(p): h for p, h in inputs.items()})
    return output, result, ledger, forest_ledger, registry


def plane_corridor_separation(planar_manifest):
    """A conservative Z-interval proof: proposed planes cannot support the deck."""
    results = []
    for resource in (CANDIDATE/'geometry.npz', DATA/'p33/landscape03/terrain_geometry.npz'):
        with np.load(resource) as data:
            vertices = data['vertices'];lo, hi = vertices.min(0), vertices.max(0)
        for stage, row in planar_manifest['stages'].items():
            corners = np.asarray(row['verification']['corners_world_m']);pmin, pmax = corners.min(0), corners.max(0)
            gap = max(float(lo[2]-pmax[2]), float(pmin[2]-hi[2]), 0.)
            if gap <= 0:raise ValueError('Plane/corridor Z proof no longer disjoint; exact intersection review needed')
            results.append({'stage': stage, 'generated_resource': str(resource), 'geometry_sha256': sha(resource),
                            'plane_z_interval_m': [float(pmin[2]),float(pmax[2])],
                            'geometry_z_interval_m': [float(lo[2]),float(hi[2])],
                            'conservative_vertical_separation_m': gap,
                            'source_terrain_native_contact': 'Unknown; this checks proposed geometry only'})
    return results


def verify_overlay(files, report, registry, base):
    """Check the actual virtual composition, including typed generated bindings."""
    for n, digest in report['files'].items():
        if n not in files or hashlib.sha256(files[n]).hexdigest() != digest:
            raise ValueError('Overlay payload changed')
    available = (set(base.namelist())-set(report['removed_scene_members'])) | set(files)
    read = lambda n: files[n] if n in files else base.read(n)
    scenes = [r for n in sorted(available) if n.endswith('/items.level.json') for r in lines(read(n))]
    if any(r['name'].startswith('p30_') or r['name'] in backgrounds.PINS for r in scenes):
        raise ValueError('Obsolete/excluded object active in composed scene')
    names = {r['name'] for r in scenes}
    if len(names) != len(scenes) or len({r['persistentId'] for r in scenes}) != len(scenes):
        raise ValueError('Composed scene identity collision')
    for n in sorted(available):
        if not n.endswith('/items.level.json'):continue
        for row in lines(read(n)):
            if row['class'] == 'SimGroup' and n.rsplit('/', 1)[0]+'/'+row['name']+'/items.level.json' not in available:
                raise ValueError('Missing required group child file')
            if row.get('__parent') and row['__parent'] not in names:
                raise ValueError('Missing composed scene parent')
            if row.get('shapeName') and row['shapeName'].lstrip('/') not in available:
                raise ValueError('Composed shape missing')
    definitions = {};map_to = {}
    for n in sorted(available):
        if not n.endswith('.materials.json'):continue
        for key, definition in json.loads(read(n)).items():
            name = definition.get('name', key)
            if name in definitions:raise ValueError('Material runtime identity collision: '+name)
            definitions[name] = definition
            if definition.get('class') == 'Material' and definition.get('mapTo'):
                target = definition['mapTo']
                if target in map_to:raise ValueError('Material mapTo collision: '+target)
                map_to[target] = name
    ns = {'c': 'http://www.collada.org/2005/11/COLLADASchema'}
    resources = {r['canonical_id']:r for r in registry['resources']}
    generated = [r for r in scenes if r.get('__parent') == 'P33GeneratedCorridors']
    if len(generated) != 4:raise ValueError('Exactly selected road, side terrain and two proposed planes required')
    for row in generated:
        member = row['shapeName'].lstrip('/');root = ET.fromstring(read(member))
        material_ids = {r.attrib['id']:r for r in root.findall('.//c:library_materials/c:material', ns)}
        effects = {r.attrib['id'] for r in root.findall('.//c:library_effects/c:effect', ns)}
        bindings = root.findall('.//c:instance_material', ns)
        if not bindings:raise ValueError('Generated mesh has no material binding')
        for binding in bindings:
            target = binding.attrib['target'].removeprefix('#')
            if target not in material_ids:raise ValueError('Generated binding target is not a material')
            material = material_ids[target]
            effect = material.find('c:instance_effect', ns)
            if effect is None or effect.attrib['url'].removeprefix('#') not in effects:
                raise ValueError('Generated material effect missing')
            name = material.attrib.get('name', target)
            if name not in definitions or definitions[name].get('mapTo') != name:
                raise ValueError('Generated runtime material unresolved')
            for stage in definitions[name].get('Stages', []):
                for field, texture in stage.items():
                    if field.endswith('Map') and isinstance(texture, str) and texture.lstrip('/') not in available:
                        raise ValueError('Generated texture dependency unresolved')
        mesh = next((r for r in resources.values() if BASE+r['output_path'] == member), None)
        if mesh is None or any(i not in resources for i in mesh['dependencies'].values()):
            raise ValueError('Generated typed registry reference unresolved')
    return {'virtual_scene_files': sum(n.endswith('/items.level.json') for n in available),
            'shapes_resolved': sum('shapeName' in r for r in scenes), 'generated_typed_meshes': len(generated),
            'unique_material_definitions': len(definitions), 'unique_material_mapTo': len(map_to),
            'base_dependency_proof': 'Immutable accepted self-contained package pin; new generated bindings/textures checked separately',
            'native_binding': 'Unknown'}


def build(output, planar=PLANAR):
    output = Path(output)
    if output.exists():raise ValueError('Fresh integrated engineering overlay required')
    files, report, ledger, forests, registry = compile_overlay(planar)
    output.mkdir(parents=True)
    for n, payload in files.items():
        dest = output/'overlay'/n;dest.parent.mkdir(parents=True, exist_ok=True);dest.write_bytes(payload)
    for name, value in [('manifest.json', report), ('source_disposition.json', ledger), ('forest_manifest.json', forests), ('registry.json', registry)]:
        (output/name).write_bytes(json_bytes(value))
    (output/'NOT_RUNTIME_APPROVED.txt').write_text('Experimental component overlay. Terrain substitution not adopted. No staging/launch authorization.\n')
    return report


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__);parser.add_argument('--output', type=Path, required=True)
    parser.add_argument('--planar', type=Path, default=PLANAR);args = parser.parse_args()
    print(json.dumps(build(args.output, args.planar)))
