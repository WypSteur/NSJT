"""Append a source-qualified Akagi region to the accepted single-world scene.

Pure compilation only. Translation of omitted native positions is explicitly a
proposed origin-default contract, never reported as native-verified behavior.
Old Akina scene payloads are retained verbatim by the build's append operation.
"""
from __future__ import annotations
import collections
import copy
import hashlib
import json
from pathlib import Path
import uuid
import zipfile

import p24_scene as prior
from p1_geometry import load_scene_records
from p22_stage_assembly import PILOTS, SPATIAL, sha

LEVEL = 'not_so_japan_toge'
BASE = 'levels/' + LEVEL + '/'
TRANSLATION = [4760.9279, 0, 0]
GLOBAL_CLASSES = {'LevelInfo', 'Forest', 'ScatterSky', 'TimeOfDay',
                  'CloudLayer', 'ForestWindEmitter', 'Precipitation'}
GLOBAL_WEATHER_AUDIO = {'Rain_Sound', 'thndr_rain'}


def translated(value, translation):
    if not isinstance(value, list) or len(value) != 3:
        raise ValueError('Expected three source coordinates')
    # Preserve untouched numeric values and types; do not round the shifted axis.
    return [v + t if t else copy.deepcopy(v) for v, t in zip(value, translation)]


def records_from_files(files):
    return [json.loads(line) for p, b in sorted(files.items())
            if p.endswith('/items.level.json') for line in b.splitlines() if line.strip()]


def compile_scene(asset_paths, symbols, accepted_files, *, source_archive,
                  translation=TRANSLATION, yaw_degrees=0, scale=1,
                  accepted_source_names=None):
    if yaw_degrees != 0 or scale != 1 or translation != TRANSLATION:
        raise ValueError('Only the explicit temporary translation/yaw0/scale1 is supported')
    if sha(source_archive) != PILOTS['akagi'][1]:
        raise ValueError('Immutable Akagi archive mismatch')
    with zipfile.ZipFile(source_archive) as z:
        source = load_scene_records(z)
        info = json.loads(z.read('levels/gameproject_akagi/info.json'))
    if len(source) != 1401 or sum(r['class']=='TSStatic' for r in source) != 1354:
        raise ValueError('Retained complete Akagi scope mismatch')
    # Reuse the accepted strict typed-reference compiler through its input seam.
    # Its temporary identities are all replaced below, not registered in output.
    temporary, report = prior.compile_scene(asset_paths, symbols, records=source,
                                            source_info=info)
    old = {r['name']:r for r in records_from_files(temporary)}
    accepted = records_from_files(accepted_files)
    owners = {r['name']:r for r in accepted}
    ownership, names, excluded = [], {}, set()
    accepted_source_names=dict(accepted_source_names or {})
    for original, row in zip(source, report['objects']):
        key = row['source']
        name = 'p25_akagi_' + hashlib.sha256(key.encode()).hexdigest()[:20]
        if original.get('name') == 'PlayerDropPoints':
            name = 'PlayerDropPoints'
            excluded.add(key)
        elif original['class'] in GLOBAL_CLASSES or original.get('name') in GLOBAL_WEATHER_AUDIO:
            excluded.add(key)
            target=accepted_source_names.get(original.get('name'))
            if target not in owners or owners[target]['class']!=original['class']:
                raise ValueError('Explicit same-class accepted global owner required: '+str(original.get('name')))
            name=target
        names[row['generated_name']] = name
        if key in excluded:
            ownership.append({'source':key, 'source_class':original['class'],
                'source_name':original.get('name'), 'original':prior._payload(original),
                'disposition':'Source metadata retained; project-owned world owner reused',
                'active_source_duplicate':False,
                'native_behavior_equivalence':'Unknown; dry world policy retains accepted Akina environment',
                'generated_owner':name,
                'source_fields_equal_to_accepted_owner':{k:v for k,v in prior._payload(original).items()
                    if k not in ('name','persistentId','__parent')} == {k:v for k,v in owners[name].items()
                    if k not in ('name','persistentId','__parent')},
                'source_behavior_preservation':'Documented world-policy substitution, not source-equivalent environment claim'})
    generated, objects, omissions = [], [], []
    for original, row in zip(source, report['objects']):
        key = row['source']; before = old[row['generated_name']]
        record = copy.deepcopy(before)
        record['name'] = names[before['name']]
        record['persistentId'] = str(uuid.uuid5(uuid.NAMESPACE_URL, 'nsjt/p25/2501/'+LEVEL+'/akagi/'+key))
        for field in ('__parent','cloneOrigin'):
            if field in record:
                record[field] = names.get(record[field],record[field])
        if original.get('name') == 'MissionGroup':
            record['__parent'] = 'MissionGroup'
        if key not in excluded:
            if original['class'] in SPATIAL:
                if 'position' in original:
                    record['position'] = translated(original['position'], translation)
                else:
                    record['position'] = copy.deepcopy(translation)
                    omissions.append(key)
            if original['class'] == 'DecalRoad':
                record['nodes'] = [translated(n[:3],translation)+copy.deepcopy(n[3:])
                                   for n in original['nodes']]
            generated.append(record)
        item = copy.deepcopy(row)
        item.update(generated_name=record['name'],generated_persistentId=record['persistentId'],
                    generated=record if key not in excluded else None,
                    omitted=False, active_record=key not in excluded,
                    disposition='Canonically imported' if key not in excluded else 'Replaced by documented project-owned world owner; exact source metadata retained',
                    proposed_omitted_origin_translation=key in omissions)
        item.pop('output_file',None); item.pop('output_line',None)
        objects.append(item)
    all_rows = accepted + generated
    counts = collections.Counter(r['name'] for r in all_rows)
    if any(n!=1 for n in counts.values()):
        raise ValueError('Combined scene name collision')
    ids = [r['persistentId'] for r in all_rows if r.get('persistentId')]
    if len(ids)!=len(set(ids)):
        raise ValueError('Combined persistent ID collision')
    groups = {r['name']:r for r in all_rows if r['class']=='SimGroup'}
    def folder(record, seen=()):
        parent = record.get('__parent')
        if not parent:return BASE+'main'
        if parent in seen or parent not in groups:
            raise ValueError('Invalid combined hierarchy parent: '+str(parent))
        return folder(groups[parent],seen+(parent,))+'/'+parent
    buckets = collections.defaultdict(list)
    for row in objects:
        r=row['generated']
        if r is None:continue
        path=folder(r)+'/items.level.json'
        buckets[path].append(r)
        row.update(output_file=path, output_line=len(buckets[path]))
    files={p:b''.join(prior._bytes(r) for r in rows) for p,rows in sorted(buckets.items())}
    blockers=[b for b in report['blockers'] if b.get('source') not in excluded]
    spawn_info=copy.deepcopy(report['spawn_metadata']['generated'])
    spawn_info['defaultSpawnPointName']=names[spawn_info['defaultSpawnPointName']]
    for spawn in spawn_info.get('spawnPoints',[]):
        spawn['objectname']=names[spawn['objectname']]
    references=[]
    for edge in report['references']:
        if edge.get('source') in excluded:continue
        e=copy.deepcopy(edge)
        if e.get('kind')=='scene-object':e['targets']=[names.get(v,v) for v in e['targets']]
        references.append(e)
    return files, {'schema':'nsjt-p25-scene-1','status':'Static engineering assembly; native acceptance pending',
        'placement':{'translation_m':translation,'yaw_degrees':0,'scale':1,'artistic_layout':False},
        'source_count':len(source),'source_TSStatic':1354,'active_akagi_records':len(generated),
        'combined_active_records':len(all_rows),'objects':objects,'references':references,
        'world_ownership':ownership,'blockers':blockers,
        'source_name_to_generated':{r.get('name'):names[d['generated_name']] for r,d in zip(source,report['objects']) if r.get('name')},
        'spawn_info':spawn_info,'source_info':info,
        'omitted_position_contract':{'count':len(omissions),'source_keys':omissions,
            'status':'Proposed native origin default; NOT verified for installed 0.40.5',
            'mandatory_native_assertion':'Dedicated omitted-position TSStatic witness must read position 0,0,0 before translated-stage acceptance'},
        'collision_counts':dict(collections.Counter(r.get('collisionType','<omitted>') for r in source if r['class']=='TSStatic'))}


def default_position_witness(scene_report):
    """One disclosed test-only nonrendering/noncolliding default-contract witness."""
    keys=set(scene_report['omitted_position_contract']['source_keys'])
    row=next(r for r in scene_report['objects'] if r['source'] in keys and r['class']=='TSStatic'
             and r['generated'].get('collisionType')=='None')
    record=copy.deepcopy(row['generated'])
    record.pop('position')
    record.update(name='p25_omitted_position_witness',
                  persistentId=str(uuid.uuid5(uuid.NAMESPACE_URL,'nsjt/p25/omitted-position-witness')),
                  isRenderEnabled=False,collisionType='None')
    return record, {'source':row['source'],'generated_name':record['name'],
        'test_only':True,'source_asset_unchanged':True,
        'counterpart':row['generated_name'], 'expected_counterpart_position':TRANSLATION,
        'diagnostic_instance_changes':['name','persistentId','isRenderEnabled'],
        'position':'Source omission preserved; no position serialized',
        'acceptance':'Native getPosition must return 0,0,0; otherwise stop without stage acceptance'}
