#!/usr/bin/env python3
"""Read pilot ZIPs in memory; emit deterministic dependency metadata, never assets.

Path matches are static evidence only. A case or extension alternative does not
assert BeamNG's runtime resolution. No Lua or other supplied source is executed.
"""
from __future__ import annotations

import argparse
from collections import Counter, defaultdict
import hashlib
import json
from pathlib import Path, PurePosixPath
import posixpath
import re
import xml.etree.ElementTree as ET
import zipfile

PILOTS = ('gameproject_akina_day_dry', 'gameproject_akagi')
FILE_SUFFIX = re.compile(r'\.(?:dae|dts|png|dds|jpg|jpeg|ter|json|lua|ogg|mp3|wav|html|prefab|link)$', re.I)
STAGE_ROOT = re.compile(r'(?i)(/?levels/)gameproject_[^/]+/')


def canonical(value):
    return json.dumps(value, sort_keys=True, ensure_ascii=False, separators=(',', ':'))


def digest(value):
    return hashlib.sha256(canonical(value).encode()).hexdigest()


def hash_file(path):
    h = hashlib.sha256()
    with path.open('rb') as handle:
        for block in iter(lambda: handle.read(1024 * 1024), b''):
            h.update(block)
    return h.hexdigest()


def normalize_stage(value):
    if isinstance(value, str):
        return STAGE_ROOT.sub(lambda m: m[1] + '_stage_/', value)
    if isinstance(value, list):
        return [normalize_stage(v) for v in value]
    if isinstance(value, dict):
        return {k: normalize_stage(v) for k, v in value.items()}
    return value


def walk_strings(value, prefix=''):
    if isinstance(value, str):
        yield prefix, value
    elif isinstance(value, dict):
        for k, v in sorted(value.items()):
            yield from walk_strings(v, prefix + '/' + str(k))
    elif isinstance(value, list):
        for i, v in enumerate(value):
            yield from walk_strings(v, prefix + '/' + str(i))


def resolve_reference(reference, source_member, members):
    """Resolve package membership conservatively, retaining candidate ambiguity."""
    literal = reference.replace('\\', '/')
    if literal.startswith('file://') or re.match(r'^[A-Za-z]:', literal):
        return {'resolution': 'external-local-path', 'candidates': []}
    if literal.startswith('/') or literal.startswith(('levels/', 'vehicles/', 'art/', 'assets/')):
        path = posixpath.normpath(literal.lstrip('/'))
    else:
        path = posixpath.normpath(posixpath.join(posixpath.dirname(source_member), literal))
    names = set(members)
    if path in names:
        return {'resolution': 'exact', 'candidates': [path]}
    folded = sorted(n for n in names if n.casefold() == path.casefold())
    if folded:
        return {'resolution': 'case-only', 'candidates': folded}
    # BeamNG's cooker conventions motivate inspection, not a runtime guarantee.
    if path.lower().endswith('.png'):
        alternative = path[:-4] + '.dds'
        matches = sorted(n for n in names if n.casefold() == alternative.casefold())
        if matches:
            return {'resolution': 'png-to-dds-candidate', 'candidates': matches}
    return {'resolution': 'unresolved-in-package', 'candidates': []}


def parse_json_records(data, member):
    text = data.decode('utf-8-sig')
    if member.endswith('items.level.json') or member.endswith('.forest4.json'):
        return [(i, json.loads(line)) for i, line in enumerate(text.splitlines(), 1) if line.strip()]
    return [(None, json.loads(strip_json_comments(text)))]


def strip_json_comments(text):
    """Ignore // and /* */ comments outside strings, preserving line numbers.

    Actual pilot license-plate metadata contains //US. This read-only lexical
    adaptation does not assert which JSON dialect the engine accepts.
    """
    pattern = r'"(?:\\.|[^"\\])*"|//[^\r\n]*|/\*[\s\S]*?\*/'
    return re.sub(pattern, lambda m: m[0] if m[0].startswith('"') else
                  ''.join('\n' if c == '\n' else ' ' for c in m[0]), text)


def parse_dae_metadata(data):
    root = ET.fromstring(data)
    ns = {'c': root.tag.split('}')[0][1:]} if '}' in root.tag else {'c': ''}
    materials = {e.get('id'): {'id': e.get('id'), 'name': e.get('name'),
                  'effect_targets': [v.get('url') for v in e.findall('c:instance_effect', ns)]}
                 for e in root.findall('.//c:library_materials/c:material', ns)}
    ids = {e.get('id') for e in root.iter() if e.get('id')}
    missing = sorted({e.get('url')[1:] for e in root.iter()
                      if e.get('url', '').startswith('#') and e.get('url')[1:] not in ids})
    binds = []
    for e in root.findall('.//c:instance_material', ns):
        target = e.get('target', '').lstrip('#')
        binds.append({'symbol': e.get('symbol'), 'target': e.get('target'),
                      'material_name': materials.get(target, {}).get('name'),
                      'target_resolves': target in materials})
    return {'status': 'Observed', 'material_definitions': list(materials.values()),
            'instance_materials': binds,
            'primitive_symbols': sorted({e.get('material') for e in root.iter() if e.get('material')}),
            'collision_node_names': sorted({e.get('name') for e in root.findall('.//c:node', ns)
                                             if re.match(r'(?i)(?:colmesh|collision|col)-?\d', e.get('name', ''))}),
            'missing_internal_url_ids': missing,
            'image_paths': [e.text for e in root.findall('.//c:library_images/c:image/c:init_from', ns) if e.text]}


def material_summary(member, key, definition):
    paths = [{'field': field, 'reference': value} for field, value in walk_strings(definition)
             if FILE_SUFFIX.search(value)]
    return {'definition_id': member + '#' + key, 'member': member, 'key': key,
            'name': definition.get('name', key), 'mapTo': definition.get('mapTo'),
            'class': definition.get('class'), 'groundType': definition.get('groundType'),
            'groundmodelName': definition.get('groundmodelName'),
            'persistentId': definition.get('persistentId'),
            'definition_sha256': digest(definition),
            'stage_root_normalized_sha256': digest(normalize_stage(definition)),
            'file_references': paths}


def analyze_archive(path):
    result = {'stage_id': path.stem, 'archive': path.name, 'archive_sha256': hash_file(path),
              'status': 'Observed', 'rights': {'status': 'Unknown', 'handling': 'restricted-local-only'},
              'file_edges': [], 'materials': [], 'dae': [], 'scene_instances': [],
              'symbolic_edges': [], 'forest': [], 'controllers': [], 'parse_errors': [],
              'checkpoints': [], 'road_collision_relationships': [], 'commented_json_members': []}
    with zipfile.ZipFile(path, 'r') as z:
        members = sorted(i.filename for i in z.infolist() if not i.is_dir())
        result['member_count'] = len(members)
        result['duplicate_casefold_members'] = sorted(k for k, v in Counter(n.casefold() for n in members).items() if v > 1)
        objects = []
        material_defs = {}
        forest_defs = {}
        for member in members:
            if not member.lower().endswith('.json'):
                continue
            try:
                payload = z.read(member)
                records = parse_json_records(payload, member)
                if not member.endswith(('items.level.json', '.forest4.json')):
                    text = payload.decode('utf-8-sig')
                    if strip_json_comments(text) != text:
                        result['commented_json_members'].append(member)
            except (ValueError, UnicodeError) as exc:
                result['parse_errors'].append({'member': member, 'error': str(exc)})
                continue
            forest_types = Counter()
            for line, data in records:
                source = member + (':' + str(line) if line is not None else '')
                for field, value in walk_strings(data):
                    if FILE_SUFFIX.search(value):
                        result['file_edges'].append({'source': source, 'field': field, 'reference': value,
                            **resolve_reference(value, member, members)})
                if member.endswith('.materials.json') and isinstance(data, dict):
                    for key, definition in sorted(data.items()):
                        if not isinstance(definition, dict):
                            continue
                        summary = material_summary(member, key, definition)
                        result['materials'].append(summary)
                        material_defs[summary['definition_id']] = definition
                if member.endswith('managedItemData.json') and isinstance(data, dict):
                    for key, definition in sorted(data.items()):
                        forest_defs[key] = {'member': member, 'definition_key': key,
                            'shapeFile': definition.get('shapeFile'),
                            'explicit_collision_fields': {k: definition[k] for k in ('collidable', 'collisionType') if k in definition}}
                if member.endswith('items.level.json'):
                    objects.append((source, data))
                if member.endswith('.forest4.json'):
                    forest_types.update(v for f, v in walk_strings(data) if f.endswith('/type'))
                if member.endswith('.terrain.json'):
                    result['terrain_metadata'] = {'member': member, 'size': data.get('size'),
                                                  'materials': data.get('materials'), 'version': data.get('version')}
                if 'wetmat_data' in member and isinstance(data, list):
                    result['wet_material_table'] = {'member': member,
                        'entries': [{'material': row[0], 'roughness': row[1], 'groundType': row[2]}
                                    for row in data if isinstance(row, list) and len(row) >= 3]}
            if member.endswith('.forest4.json'):
                result['forest'].append({'source': member, 'instance_count': len(records),
                                         'types': dict(sorted(forest_types.items()))})
        result['scene_class_counts'] = dict(sorted(Counter(o.get('class', 'unknown') for _, o in objects).items()))
        payload_hashes = {}
        for material in result['materials']:
            for reference in material['file_references']:
                resolution = resolve_reference(reference['reference'], material['member'], members)
                reference.update(resolution)
                reference['candidate_payloads'] = []
                for candidate in resolution['candidates']:
                    if candidate not in payload_hashes:
                        payload_hashes[candidate] = hashlib.sha256(z.read(candidate)).hexdigest()
                    reference['candidate_payloads'].append({'member': candidate,
                        'sha256': payload_hashes[candidate], 'size_bytes': z.getinfo(candidate).file_size})
        name_to_mat = defaultdict(list)
        slot_to_mat = defaultdict(list)
        for m in result['materials']:
            name_to_mat[m['name']].append(m['definition_id'])
            if m['mapTo']:
                slot_to_mat[m['mapTo']].append(m['definition_id'])
        for member in members:
            if member.lower().endswith('.dae'):
                try:
                    mesh = {'member': member, **parse_dae_metadata(z.read(member))}
                    for bind in mesh['instance_materials']:
                        bind['material_definition_candidates'] = slot_to_mat.get(bind['material_name'], [])
                    for image in mesh['image_paths']:
                        result['file_edges'].append({'source': member, 'field': 'DAE/library_images/init_from',
                            'reference': image, **resolve_reference(image, member, members)})
                    result['dae'].append(mesh)
                except (ET.ParseError, UnicodeError) as exc:
                    result['parse_errors'].append({'member': member, 'error': str(exc)})
            elif member.lower().endswith('.lua'):
                text = z.read(member).decode('utf-8-sig')
                scene_names = sorted({m[1] for m in re.findall(r'findObject\(([\"\'])([^\"\']+)\1\)', text)})
                literals = sorted(set(re.findall(r'[\"\']([^\"\'\n\r]+)[\"\']', text)))
                relevant = [v for v in literals if FILE_SUFFIX.search(v) and len(v) < 300]
                result['controllers'].append({'member': member, 'executed': False,
                    'source_sha256': hashlib.sha256(z.read(member)).hexdigest(),
                    'literal_scene_names': scene_names,
                    'literal_file_leads': relevant,
                    'dynamic_scope_flags': {k: k in text for k in ['getCurrentLevelIdentifier', 'levelfolder',
                        'scenetree:getAllObjects', 'loadJsonMaterialsFile', 'setDryWetMaterials',
                        'groundType', 'ASPHALT_WET', 'jsonWriteFile']},
                    'stage_specific_material_prefixes': sorted(set(re.findall(r'MI_(?:akina|akagi)[A-Za-z0-9_]+', text)))})
        scene_names = {o.get('name') for _, o in objects if o.get('name')}
        result['scene_named_objects'] = [{'source': source, 'name': o['name'], 'class': o.get('class'),
                                          'persistentId': o.get('persistentId')}
                                         for source, o in objects if o.get('name')]
        result['scene_parent_edges'] = [{'source': source, 'reference': o['__parent'],
                                         'same_stage_name_exists': o['__parent'] in scene_names}
                                        for source, o in objects if o.get('__parent')]
        for c in result['controllers']:
            c['literal_scene_name_resolution'] = {n: n in scene_names for n in c['literal_scene_names']}
        mesh_by_member = {m['member']: m for m in result['dae']}
        for source, obj in objects:
            for field in ('material', 'Material', 'topMaterial', 'bottomMaterial', 'sideMaterial', 'groundmodelName'):
                value = obj.get(field)
                if isinstance(value, str) and value:
                    result['symbolic_edges'].append({'source': source, 'field': field, 'reference': value,
                        'definition_candidates': name_to_mat.get(value, []),
                        'resolution': 'same-package-material-name' if value in name_to_mat else 'unknown-runtime-symbol'})
            instance = {k: obj[k] for k in ('name', 'class', 'persistentId', '__parent', 'shapeName',
                'position', 'rotationMatrix', 'scale', 'collisionType', 'decalType', 'isRenderEnabled',
                'hidden', 'terrainFile') if k in obj}
            if obj.get('class') in ('TSStatic', 'TerrainBlock', 'Forest'):
                instance['source'] = source
                if 'shapeName' in obj:
                    resolution = resolve_reference(obj['shapeName'], source.split(':')[0], members)
                    instance['shape_resolution'] = resolution
                    mesh = mesh_by_member.get(next(iter(resolution['candidates']), None), {})
                    bound = sorted({b['material_name'] for b in mesh.get('instance_materials', []) if b['material_name']})
                    # Semantic evidence is explicit slot + groundType, not filename classification.
                    asphalt_mats = [m for m in result['materials'] if m.get('mapTo') in bound
                                    and str(m.get('groundType', '')).startswith('ASPHALT')]
                    evidence = []
                    if asphalt_mats:
                        evidence.append('DAE binding resolves to material declaring asphalt groundType')
                    if mesh.get('collision_node_names'):
                        evidence.append('DAE visual scene contains collision-named nodes')
                    if evidence:
                        result['road_collision_relationships'].append({'scene_source': source,
                            'shape_candidates': resolution['candidates'], 'slot_names': bound,
                            'asphalt_material_ids': [m['definition_id'] for m in asphalt_mats],
                            'collision_node_names': mesh.get('collision_node_names', []),
                            'collisionType': obj.get('collisionType'), 'isRenderEnabled': obj.get('isRenderEnabled'),
                            'evidence': evidence, 'physical_contact': 'Unknown'})
                result['scene_instances'].append(instance)
            if re.search(r'(?i)checkpoint|beamngwaypoint', obj.get('class', '') + ' ' + obj.get('name', '')):
                result['checkpoints'].append({'source': source, **{k: obj[k] for k in
                    ('name', 'class', 'position', 'rotationMatrix', 'scale', '__parent') if k in obj}})
        result['forest_definitions'] = forest_defs
        for f in result['forest']:
            f['type_resolution'] = {t: forest_defs.get(t) for t in f['types']}
        result['ground_model_links'] = [{'material_id': m['definition_id'], 'groundType': m['groundType'],
                'groundmodelName': m['groundmodelName'], 'runtime_physics': 'Unknown'}
                for m in result['materials'] if m['groundType'] or m['groundmodelName']]
        result['packaged_ground_model_files'] = [n for n in members if re.search(r'(?i)(?:groundmodels/|groundmodels\.json$)', n)]
        result['checkpoint_like_members'] = [n for n in members if re.search(r'(?i)checkpoint|race|scenario|mission', n)
                                            and not n.endswith('items.level.json')]
        result['dependency_counts'] = dict(sorted(Counter(e['resolution'] for e in result['file_edges']).items()))
        result['internal_dae_unresolved_count'] = sum(len(m['missing_internal_url_ids']) for m in result['dae'])
        result['mesh_material_binding_counts'] = dict(sorted(Counter('same-package-slot' if b['material_definition_candidates']
            else 'unresolved-in-package' for m in result['dae'] for b in m['instance_materials']).items()))
        result['unknowns'] = ['Runtime load scope and winning definitions when multiple packages are mounted',
            'Base-game/external dependencies are not resolved against an installation',
            'Omitted scene fields and engine defaults are not assumed',
            'Controller analysis is lexical; dynamic expressions/call graphs are not fully resolved',
            'Collision contact, groundmodel friction and full checkpoint/gameplay semantics require in-game testing']
        result['_definitions'] = material_defs
    return result


def material_conflicts(stages):
    conflicts = {}
    for field in ('name', 'mapTo'):
        groups = defaultdict(list)
        for s in stages:
            for m in s['materials']:
                if str(m.get('class', '')).lower() == 'material' and m.get(field):
                    groups[m[field]].append((s, m))
        output = []
        for identifier, items in sorted(groups.items()):
            if len({s['stage_id'] for s, m in items}) < 2:
                continue
            definitions = [s['_definitions'][m['definition_id']] for s, m in items]
            candidate_payload_signatures = [canonical([(r['field'], [p['sha256'] for p in r['candidate_payloads']])
                                                      for r in m['file_references']]) for s, m in items]
            differing = sorted(k for k in set().union(*(d.keys() for d in definitions))
                               if len({canonical(normalize_stage(d.get(k))) for d in definitions}) > 1)
            output.append({'identifier': identifier, 'status': 'Observed',
                'definitions': [{'stage_id': s['stage_id'], **m} for s, m in items],
                'raw_definitions_differ': len({m['definition_sha256'] for s, m in items}) > 1,
                'stage_root_normalized_definitions_differ': len({m['stage_root_normalized_sha256'] for s, m in items}) > 1,
                'differing_top_level_fields_after_root_normalization': differing,
                'candidate_texture_payloads_equal': len(set(candidate_payload_signatures)) == 1,
                'candidate_texture_payload_comparison_complete': all(r['candidate_payloads'] for s, m in items for r in m['file_references']),
                'runtime_winner': 'Unknown'})
        conflicts[field] = output
    return conflicts


def analyze(directory):
    stages = [analyze_archive(directory / (s + '.zip')) for s in PILOTS]
    conflicts = material_conflicts(stages)
    for s in stages:
        del s['_definitions']
    shared_scene_names = sorted(set(o['name'] for o in stages[0]['scene_named_objects']) &
                                set(o['name'] for o in stages[1]['scene_named_objects']))
    shared_scene_persistent_ids = sorted(set(o['persistentId'] for o in stages[0]['scene_named_objects'] if o['persistentId']) &
                                         set(o['persistentId'] for o in stages[1]['scene_named_objects'] if o['persistentId']))
    return {'schema_version': 'p1-dependencies-1', 'status': 'Observed', 'read_only': True,
            'in_game_verified': False, 'stages': stages, 'pilot_material_conflicts': conflicts,
            'cross_stage_shared_scene_names': shared_scene_names,
            'cross_stage_shared_named_object_persistent_ids': shared_scene_persistent_ids}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('directory', type=Path)
    parser.add_argument('--output', type=Path, default=Path('reports/p1/dependencies.json'))
    args = parser.parse_args()
    report = analyze(args.directory)
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(report, indent=2, ensure_ascii=False) + '\n', encoding='utf-8')
    for s in report['stages']:
        print(s['stage_id'], 'DAE', len(s['dae']), 'dependencies', s['dependency_counts'], 'errors', len(s['parse_errors']))
    return int(any(s['parse_errors'] or s['internal_dae_unresolved_count'] for s in report['stages']))


if __name__ == '__main__':
    raise SystemExit(main())
