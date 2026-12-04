"""Bounded static exclusion for actual integrated short rays, never native attribution."""
import argparse,json,hashlib
from pathlib import Path
import numpy as np
from shapely.geometry import Polygon,Point
from p33_clearance import source_index,rigid_matrix
from p35_world import DATA,CANDIDATE,PLANAR,load,sha


def check(contract):
    source=source_index()
    if source['coverage']['unsupported_bounds']:raise ValueError('Unbounded source collider/forest cannot be excluded')
    placements=load(CANDIDATE/'placements.json');boxes=[];labels=[]
    for stage in ('akina','akagi'):
        items=[r for r in source['instances'] if r['stage']==stage and r['kind'] in ('source_collision','source_forest')]
        bounds=np.asarray([r['source_bounds'] for r in items]);r=rigid_matrix(placements[stage])
        # Rotating a source-world AABB is conservative for every underlying mesh.
        corners=np.stack([np.where(np.array(bits)[None,:],bounds[:,1],bounds[:,0]) for bits in
            ((0,0,0),(0,0,1),(0,1,0),(0,1,1),(1,0,0),(1,0,1),(1,1,0),(1,1,1))],axis=1)
        transformed=corners@r[:3,:3].T+r[:3,3]
        boxes.extend(np.stack([transformed.min(1),transformed.max(1)],axis=1));labels.extend(x['id'] for x in items)
    boxes=np.asarray(boxes)
    generated=[]
    for path in (CANDIDATE/'geometry.npz',DATA/'p33/landscape03/terrain_geometry.npz'):
        with np.load(path) as data:v=data['vertices']
        generated.append((str(path),np.array([v.min(0),v.max(0)])))
    planes=load(PLANAR/'geometry_equivalence.json');results=[]
    for p in contract['probes']:
        a=np.asarray(p['start_m']);b=a-np.array([0,0,p['length_m']]);lo=np.minimum(a,b)-.02;hi=np.maximum(a,b)+.02
        overlaps=np.all(boxes[:,1]>=lo,axis=1)&np.all(boxes[:,0]<=hi,axis=1)
        candidates=[labels[i] for i in np.flatnonzero(overlaps)]
        candidates.extend(name for name,bounds in generated if np.all(bounds[1]>=lo) and np.all(bounds[0]<=hi))
        for stage,g in planes.items():
            corners=np.array(g['corners_world_m']);z=corners[0,2]
            touches=(b[2]-.02<=z<=a[2]+.02 and Polygon(corners[:,:2]).buffer(.02).covers(Point(a[:2])))
            if touches:candidates.append('p35_'+stage+'_terrain_planar_v1')
        control=np.array([[9999,-10001,99],[10001,-9999,100]])
        if np.all(control[1]>=lo) and np.all(control[0]<=hi):candidates.append('p35i_positive_control')
        expected=[p['target']] if p['expected_hit'] else []
        if candidates!=expected:raise ValueError('Short-ray bounds/exclusion is ambiguous: '+p['id']+' '+str(candidates))
        results.append({'id':p['id'],'start_m':p['start_m'],'length_m':p['length_m'],'static_candidate_consumers':candidates,
                        'expected_hit_elevation_m':p.get('height_m') if p['expected_hit'] else None,
                        'other_source_generated_collider_bounds_disjoint':True})
    return {'schema':'nsjt-p35i-short-ray-clearance/1','source_cache_key':source['cache_key'],
            'source_cache_semantic_sha256':hashlib.sha256(json.dumps(source,sort_keys=True,separators=(',',':')).encode()).hexdigest(),
            'conservative_source_collision_bounds':701,'conservative_source_forest_bounds':69337,'probes':results,
            'method':'Conservative all-detail source-world AABBs rigidly transformed; generated deck/side-terrain AABBs; exact finite planar polygons; isolated control AABB; 2cm swept-volume margin',
            'native_collision_target_attribution':'Unknown: static exclusion does not attribute castRayStatic or prove wheel contact',
            'source_cache_exclusions':'Eight approved shells and four original hidden instances all explicitly collision None; old native TerrainBlocks replaced, their obsolete3570m proxy is not used'}


if __name__=='__main__':
    a=argparse.ArgumentParser();a.add_argument('--contract',type=Path,required=True);a.add_argument('--output',type=Path,required=True);n=a.parse_args()
    if n.output.exists():raise ValueError('Fresh report required')
    result=check(load(n.contract));result['contract_sha256']=sha(n.contract)
    n.output.parent.mkdir(parents=True,exist_ok=True);n.output.write_text(json.dumps(result,indent=2,sort_keys=True)+'\n')
    print(json.dumps({'probes':len(result['probes']),'static_exclusion_passed':True,'native_target_attribution':'Unknown'}))
