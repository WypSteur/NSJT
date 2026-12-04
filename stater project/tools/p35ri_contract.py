"""Source-derived corrected integrated precheck contract; no game operations."""
import copy
import json
from pathlib import Path
import zipfile
import numpy as np

import p35_world as w
import p35r_verify as independent
import p35ri_collect as protocol

SCENE=w.DATA/'p35r/scene02'
OLD=w.DATA/'p35i/release01'
FIXTURE=w.DATA/'p35r/forest05'


def make(package,manifest_path):
    m=w.load(manifest_path)
    if w.sha(package)!=m['package_sha256']:raise ValueError('Packaged contract input changed')
    placements=w.load(SCENE/'manifest.json')['stage_placements']
    source_expected={r['id']:r for r in w.load(SCENE/'source_native_expectations.json')}
    ledger=w.load(SCENE/'source_disposition.json');source_refs={r['generated_name']:r for r in ledger}
    sources={}
    for stage,label in w.SOURCES.items():
        with zipfile.ZipFile(w.SOURCE/(label+'.zip')) as z:
            sources[stage]={r['_member']+':'+str(r['_line']):r for r in w.load_scene_records(z)}
    defaults=w.defaults();planes=w.load(SCENE/'planes.json')
    plane_stage={r['corrected_scene']['name']:s for s,r in planes.items()}
    with zipfile.ZipFile(package) as z:
        rows=[r for n in z.namelist() if n.endswith('/items.level.json') for r in w.lines(z.read(n))]
        defs=json.loads(z.read(w.BASE+'art/forest/managedItemData.json'))
    c=copy.deepcopy(w.load(OLD/'runtime_contract.json'))
    c['schema']=protocol.SCHEMA
    c['source_package_sha256']=m['package_sha256'];c['source_package_manifest_sha256']=w.sha(manifest_path)
    c['source_scene_expectations_sha256']=w.sha(SCENE/'source_native_expectations.json')
    c['objects']=[]
    for row in rows:
        if row['class'] not in w.SPATIAL:continue
        item={'id':row['name'],'class':row['class']}
        for key in ('position','rotationMatrix','scale','shapeName','collisionType'):
            if key in row:item[key]=row[key]
        if row['name'] in source_expected:
            exp=source_expected[row['name']];item['position']=exp['position']
            if 'rotationMatrix' in item:
                ref=source_refs[row['name']];stage=ref['stage'];src=sources[stage][ref['source']]
                original=src.get('rotationMatrix',defaults.get(src['class'],{}).get('rotationMatrix'))
                if original is None:raise ValueError('Unwitnessed original source orientation')
                item['basis_reference']={'kind':'source_scene','source_rotationMatrix':original,
                    'stage_yaw_degrees':placements[stage]['yaw_degrees'],'source_ref':stage+':'+ref['source'],
                    'source_archive_sha256':w.SOURCE_PINS[stage]}
                item['expected_columns']=independent.source_columns(original,placements[stage])
        elif row['name'] in plane_stage:
            stage=plane_stage[row['name']];original=[1,0,0,0,1,0,0,0,1]
            item['basis_reference']={'kind':'generated_plane','source_rotationMatrix':original,
                'stage_yaw_degrees':placements[stage]['yaw_degrees'],
                'source_ref':'project:approved_source_plane:'+stage+';original basis already baked into DAE'}
            item['expected_columns']=independent.source_columns(original,placements[stage])
        elif 'rotationMatrix' in item:
            raise ValueError('Unqualified generated matrix consumer: '+row['name'])
        c['objects'].append(item)
    c['objects'].sort(key=lambda r:r['id'])
    c['probes']=w.load(SCENE/'planar_probes.json')
    c['views']=[]
    for stage,result in sorted(planes.items()):
        corners=np.array(result['corners_world_m']);center=corners.mean(0);edge=(corners[0]+corners[1])/2
        c['views'].extend([{'id':stage+'_whole','stage':stage,'position_m':(center+[0,0,4000]).tolist(),
            'forward':[0,0,-1],'min_fov_deg':55,'max_fov_deg':100,'stable_readback_frames':3},
            {'id':stage+'_edge','stage':stage,'position_m':(edge+[0,0,120]).tolist(),
             'forward':[0,0,-1],'min_fov_deg':40,'max_fov_deg':100,'stable_readback_frames':3}])
    # Generated corridor coordinates are already in world space; no stage yaw again.
    c['checkpoints'][0]['position_m']=source_expected['p24_akina_27288423006793eedb93']['position']
    c['checkpoints'][-1]['position_m']=source_expected['p25_akagi_7967e8d65a0952e3a4c2']['position']
    c['forest_witnesses']=[]
    witness=w.load(FIXTURE/'manifest.json')
    for e in witness['witnesses']:
        stage=e['stage'];source=e['source'];p=placements[stage];type_id=e['canonical_type']
        c['forest_witnesses'].append({'id':e['id'],'canonical_type':type_id,
            'position_m':independent.source_point(source['pos'],p),'scale':source['scale'],
            'shapeFile':defs[type_id]['shapeFile'],
            'expected_columns':independent.source_columns(source['rotationMatrix'],p),
            'source_rotationMatrix':source['rotationMatrix'],'stage_yaw_degrees':p['yaw_degrees'],
            'source_ref':stage+':'+e['source_member']+':'+str(e['source_line']),
            'source_row_sha256':e['source_row_sha256'],'ctxid':source.get('ctxid')})
    c['forest_native_receipt_sha256']=m['measured_forest_contract_sha256']
    c['limits']=['Distance-only rays do not establish collision object/material attribution or wheel contact',
        'Static enumeration accounts for every forest row; six native item bases sample the verified dialect',
        'Human source preservation, tire support and full crossing remain separate acceptance',
        'Finite source-terrain planes remain experimental; exact numerical friction and terrain APIs Unknown']
    protocol.validate_contract(c)
    return c
