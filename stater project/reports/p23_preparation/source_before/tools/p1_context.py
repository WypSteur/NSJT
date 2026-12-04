"""Read-only forest-transform and documented version-9 terrain inspection."""
import hashlib
import itertools
import json
import struct
import numpy as np
from p1_geometry import apply_transform, scene_transform


def forest_transform(record):
    scale=record.get('scale',1)
    if np.isscalar(scale):scale=[scale]*3
    if 'pos' not in record:raise ValueError('forest placement has no pos')
    return scene_transform({'position':record['pos'],'rotationMatrix':record.get('rotationMatrix',np.eye(3).ravel()),'scale':scale})


def box_corners(box):
    return np.array(list(itertools.product(*zip(box['min_xyz'],box['max_xyz']))),float)


def summarize_forests(archive,meshes):
    names={n.lower():n for n in archive.namelist()}
    boxes={m['member']:m['local_instantiated_bounds'] for m in meshes}
    definitions={}
    for name in archive.namelist():
        if name.endswith('managedItemData.json'):
            for key,value in json.loads(archive.read(name)).items():
                if isinstance(value,dict):definitions[key]=value
    files=[];total=0;all_min=[];all_max=[];problems=[]
    for name in sorted(n for n in archive.namelist() if n.endswith('.forest4.json')):
        payload=archive.read(name)
        positions=[];scales=[];dets=[];errors=[];lo=[];hi=[];count=0
        for line,text in enumerate(payload.decode('utf-8-sig').splitlines(),1):
            if not text.strip():continue
            record=json.loads(text);count+=1
            try:
                matrix=forest_transform(record)
                position=np.asarray(record['pos'],float)
                positions.append(position);scales.append(np.linalg.norm(matrix[:3,:3],axis=0))
                rotation=np.asarray(record.get('rotationMatrix',np.eye(3).ravel()),float).reshape(3,3)
                dets.append(float(np.linalg.det(rotation)))
                errors.append(float(np.max(np.abs(rotation.T@rotation-np.eye(3)))))
                shape=definitions.get(record['type'],{}).get('shapeFile','').lstrip('/').lower()
                member=names.get(shape);box=boxes.get(member)
                if box is None:raise ValueError('forest shape bounds unresolved')
                corners=apply_transform(box_corners(box),matrix)
                lo.append(corners.min(axis=0));hi.append(corners.max(axis=0))
            except (ValueError,KeyError) as exc:
                problems.append({'member':name,'line':line,'error':str(exc)})
        total+=count
        if lo:all_min.append(np.min(lo,axis=0));all_max.append(np.max(hi,axis=0))
        files.append({'member':name,'sha256':hashlib.sha256(payload).hexdigest(),'placement_count':count,
            'position_bounds':{'min_xyz':np.min(positions,axis=0).tolist(),'max_xyz':np.max(positions,axis=0).tolist()} if positions else None,
            'scale_component_min':np.min(scales,axis=0).tolist() if scales else None,
            'scale_component_max':np.max(scales,axis=0).tolist() if scales else None,
            'rotation_determinant_range':[min(dets),max(dets)] if dets else None,
            'maximum_rotation_orthogonality_error':max(errors) if errors else None,
            'conservative_transformed_shape_aabb':{'min_xyz':np.min(lo,axis=0).tolist(),'max_xyz':np.max(hi,axis=0).tolist()} if lo else None})
    return {'status':'Observed','placement_count':total,'files':files,'problems':problems,
        'conservative_source_scene_bounds':{'min_xyz':np.min(all_min,axis=0).tolist(),'max_xyz':np.max(all_max,axis=0).tolist()} if all_min else None,
        'method':'Every serialized pos/rotationMatrix/scalar scale evaluated using row-major T@R@S; transformed eight-corner local DAE AABBs bound each instance conservatively. No forest geometry/placement exported.',
        'limitations':['AABB-corner bounds may exceed actual rotated foliage extents','Forest matrix/import behavior remains unverified in installed engine','Moving Forest scene object alone does not transform placements']}


def terrain_payload_summary(payload):
    if len(payload)<9:raise ValueError('truncated terrain header')
    version=payload[0];size=struct.unpack_from('<I',payload,1)[0]
    if version!=9:raise ValueError('only documented version-9 array layout supported')
    count=size*size
    if not 1<=size<=8192 or len(payload)<5+3*count+4:raise ValueError('invalid terrain grid/truncated arrays')
    heights=np.frombuffer(payload,dtype='<u2',count=count,offset=5)
    layers=np.frombuffer(payload,dtype='u1',count=count,offset=5+2*count)
    values,counts=np.unique(layers,return_counts=True)
    return {'version':version,'size':size,'height_sample_count':count,
        'stored_height_u16_min':int(heights.min()),'stored_height_u16_max':int(heights.max()),
        'layer_histogram':{str(int(v)):int(c) for v,c in zip(values,counts)},
        'material_count':struct.unpack_from('<I',payload,5+3*count)[0],
        'sha256':hashlib.sha256(payload).hexdigest(),
        'method':'Documented .ter v9 little-endian u8 version/u32 size/u16 heights/u8 layers/u32 material count; material-name strings not decoded'}


def inspect_terrain(archive,records):
    result=[]
    names={n.lower():n for n in archive.namelist()}
    for obj in records:
        if obj.get('class')!='TerrainBlock':continue
        member=names.get(obj.get('terrainFile','').lstrip('/').lower())
        if member is None:
            result.append({'status':'Unknown','reason':'terrain member unresolved'});continue
        summary=terrain_payload_summary(archive.read(member))
        maximum=obj.get('maxHeight')
        summary.update(status='Observed',member=member,scene_member=obj['_member'],scene_line=obj['_line'],
            raw_position=obj.get('position'),raw_rotationMatrix=obj.get('rotationMatrix'),
            squareSize=obj.get('squareSize'),maxHeight=maximum,
            nominal_horizontal_footprint_m=summary['size']*obj['squareSize'] if 'squareSize' in obj else None,
            documented_local_height_range_m=[summary['stored_height_u16_min']*maximum/65536,
                summary['stored_height_u16_max']*maximum/65536] if maximum is not None else None,
            interpretation='Stored heights are constant; under documented serialized maxHeight conversion these are a plane, not the mountainous road elevation profile. Installed engine handling of maxHeight=0 is unverified.')
        result.append(summary)
    return result
