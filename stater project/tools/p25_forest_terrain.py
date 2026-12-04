"""Append complete original Akagi forest/terrain to the accepted authored world.

Pure deterministic compilation. No runtime calls or original asset writes.
Terrain registration is deliberately deferred pending an explicit engine policy.
"""
import copy
import hashlib
import json
import math
from pathlib import Path
import re
import struct
import uuid
import zipfile

from p24_forest_terrain import parse_terrain, normalize_path, TERRAIN_TEXTURE_FIELDS

ROOT = Path(__file__).resolve().parents[1]
SOURCE = ROOT.parent / 'Initial D The Arcade Map Ports/gameproject_akagi.zip'
SOURCE_SHA256 = '8573b3f93ac05dd3aab333a59218518917544c6f3f0ec4fbcf1661bd207ff63f'
PREPARED = ROOT / 'build/p22/preparation02/pair'
ACCEPTED_TREE = ROOT / 'build/p24r_akina/release03/runtime_tree'
SOURCE_LEVEL = 'levels/gameproject_akagi/'
DEFINITION_MEMBER = SOURCE_LEVEL + 'art/forest/managedItemData.json'
TERRAIN_MEMBER = SOURCE_LEVEL + 'terrain.ter'
TERRAIN_METADATA_MEMBER = SOURCE_LEVEL + 'terrain.terrain.json'
TERRAIN_MATERIAL_MEMBER = SOURCE_LEVEL + 'art/terrain/main.materials.json'
DEFAULT_TRANSLATION = [4760.9279, 0, 0]
EXPECTED = {'forest_placements': 25313, 'forest_types': 15, 'forest_files': 15}
ENV_GLOBAL = {'LevelInfo', 'ScatterSky', 'SkyBox', 'TimeOfDay', 'CloudLayer', 'Forest'}


def sha(data): return hashlib.sha256(data).hexdigest()
def json_bytes(value): return (json.dumps(value, sort_keys=True, indent=2, allow_nan=False) + '\n').encode()
def records(data): return [json.loads(s) for s in data.decode('utf-8-sig').splitlines() if s.strip()]
def file_sha(path):
    h = hashlib.sha256()
    with Path(path).open('rb') as f:
        for b in iter(lambda: f.read(1024 * 1024), b''): h.update(b)
    return h.hexdigest()


def placement(translation, yaw_degrees=0):
    if len(translation) != 3 or any(isinstance(v, bool) or not isinstance(v, (int, float)) or not math.isfinite(v) for v in translation):
        raise ValueError('Invalid rigid translation')
    if yaw_degrees != 0:
        raise ValueError('Nonzero yaw serialization needs targeted engine verification')
    return list(translation)


def point(pos, translation):
    if len(pos) != 3 or not all(isinstance(v, (int, float)) and not isinstance(v, bool) and math.isfinite(v) for v in pos):
        raise ValueError('Invalid source forest position')
    return [v + t if t else v for v, t in zip(pos, translation)]


def rename_terrain_material(payload, names):
    """Edit only verified v9 length-prefixed material identity strings."""
    original = parse_terrain(payload)
    if set(names) != set(original['material_names']): raise ValueError('Terrain namespace must map every original material')
    if len(set(names.values())) != len(names): raise ValueError('Terrain namespace collision')
    prefix_end = 5 + original['size'] ** 2 * 3 + 4
    output = bytearray(payload[:prefix_end])
    offset = prefix_end
    spans = []
    for old in original['material_names']:
        length = payload[offset]
        end = offset + 1 + length
        value = names[old]
        if not isinstance(value, str) or not re.fullmatch(r'[A-Za-z_][A-Za-z0-9_]*', value): raise ValueError('Unsafe terrain namespace')
        encoded = value.encode('utf-8')
        if len(encoded) > 255: raise ValueError('Terrain namespace exceeds u8 string length')
        start = len(output)
        output.extend(bytes([len(encoded)]) + encoded)
        spans.append({'source_start': offset, 'source_end': end, 'generated_start': start,
                      'generated_end': len(output), 'source': old, 'generated': value})
        offset = end
    if offset != len(payload): raise ValueError('Unexpected terrain trailing payload')
    result = bytes(output)
    converted = parse_terrain(result)
    if result[:prefix_end] != payload[:prefix_end] or converted['material_names'] != [names[n] for n in original['material_names']]:
        raise ValueError('Terrain protected prefix/reference verification failed')
    return result, {'authorized_identity_spans': spans, 'protected_prefix_bytes': prefix_end,
                    'protected_prefix_sha256': sha(payload[:prefix_end]), 'source_sha256': sha(payload),
                    'generated_sha256': sha(result), 'geometry_arrays_and_material_count_unchanged': True}


def _load(source_zip=None, prepared_dir=None):
    source_zip = Path(source_zip or SOURCE)
    if file_sha(source_zip) != SOURCE_SHA256: raise ValueError('Immutable Akagi source hash mismatch')
    with zipfile.ZipFile(source_zip) as z:
        names = z.namelist()
        normalized = {normalize_path(n): n for n in names}
        if len(normalized) != len(names): raise ValueError('Case-ambiguous source members')
        definitions = json.loads(z.read(DEFINITION_MEMBER))
        forests = [{'member': n, 'payload': z.read(n), 'records': records(z.read(n))}
                   for n in sorted(names) if n.endswith('.forest4.json')]
        scene = []
        for member in sorted(names):
            if member.endswith('items.level.json'):
                for i, text in enumerate(z.read(member).decode('utf-8-sig').splitlines(), 1):
                    if not text.strip(): continue
                    row = json.loads(text)
                    if row['class'] in ENV_GLOBAL | {'TerrainBlock', 'Precipitation', 'SFXEmitter', 'WindEmitter'}:
                        scene.append({'member': member, 'line': i, 'record': row})
        terrain_bytes = z.read(TERRAIN_MEMBER)
        terrain = parse_terrain(terrain_bytes)
        terrain_metadata_bytes = z.read(TERRAIN_METADATA_MEMBER)
        terrain_meta = json.loads(terrain_metadata_bytes)
        terrain_material_bytes = z.read(TERRAIN_MATERIAL_MEMBER)
        terrain_materials = json.loads(terrain_material_bytes)
    actual = {'forest_placements': sum(len(f['records']) for f in forests),
              'forest_types': len(definitions), 'forest_files': len(forests)}
    if actual != EXPECTED: raise ValueError('Incomplete Akagi forest scope')
    if terrain_meta.get('materials') != terrain['material_names']: raise ValueError('Terrain metadata/binary mismatch')
    prepared = Path(prepared_dir or PREPARED)
    provenance = json.loads((prepared / 'manifests/akagi_forest_sources.json').read_text())
    expected = []
    index = 0
    for f in forests:
        expected.append({'member': f['member'], 'offset': index, 'count': len(f['records']), 'sha256': sha(f['payload'])})
        index += len(f['records'])
    if provenance != expected: raise ValueError('Accepted P22 forest provenance mismatch')
    # Reuse and independently compare the already prepared complete placements.
    prepared_forests = [r for r in records((prepared / 'prepared_forest.jsonl').read_bytes()) if r['type'].startswith('p22_akagi_')]
    source_flat = [r for f in forests for r in f['records']]
    if len(prepared_forests) != 25313: raise ValueError('P22 prepared Akagi count mismatch')
    for old, pre in zip(source_flat, prepared_forests):
        name = 'p22_akagi_' + sha(('forest:' + old['type']).encode())[:20]
        if pre != {**old, 'type': name, 'pos': point(old['pos'], DEFAULT_TRANSLATION)}:
            raise ValueError('P22 prepared placement differs from source rigid transform')
    return {'definitions': definitions, 'forests': forests, 'scene': scene, 'members': normalized,
            'terrain_bytes': terrain_bytes, 'terrain': terrain, 'terrain_metadata': terrain_meta, 'terrain_metadata_bytes': terrain_metadata_bytes,
            'terrain_materials': terrain_materials, 'terrain_material_bytes': terrain_material_bytes}


def inspect_requirements(source_zip=None, prepared_dir=None):
    source = _load(source_zip, prepared_dir)
    definitions, refs = [], []
    for kind, member, data in [('forest_type', DEFINITION_MEMBER, source['definitions']),
                               ('terrain_material', TERRAIN_MATERIAL_MEMBER, source['terrain_materials'])]:
        for i, (key, row) in enumerate(data.items()):
            definitions.append({'kind': kind, 'source_member': member, 'source_key': key, 'source_index': i, 'definition': row})
            fields = ['shapeFile'] if kind == 'forest_type' else [k for k, v in row.items() if isinstance(v, str) and '/' in v]
            for field in fields:
                if kind == 'terrain_material' and field not in TERRAIN_TEXTURE_FIELDS: raise ValueError('Unsupported terrain resource field')
                path = row[field]
                refs.append({'source_member': member, 'source_key': key, 'field': field, 'source_path': path,
                             'kind': 'shape' if kind == 'forest_type' else 'texture',
                             'source_member_exists': normalize_path(path) in source['members']})
    refs.append({'source_member': TERRAIN_METADATA_MEMBER, 'field': 'datafile', 'source_path': '/' + TERRAIN_MEMBER,
                 'kind': 'terrain', 'source_member_exists': True})
    return {'definitions': definitions, 'asset_references': refs, 'counts': dict(EXPECTED), 'source_archive_sha256': SOURCE_SHA256,
            'terrain': source['terrain'], 'source_scene_resources': source['scene']}


def _asset(path, mappings, level):
    normalized = {}
    for key, value in mappings.items():
        norm = normalize_path(key)
        if norm in normalized and normalized[norm] != value: raise ValueError('Ambiguous asset mapping')
        normalized[norm] = value
    value = normalized.get(normalize_path(path))
    if not isinstance(value, str): raise ValueError('Unresolved required canonical asset: ' + path)
    value = '/' + value.lstrip('/')
    if not value.startswith('/levels/' + level + '/') or '..' in value.split('/'): raise ValueError('Unsafe canonical resource path')
    return value


def compile_forest_terrain(asset_paths, resource_names, accepted_tree=ACCEPTED_TREE,
                          translation=DEFAULT_TRANSLATION, yaw_degrees=0, level='not_so_japan_toge',
                          *, source_zip=None, prepared_dir=None, terrain_policy=None, terrain_output_path=None):
    """Return forest/terrain bytes and explicit unresolved terrain contracts.

    Names must be registered by the caller; no fallback fabricated identities.
    Akina forest files/managed entries are retained, never placement-deduplicated.
    Scene manager/global ownership is handled by the caller, not emitted here.
    """
    translation = placement(translation, yaw_degrees)
    if not re.fullmatch(r'[A-Za-z_][A-Za-z0-9_]*', level): raise ValueError('Unsafe level name')
    source = _load(source_zip, prepared_dir)
    prefix = 'levels/' + level + '/'
    accepted_tree = Path(accepted_tree)
    managed_path = prefix + 'art/forest/managedItemData.json'
    accepted = json.loads((accepted_tree / managed_path).read_bytes())
    if len(accepted) != 20: raise ValueError('Accepted Akina forest type scope mismatch')
    merged = copy.deepcopy(accepted)
    files = {p.relative_to(accepted_tree).as_posix(): p.read_bytes() for p in
             (accepted_tree / prefix / 'forest').glob('*.forest4.json')}
    if len(files) != 20: raise ValueError('Accepted Akina forest file scope mismatch')
    type_map, definition_ledger, file_ledger, instance_ledger, anchors = {}, [], [], [], []
    for key, old in source['definitions'].items():
        name = resource_names.get(('forest_type', key), resource_names.get('forest_type:' + key, resource_names.get(key)))
        if not isinstance(name, str) or not re.fullmatch(r'[A-Za-z_][A-Za-z0-9_]*', name): raise ValueError('Missing registered forest type name')
        if name in merged: raise ValueError('Forest type identity collision; distinct placement types cannot be merged silently')
        out = copy.deepcopy(old)
        out['name'] = out['internalName'] = name
        out['shapeFile'] = _asset(old['shapeFile'], asset_paths, level)
        merged[name] = out
        type_map[key] = name
        definition_ledger.append({'source_member': DEFINITION_MEMBER, 'source_key': key, 'canonical_name': name,
                                  'source_definition': old, 'generated_definition': out, 'canonical_shape': out['shapeFile']})
    for f in source['forests']:
        stem = Path(f['member']).name.removesuffix('.forest4.json')
        if stem not in type_map: raise ValueError('Source forest filename/type mismatch')
        path = prefix + 'forest/' + type_map[stem] + '.forest4.json'
        if path in files: raise ValueError('Forest partition output collision')
        lines = []
        for i, old in enumerate(f['records'], 1):
            if old['type'] not in type_map: raise ValueError('Unresolved forest placement type')
            out = copy.deepcopy(old)
            out['pos'] = point(old['pos'], translation)
            out['type'] = type_map[old['type']]
            if 'rotationMatrix' in old and (len(old['rotationMatrix']) != 9 or not all(math.isfinite(v) for v in old['rotationMatrix'])):
                raise ValueError('Invalid source forest rotation')
            lines.append(json.dumps(out, sort_keys=True, allow_nan=False) + '\n')
            anchors.append(out['pos'])
            instance_ledger.append({'source_member': f['member'], 'source_line': i, 'output_member': path,
                                    'output_line': i, 'source_type': old['type'], 'canonical_type': out['type'],
                                    'protected_nonposition_type_sha256': sha(json_bytes({k:v for k,v in old.items() if k not in {'pos','type'}}))})
        files[path] = ''.join(lines).encode()
        file_ledger.append({'source_member': f['member'], 'source_sha256': sha(f['payload']),
                            'canonical_member': path, 'count': len(lines), 'canonical_sha256': sha(files[path])})
    files[managed_path] = json_bytes(merged)
    source_terrain_path = _asset('/' + TERRAIN_MEMBER, asset_paths, level)
    if not source_terrain_path.endswith('.ter'): raise ValueError('Terrain canonical extension mismatch')
    files[source_terrain_path.lstrip('/')] = source['terrain_bytes']
    terrain_path = source_terrain_path
    namespace_report = None
    terrain_definitions = {}
    if terrain_policy is not None:
        if not isinstance(terrain_policy, dict) or terrain_policy.get('mode') != 'source-equivalent-project-owned-namespace' or terrain_policy.get('active_source_key') != 'ASPHALT' or not terrain_policy.get('reason') or not terrain_policy.get('evidence'):
            raise ValueError('Unsupported or undocumented terrain policy')
        key = 'ASPHALT'
        name = resource_names.get(('terrain_material', key), resource_names.get('terrain_material:' + key))
        if not isinstance(name, str): raise ValueError('Namespace requires registered TerrainMaterial identity')
        if not terrain_output_path or terrain_output_path == source_terrain_path:
            raise ValueError('Namespace requires a separate canonical terrain derivative path')
        terrain_path = _asset('derivative', {'derivative': terrain_output_path}, level)
        if terrain_path == source_terrain_path: raise ValueError('Namespace requires a separate canonical terrain derivative path')
        if name == 'ASPHALT': raise ValueError('Akagi terrain identity must be namespaced independently')
        if not terrain_path.endswith('.ter'): raise ValueError('Terrain derivative must have .ter extension')
        terrain_bytes, namespace_report = rename_terrain_material(source['terrain_bytes'], {'ASPHALT': name})
        existing = accepted_tree / terrain_path.lstrip('/')
        if existing.exists(): raise ValueError('Cannot overwrite an accepted terrain resource')
        files[terrain_path.lstrip('/')] = terrain_bytes
        definition = copy.deepcopy(source['terrain_materials'][key])
        definition['name'] = definition['internalName'] = name
        definition['persistentId'] = str(uuid.uuid5(uuid.NAMESPACE_URL, 'nsjt/p25/terrain/' + SOURCE_SHA256 + '/' + name))
        definition['diffuseMap'] = _asset(definition['diffuseMap'], asset_paths, level)
        terrain_definitions[name] = definition
        files[prefix + 'art/terrain/akagi.materials.json'] = json_bytes(terrain_definitions)
    meta = copy.deepcopy(source['terrain_metadata'])
    if set(meta) - {'binaryFormat','datafile','heightmapImage','heightMapSize','heightMapItemSize','layerMapSize','layerMapItemSize','materials','size','version'}:
        raise ValueError('Unhandled terrain metadata field')
    meta['datafile'] = terrain_path
    if terrain_definitions: meta['materials'] = list(terrain_definitions)
    meta.pop('heightmapImage', None)  # optional authoring pointer retained below
    metadata_path = terrain_path[:-4] + '.terrain.json'
    files[metadata_path.lstrip('/')] = json_bytes(meta)
    terrain_scene = next(r for r in source['scene'] if r['record']['class'] == 'TerrainBlock')
    terrain_record = copy.deepcopy(terrain_scene['record'])
    terrain_record['position'] = point(terrain_record['position'], translation)
    terrain_record['terrainFile'] = terrain_path
    installed = Path(r'D:\SteamLibrary\steamapps\common\BeamNG.drive')
    native_evidence = []
    for relative in ['lua/ge/extensions/core/terrain.lua', 'lua/ge/extensions/core/forest.lua', 'lua/ge/extensions/editor/terrainEditor.lua']:
        p = installed / relative
        data = p.read_bytes()
        native_evidence.append({'file': str(p), 'sha256': sha(data)})
    if file_sha(source_zip or SOURCE) != SOURCE_SHA256: raise ValueError('Source archive changed during compilation')
    blockers = ([] if terrain_policy else [{'code': 'AKAGI_TERRAIN_MATERIAL_SELECTION_UNVERIFIED', 'source_member': TERRAIN_MATERIAL_MEMBER,
                 'reason': 'Two source ASPHALT definitions, one external stale texture; original Akina binding proof is not original Akagi binding proof',
                 'source_definitions': source['terrain_materials']}])
    report = {'schema': 'nsjt-p25-forest-terrain-1', 'counts': {**EXPECTED, 'combined_forest_placements': 69337,
                 'combined_forest_types': len(merged), 'combined_forest_files': 35},
              'placement': {'translation_m': translation, 'yaw_degrees': yaw_degrees, 'scale': 1},
              'forest_definitions': definition_ledger, 'forest_files': file_ledger, 'forest_placements': instance_ledger,
              'forest_anchor_bounds': {'min_xyz': [min(p[i] for p in anchors) for i in range(3)],
                                       'max_xyz': [max(p[i] for p in anchors) for i in range(3)],
                                       'scope': 'Instance anchors only; excludes mesh canopy bounds'},
              'accepted_akina_placements_and_types_unchanged': True,
              'terrain': {**source['terrain'], 'binary_byte_identical': namespace_report is None, 'canonical_member': terrain_path.lstrip('/'),
                          'source_binary_canonical_member': source_terrain_path.lstrip('/'), 'identity_only_namespace': namespace_report,
                          'canonical_metadata_member': metadata_path.lstrip('/'), 'source_metadata': source['terrain_metadata'],
                          'source_scene_record': terrain_scene, 'proposed_generated_scene_record': terrain_record,
                          'terrain_material_registration_deferred': not terrain_definitions, 'native_terrain_contact': 'Unknown',
                          'source_original_selection': 'Unknown; canonical namespace uses explicitly documented project-owned equivalent policy',
                          'source_material_definitions': source['terrain_materials'], 'policy': terrain_policy,
                          'sample_grid_horizontal_extent_m': [255 * terrain_record['squareSize']] * 2,
                          'full_cell_grid_horizontal_extent_m': [256 * terrain_record['squareSize']] * 2,
                          'extent_limit': 'Both numerical interpretations recorded; native outer boundary/contact not measured',
                          'inactive_duplicate': 'Exact metadata retained; not registered. No universal obsolete claim.'},
              'ownership': {'forest_manager': 'theForest', 'forest_manager_count': 1, 'scene_owner': 'caller',
                            'akagi_global_records': [r for r in source['scene'] if r['record']['class'] in ENV_GLOBAL],
                            'stage_local_effect_records': [r for r in source['scene'] if r['record']['class'] not in ENV_GLOBAL | {'TerrainBlock'}],
                            'global_policy': 'Caller retains one accepted Akina world environment; explicit source provenance/adaptation needed for every Akagi global record'},
              'installed_evidence': native_evidence, 'blockers': blockers, 'runtime_verified': False,
              'multi_terrain_limitations': ['core/terrain.lua caches only first TerrainBlock; stage-aware queries must select explicit TerrainBlock, never assume helper routing',
                                           'Native multi-terrain rendering/collision acceptance Unknown; editor enum support does not prove physics'],
              'official_references': ['https://documentation.beamng.com/modding/levels/level_classes/terrainblock/',
                                      'https://documentation.beamng.com/modding/levels/level_formats/terrain/']}
    return {'files': files, 'report': report, 'forest_type_names': type_map, 'terrain_material_definitions': terrain_definitions,
            'source_metadata': {TERRAIN_MEMBER: source['terrain_bytes'], TERRAIN_MATERIAL_MEMBER: source['terrain_material_bytes'],
                                TERRAIN_METADATA_MEMBER: source['terrain_metadata_bytes']},
            'scene_resource_rewrites': {'/' + TERRAIN_MEMBER: terrain_path}}
