"""Offline artifact verification and immutable incremental index; no game APIs."""
from pathlib import Path
import argparse,hashlib,json
import numpy as np
from p30_contracts import fingerprint

ROOT=Path(__file__).resolve().parents[1]
load=lambda p:json.loads(Path(p).read_text(encoding='utf-8-sig'))
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()


def dependency_keys(inputs,config,placement,xy_id):
    library=fingerprint({'accepted_P31S':inputs['accepted_package']})
    geo=fingerprint({'raster':inputs['DEM'],'landuse':inputs['landuse'],'route':inputs['route']})
    stage=fingerprint({'library':library,'placement':placement})
    xy=fingerprint({'geo':geo,'ports':inputs['ports'],'xy':xy_id,'algorithm':inputs['xy_algorithm']})
    vertical=fingerprint({'xy':xy,'relief':config['relief'],'algorithm':inputs['z_algorithm']})
    deck=fingerprint({'vertical':vertical,'stage':stage,'profile':config['surface']})
    terrain=fingerprint({'deck':deck,'geo':geo,'terrain':config['terrain']})
    return {'accepted_library':library,'geodata':geo,'stage_scene':stage,'xy':xy,'vertical':vertical,'deck':deck,'terrain':terrain}


def topology(vertices,triangles):
    v=np.asarray(vertices);t=np.asarray(triangles,int)
    if not np.isfinite(v).all() or t.min()<0 or t.max()>=len(v):raise ValueError('Invalid exported mesh indexing')
    edges=np.sort(np.concatenate([t[:,[0,1]],t[:,[1,2]],t[:,[2,0]]]),axis=1)
    _,counts=np.unique(edges,axis=0,return_counts=True)
    if not np.all(counts==2):raise ValueError('Road deck is not closed')
    area=np.linalg.norm(np.cross(v[t[:,1]]-v[t[:,0]],v[t[:,2]]-v[t[:,0]]),axis=1)
    if area.min()<=1e-10:raise ValueError('Degenerate deck face')
    return {'vertices':len(v),'triangles':len(t),'all_edges_valence2':True,'minimum_double_area_m2':float(area.min())}


def float32_stress(vertices,triangles,origin):
    """Conditional importer-precision stress, not a claim about native storage."""
    v=(np.asarray(vertices)-origin).astype(np.float32).astype(float);t=np.asarray(triangles,int)
    area=np.linalg.norm(np.cross(v[t[:,1]]-v[t[:,0]],v[t[:,2]]-v[t[:,0]]),axis=1)
    return {'conditional_precision':'float32 local DAE positions',
            'collapsed_triangles':int(np.count_nonzero(area==0)),
            'minimum_double_area_m2':float(area.min()),'passed':bool(np.all(area>0)),
            'native_vertex_precision':'Unknown'}


def verify(directory,index_path=None):
    directory=Path(directory);m=load(directory/'manifest.json');checks=[]
    for p,digest in m['inputs'].items():
        if sha(p)!=digest:raise ValueError('Frozen build input changed: '+p)
    for row in m['candidates']:
        folder=directory/row['id'];c=load(folder/'candidate.json')
        if c['id']!=row['id'] or c['runtime_ready'] or c['accepted_world_modified']:raise ValueError('Candidate scope mismatch')
        frame=c['frames'];station=np.asarray([f['distance_m'] for f in frame]);p=np.asarray([f['position'] for f in frame])
        if not np.all(np.diff(station)>0) or not np.isfinite(p).all():raise ValueError('Invalid frame chainage')
        if row['planning_geometry_passed']!=bool(c['xy']['passed'] and c['vertical']['passed'] and c['surface']['passed']):raise ValueError('Hard failures suppressed')
        if row['geometry_materialized']:
            if sha(folder/'road.dae')!=row['dae_sha256'] or sha(folder/'geometry.npz')!=row['geometry_sha256']:raise ValueError('Generated asset changed')
            with np.load(folder/'geometry.npz') as data:mesh=topology(data['vertices'],data['triangles'])
        else:mesh={'materialized':False}
        checks.append({'id':row['id'],'topology':mesh,'planning_geometry_passed':row['planning_geometry_passed']})
    pins={str(p.relative_to(directory)):sha(p) for p in sorted(directory.rglob('*')) if p.is_file()}
    code={str(p.relative_to(ROOT)):sha(p) for p in [ROOT/'tools/p33_alignment.py',ROOT/'tools/p33_vertical.py',ROOT/'tools/p33_geometry.py',ROOT/'tools/p33_pipeline.py']}
    result={'schema':'nsjt-p33-static-index-1','directory':str(directory),'files':pins,'code':code,'inputs':m['inputs'],'checks':checks,'runtime_ready':False}
    if index_path:
        target=Path(index_path)
        b=(json.dumps(result,sort_keys=True,indent=2)+'\n').encode()
        if target.exists():
            if target.read_bytes()!=b:raise ValueError('Changed inputs/code/output require fresh incremental index')
        else:target.parent.mkdir(parents=True,exist_ok=True);target.write_bytes(b)
    return result


if __name__=='__main__':
    ap=argparse.ArgumentParser(description=__doc__);ap.add_argument('--directory',type=Path,required=True);ap.add_argument('--index',type=Path)
    a=ap.parse_args();r=verify(a.directory,a.index);print(json.dumps({'candidates':len(r['checks']),'files':len(r['files']),'status':'Verified retained static outputs; native readiness false'}))
