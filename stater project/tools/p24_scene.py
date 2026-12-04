"""Compile the original Akina scene into one private authored-level hierarchy.

No extraction, runtime access, controller execution, mesh edits or inferred
transform defaults. A blocked result still accounts for every source record;
callers must inspect ``report['blockers']`` before accepting a package.
"""
from __future__ import annotations

import collections
import copy
import hashlib
import json
from pathlib import Path
import re
import uuid
import zipfile

from p1_geometry import load_scene_records
from p22_stage_assembly import CLASSES, SPATIAL, PILOTS, sha

ROOT = Path(__file__).resolve().parents[1]
SOURCE = ROOT.parent / 'Initial D The Arcade Map Ports/gameproject_akina_day_dry.zip'
VERSION = 'p24-scene-1'
RESERVED = {'MissionGroup': 'SimGroup', 'PlayerDropPoints': 'SimGroup',
            'theLevelInfo': 'LevelInfo', 'theForest': 'Forest'}
SYMBOL_FIELDS = frozenset({'material', 'cubemap0', 'nightCubemap',
    'globalEnviromentMap', 'moonMat', 'flareType', 'track', 'dataBlock',
    'soundAmbience', 'animationType', 'sourceGroup'})


def source_key(record):
    return record['_member'] + ':' + str(record['_line'])


def _bytes(value):
    return (json.dumps(value, sort_keys=True, allow_nan=False,
                       separators=(',', ':')) + '\n').encode('utf-8')


def _payload(record):
    # Only parser provenance is removed. Unknown/dynamic source fields survive.
    return {k: copy.deepcopy(v) for k, v in record.items()
            if k not in ('_member', '_line')}


def _vfs(value):
    return isinstance(value, str) and bool(re.match(r'^/?(?:levels|art|core|vehicles)/', value, re.I))


def compile_scene(asset_paths, reference_names=None, level='not_so_japan_toge',
                  source_archive=None, *, records=None, source_info=None):
    """Return ``(files: dict[str, bytes], report)`` without writing anything.

    ``asset_paths`` keys are exact source VFS references, values absolute output
    VFS paths; explicit same-path values document pinned base-game resources.
    ``reference_names`` similarly maps symbolic material/datablock/audio names.
    Omitted or ambiguous mappings become blockers, never implicit substitutions.
    ``records`` is a provenance-bearing input seam for targeted negative tests.
    Production archive inputs are checked against the existing immutable pin.
    """
    if not re.fullmatch(r'[A-Za-z0-9_]+', level):
        raise ValueError('Unsafe authored level identifier')
    reference_names = dict(reference_names or {})
    asset_paths = dict(asset_paths)
    archive_sha = None
    if records is None:
        source_archive = Path(source_archive or SOURCE)
        archive_sha = sha(source_archive)
        if archive_sha != PILOTS['akina'][1]:
            raise ValueError('Akina source archive differs from immutable source pin')
        with zipfile.ZipFile(source_archive) as archive:
            records = load_scene_records(archive)
            source_info = json.loads(archive.read('levels/' + PILOTS['akina'][0] + '/info.json'))
        if len(records) != 1047:
            raise ValueError('Existing complete Akina inventory requires 1047 records')
    records = copy.deepcopy(list(records))
    keys = [source_key(r) for r in records]
    if len(keys) != len(set(keys)):
        raise ValueError('Duplicate source member/line identity')
    # Fail before serializing NaN or silently accepting an unsupported class.
    for record in records:
        if record.get('class') not in CLASSES:
            raise ValueError('Unreviewed scene class: ' + str(record.get('class')))
        _bytes(record)

    blockers, refs, ownership, dispositions = [], [], [], []
    def block(code, source, field, value, **extra):
        blockers.append({'code': code, 'source': source, 'field': field,
                         'value': value, 'status': 'Observed', **extra})

    by_name = collections.defaultdict(list)
    by_id = collections.defaultdict(list)
    generated = []
    for original, key in zip(records, keys):
        old = original.get('name')
        reserved = old in RESERVED and original['class'] == RESERVED[old]
        name = old if reserved else 'p24_akina_' + hashlib.sha256(key.encode()).hexdigest()[:20]
        record = _payload(original)
        record.update(name=name, persistentId=str(uuid.uuid5(uuid.NAMESPACE_URL,
            'nsjt/p24/2401/' + level + '/akina/' + key)))
        generated.append(record)
        if old:
            by_name[old].append(name)
        if original.get('persistentId'):
            by_id[original['persistentId']].append(key)
        if reserved:
            ownership.append({'source': key, 'source_name': old,
                'generated_name': name, 'class': original['class'],
                'policy': 'Akina source record is the single authored-world owner',
                'source_fields_preserved': True})
    counts = collections.Counter(r['name'] for r in generated)
    for name, count in counts.items():
        if count != 1:
            block('DUPLICATE_GENERATED_NAME', None, 'name', name, count=count)
    for name, cls in RESERVED.items():
        owners = [r for r in generated if r['name'] == name and r['class'] == cls]
        if len(owners) != 1:
            block('RESERVED_OWNER_COUNT', None, 'name', name, count=len(owners))

    def relation(key, field, old):
        candidates = by_name.get(old, [])
        resolution = 'resolved' if len(candidates) == 1 else ('ambiguous' if candidates else 'unresolved')
        refs.append({'source': key, 'field': field, 'kind': 'scene-object',
            'original': old, 'targets': candidates, 'resolution': resolution})
        if len(candidates) == 1:
            return candidates[0]
        # Source cloneOrigin is serialized editor provenance; its native effect
        # is not established, so preserve it and explicitly retain the gap.
        block('UNRESOLVED_CLONE_PROVENANCE' if field == 'cloneOrigin' else 'UNRESOLVED_SCENE_REFERENCE',
              key, field, old, candidates=candidates)
        return old

    def resources(value, key, field=''):
        if isinstance(value, dict):
            return {k: resources(v, key, field + '/' + k if field else k) for k, v in value.items()}
        if isinstance(value, list):
            return [resources(v, key, field + '/' + str(i)) for i, v in enumerate(value)]
        symbolic = field.split('/')[-1] in SYMBOL_FIELDS and isinstance(value, str)
        if not (_vfs(value) or symbolic):
            return value
        kind = 'asset-path' if _vfs(value) else 'symbolic-resource'
        mapping = asset_paths if kind == 'asset-path' else reference_names
        replacement = mapping.get(value)
        if not isinstance(replacement, str) or not replacement:
            refs.append({'source': key, 'field': field, 'kind': kind,
                'original': value, 'generated': value, 'resolution': 'unresolved'})
            block('UNRESOLVED_ASSET_PATH' if kind == 'asset-path' else 'UNRESOLVED_RESOURCE_NAME',
                  key, field, value)
            return value
        if kind == 'asset-path' and (not replacement.startswith('/') or '..' in replacement.split('/')):
            raise ValueError('Canonical asset reference must be an absolute safe VFS path: ' + replacement)
        refs.append({'source': key, 'field': field, 'kind': kind,
            'original': value, 'generated': replacement,
            'resolution': 'pinned-identity' if replacement == value else 'canonical'})
        return replacement

    for index, (original, record, key) in enumerate(zip(records, generated, keys)):
        for field in ('__parent', 'cloneOrigin'):
            if field in record:
                record[field] = relation(key, field, record[field])
        generated[index] = record = resources(record, key)
        dispositions.append({'source': key, 'source_member': original['_member'],
            'source_line': original['_line'], 'class': original['class'],
            'source_name': original.get('name'), 'source_persistentId': original.get('persistentId'),
            'generated_name': record['name'], 'generated_persistentId': record['persistentId'],
            'disposition': 'canonical-scene-record', 'omitted': False,
            'position_serialized': 'position' in original,
            'collisionType_serialized': 'collisionType' in original,
            'collisionType': original.get('collisionType'),
            'identity_or_reference_changes': [k for k in sorted(set(original) | set(record))
                if k not in ('_member', '_line') and (k not in original or original[k] != record.get(k))]})

    # Exact case-matched SimGroup folders implement documented recursive loading.
    groups = {r['name']: r for r in generated if r['class'] == 'SimGroup'}
    def folder(record, seen=()):
        parent = record.get('__parent')
        if not parent:
            return 'levels/' + level + '/main'
        if parent in seen:
            block('CYCLIC_PARENT_REFERENCE', record['name'], '__parent', parent)
            return 'levels/' + level + '/main/__blocked__'
        if parent not in groups:
            block('PARENT_NOT_UNIQUE_SIMGROUP', record['name'], '__parent', parent)
            return 'levels/' + level + '/main/__blocked__'
        return folder(groups[parent], seen + (parent,)) + '/' + parent
    buckets = collections.defaultdict(list)
    for disposition, record in zip(dispositions, generated):
        path = folder(record) + '/items.level.json'
        buckets[path].append(record)
        disposition['output_file'] = path
        disposition['output_line'] = len(buckets[path])
    files = {path: b''.join(_bytes(r) for r in rows) for path, rows in sorted(buckets.items())}

    info = copy.deepcopy(source_info or {})
    if info.get('defaultSpawnPointName'):
        info['defaultSpawnPointName'] = relation('info.json', 'defaultSpawnPointName', info['defaultSpawnPointName'])
    for spawn in info.get('spawnPoints', []):
        if 'objectname' in spawn:
            spawn['objectname'] = relation('info.json', 'spawnPoints/objectname', spawn['objectname'])
    omitted = [d['source'] for d, r in zip(dispositions, records)
               if r['class'] in SPATIAL and 'position' not in r]
    statics = [r for r in records if r['class'] == 'TSStatic']
    collision = collections.Counter(r.get('collisionType', '<omitted>') for r in statics)
    for disposition in dispositions:
        disposition['blocker_codes'] = sorted({b['code'] for b in blockers if b['source'] == disposition['source']})
        if disposition['blocker_codes']:
            disposition['disposition'] = 'emitted-scene-record-with-explicit-blockers'
    report = {'schema': VERSION, 'status': 'Verified by static test only',
        'runtime_ready': False, 'runtime_launched': False, 'source_archive_sha256': archive_sha,
        'placement': {'translation_m': [0, 0, 0], 'yaw_degrees': 0, 'stage_scale': 1},
        'counts': {'source_records': len(records), 'generated_records': len(generated),
            'omitted_records': 0, 'classes': dict(sorted(collections.Counter(r['class'] for r in records).items())),
            'TSStatic_collisionType': dict(sorted(collision.items()))},
        'objects': dispositions, 'references': refs, 'ownership_ledger': ownership,
        'source_name_to_generated': {k: v[0] for k, v in sorted(by_name.items()) if len(v) == 1},
        'duplicate_source_names': {k: v for k, v in by_name.items() if len(v) > 1},
        'duplicate_source_ids': {k: v for k, v in by_id.items() if len(v) > 1},
        'source_omitted_positions': {'count': len(omitted), 'objects': omitted,
            'disposition': 'Omission preserved exactly; no origin inserted',
            'native_default_semantics': 'Unknown; installed Lua does not expose C++ JSON loader/class defaults'},
        'spawn_records': [{'source': d['source'], 'generated': r} for d, r in zip(dispositions, generated) if r['class'] == 'SpawnSphere'],
        'spawn_metadata': {'source': copy.deepcopy(source_info or {}), 'generated': info},
        'ai_routes': [{'source': d['source'], 'generated': r,
            'nodes_and_widths_preserved': records[i].get('nodes') == r.get('nodes')}
            for i, (d, r) in enumerate(zip(dispositions, generated)) if r['class'] == 'DecalRoad'],
        'dedicated_collision': [{'source': d['source'], 'generated': r,
            'source_shapeName': records[i]['shapeName'], 'collisionType_omission_preserved': 'collisionType' not in r}
            for i, (d, r) in enumerate(zip(dispositions, generated))
            if records[i].get('shapeName', '').lower().endswith('/collsision.dae')],
        'blockers': blockers,
        'evidence': {'hierarchy': 'https://documentation.beamng.com/modding/levels/level_formats/items/',
            'collision_fields': 'https://documentation.beamng.com/modding/levels/level_classes/tsstatic/',
            'installed_reserved_lookups': ['lua/ge/server/server.lua:194', 'lua/ge/spawn.lua:883',
                                          'lua/ge/extensions/core/forest.lua:9-16'],
            'defaults': 'Documentation recommends Collision Mesh but does not prove omitted field semantics in installed 0.40.5; omissions retained'}}
    return files, report
