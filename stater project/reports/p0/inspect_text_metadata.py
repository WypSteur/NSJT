"""P0 evidence collector; no extraction, execution of source code, or game APIs.

Reads bounded JSON/terrain payloads and DAE prefixes. Writes metadata only.
Not an importer, geometry parser, exhaustive dependency resolver, or load test.
"""
import argparse
from collections import Counter, defaultdict
import hashlib
import json
from pathlib import Path, PurePosixPath
import re
import zipfile

LIMIT = 2 * 1024 * 1024


def strings(value):
    if isinstance(value, str):
        yield value
    elif isinstance(value, dict):
        for child in value.values():
            yield from strings(child)
    elif isinstance(value, list):
        for child in value:
            yield from strings(child)


def collect(directory):
    materials = []
    maps = []
    issues = []
    for archive in sorted(directory.glob('gameproject*.zip')):
        with zipfile.ZipFile(archive, 'r') as z:
            files = [i for i in z.infolist() if not i.is_dir()]
            names = {i.filename for i in files}
            level = next(n.split('/')[1] for n in sorted(names) if n.startswith('levels/'))
            root = 'levels/' + level + '/'
            classes = Counter()
            collision_modes = Counter()
            road_instances = []
            terrain_objects = []
            forest_objects = []
            map_record = {
                'archive': archive.name, 'level_root': root,
                'extensions': dict(sorted(Counter(PurePosixPath(n).suffix.lower() for n in names).items())),
                'forest_payload_count': sum(n.endswith('.forest4.json') for n in names),
                'managed_forest_data': sorted(n for n in names if n.endswith('managedItemData.json')),
                'collision_filename_candidates': sorted(n for n in names if re.search(r'coll[si]*[is]*ion', n, re.I) and n.endswith('.dae')),
                'road_filename_candidates_count': sum('road' in PurePosixPath(n).name.lower() and n.endswith('.dae') for n in names),
                'links': [], 'terrain_metadata': [], 'terrain_payloads': [], 'dae_header_samples': [],
            }
            for info in files:
                n = info.filename
                if n.endswith('.ter') and info.file_size <= LIMIT:
                    payload = z.read(info)
                    map_record['terrain_payloads'].append({
                        'member': n, 'size_bytes': len(payload),
                        'sha256': hashlib.sha256(payload).hexdigest(),
                        'first_five_bytes_hex': payload[:5].hex(),
                    })
                selected = (n.endswith(('.materials.json', '.terrain.json', '.link')) or
                            n == root + 'info.json' or n.endswith('items.level.json'))
                if not selected:
                    continue
                if info.file_size > LIMIT:
                    issues.append({'archive': archive.name, 'member': n, 'issue': 'over read limit'})
                    continue
                try:
                    data = z.read(info).decode('utf-8-sig')
                    if n.endswith('items.level.json'):
                        objects = [(line, json.loads(s)) for line, s in enumerate(data.splitlines(), 1) if s.strip()]
                        for line, obj in objects:
                            cls = obj.get('class', '<absent>')
                            classes[cls] += 1
                            entry = {'member': n, 'line': line, 'fields': obj}
                            if cls == 'TerrainBlock':
                                terrain_objects.append(entry)
                            if cls == 'Forest':
                                forest_objects.append(entry)
                            if cls == 'TSStatic':
                                collision_modes[str(obj.get('collisionType', '<absent>'))] += 1
                                if 'road' in str(obj.get('shapeName', '')).lower() and len(road_instances) < 3:
                                    road_instances.append(entry)
                        continue
                    obj = json.loads(data)
                    if n.endswith('.materials.json'):
                        for key, value in obj.items():
                            if not isinstance(value, dict):
                                continue
                            canonical = json.dumps(value, sort_keys=True, separators=(',', ':'))
                            digest = hashlib.sha256(canonical.encode()).hexdigest()
                            # Both relative levels/... and absolute /levels/... occur.
                            normalized = re.sub(r'(/?levels/)gameproject_[^/]+/', r'\1_stage_/', canonical, flags=re.I)
                            materials.append({
                                'archive': archive.name, 'member': n, 'key': key,
                                'name': value.get('name'), 'class': value.get('class'),
                                'mapTo': value.get('mapTo'), 'definition_sha256': digest,
                                'stage_root_normalized_definition_sha256': hashlib.sha256(normalized.encode()).hexdigest(),
                                'path_strings': sorted(set(s for s in strings(value) if '/' in s or '\\' in s)),
                            })
                    elif n.endswith('.terrain.json'):
                        map_record['terrain_metadata'].append({'member': n, 'fields': obj})
                    elif n.endswith('.link'):
                        map_record['links'].append({'member': n, 'fields': obj})
                    else:
                        map_record['declared_info'] = {k: obj.get(k) for k in ('title', 'authors', 'description', 'spawnPoints')}
                except (ValueError, UnicodeError, RuntimeError, OSError) as exc:
                    issues.append({'archive': archive.name, 'member': n, 'issue': str(exc)})
            sample_names = sorted(n for n in names if n.endswith('.dae') and 'road' in PurePosixPath(n).name.lower())[:1]
            sample_names += map_record['collision_filename_candidates'][:1]
            if not sample_names:
                sample_names = sorted(n for n in names if n.endswith('.dae') and '/gameproject/' in n)[:1]
            for n in dict.fromkeys(sample_names):
                with z.open(n) as stream:
                    prefix = stream.read(8192).decode('utf-8', errors='replace')
                version = re.search(r'<COLLADA\b[^>]*version="([^"]+)"', prefix)
                unit = re.search(r'<unit\b([^>]*)', prefix)
                up = re.search(r'<up_axis>([^<]+)', prefix)
                map_record['dae_header_samples'].append({
                    'member': n, 'prefix_bytes_limit': 8192,
                    'collada_version': version.group(1) if version else None,
                    'declared_unit_attributes': unit.group(1).strip() if unit else None,
                    'declared_up_axis': up.group(1) if up else None,
                })
            map_record.update(scene_class_counts=dict(sorted(classes.items())),
                              tsstatic_collision_modes=dict(sorted(collision_modes.items())),
                              road_instance_samples=road_instances, terrain_objects=terrain_objects,
                              forest_objects=forest_objects)
            maps.append(map_record)
    duplicates = {}
    for field in ('key', 'name', 'mapTo'):
        index = defaultdict(list)
        for item in materials:
            if isinstance(item.get(field), str) and item[field]:
                index[item[field]].append(item)
        duplicates[field] = [
            {'value': value, 'differing_serialized_definitions': len({e['definition_sha256'] for e in entries}) > 1,
             'entries': entries}
            for value, entries in sorted(index.items())
            if len({e['archive'] for e in entries}) > 1
        ]
    return {
        'status': 'Observed', 'read_only_sources': True,
        'scope': 'gameproject*.zip; bounded text JSON + DAE prefixes; metadata output only',
        'json_member_byte_limit': LIMIT, 'issues': issues, 'maps': maps,
        'material_definition_count': len(materials),
        'material_class_counts': dict(sorted(Counter(str(m['class']) for m in materials).items())),
        'cross_archive_material_duplicates': duplicates,
        'limitations': ['No geometry, endpoint, terrain-height, rights or engine validation.',
                        'Different serialized definitions may differ only in source paths.',
                        'Repeated material names/mapTo are candidates; loaded scope/order not tested.',
                        'DAE unit/up-axis declarations do not validate world placement or drivable scale.',
                        'Forest payloads, Lua and referenced textures are not parsed by this collector.'],
    }


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('directory', type=Path)
    parser.add_argument('--output', required=True, type=Path)
    args = parser.parse_args()
    if not args.directory.is_dir():
        parser.error('input is not a directory')
    result = collect(args.directory)
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(result, indent=2, ensure_ascii=False) + '\n', encoding='utf-8')
    print(f"Maps: {len(result['maps'])}; material definitions: {result['material_definition_count']}; issues: {len(result['issues'])}")
    raise SystemExit(1 if result['issues'] else 0)
