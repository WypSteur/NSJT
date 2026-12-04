"""Generated-only top-geometry suitability filter on serialized terrain.

This supplements the original deterministic vegetation generator. It never
edits an original placement or shape. It is a finite top-vertex/edge screen,
not a blanket claim of canopy, alpha, wind or native rendering equivalence.
"""
from pathlib import Path
import argparse,copy,json,zipfile,hashlib
import numpy as np
from p40_context import BASE,BASE_SHA,load,save,sha,lines
from p40r_build import verified_files
from p40_environment import encoded
from p40_terrain import TerrainSampler
from p1_geometry import parse_dae

def top_samples(parsed):
    faces=[]
    for inst in parsed['instances']:
        matrix=np.array(inst['matrix'])
        for primitive in parsed['geometries'][inst['geometry_id']]['primitives']:
            t=np.asarray(primitive['triangles'],float).reshape(-1,3,3)
            if len(t):faces.append(t@matrix[:3,:3].T+matrix[:3,3])
    if not faces:raise ValueError('No source shape geometry for vegetation qualification')
    t=np.concatenate(faces);points=t.reshape(-1,3);height=np.ptp(points[:,2]);maximum=points[:,2].max();cutoff=maximum-max(height*.01,1e-6)
    samples=[points[points[:,2]>=cutoff]]
    for i,j in [(0,1),(1,2),(2,0)]:
        edge=t[:,[i,j]];take=(edge[:,:,2]>=cutoff).all(1)
        if take.any():samples.append(edge[take].mean(1))
    return np.unique(np.concatenate(samples),axis=0)

def qualify(reference,terrain,output,tolerance=.03):
    reference=Path(reference);terrain=Path(terrain);output=Path(output)
    if output.exists():raise ValueError('Fresh qualified environment required')
    if sha(BASE)!=BASE_SHA:raise ValueError('Accepted original world changed')
    m=load(reference/'manifest.json');pins=verified_files(reference,m);defs=load(reference/'generated_managedItemData.json');sampler=TerrainSampler(terrain)
    ledger=load(reference/'generated_placement_ledger.json');by_record={(r['type'],r['record_index']):r for r in ledger};kept=[];removed=[];files={}
    with zipfile.ZipFile(BASE)as z:
        samples={key:top_samples(parse_dae(z.read(d['shapeFile'].lstrip('/'))))for key,d in defs.items()}
        for key in sorted(defs):
            rows=lines((reference/'forest'/(key+'.forest4.json')).read_bytes());retained=[]
            for i,row in enumerate(rows,1):
                local=samples[key];world=local@np.asarray(row['rotationMatrix']).reshape(3,3)*row['scale']+row['pos'];s=sampler.sample(world[:,:2]);delta=s['z']-world[:,2];bad=s['valid']&(delta>tolerance)
                item=copy.deepcopy(by_record[(key,i)])
                if bad.any():
                    removed.append({'id':item['id'],'type':key,'previous_record_index':i,'position':row['pos'],'reason':'Actual source top geometry samples below actual generated terrain','maximum_top_burial_m':float(delta[bad].max()),'samples_world_xyz':world[bad].tolist(),'actual_terrain_z':s['z'][bad].tolist(),'shapeFile':defs[key]['shapeFile']});continue
                retained.append(row);item['previous_record_index']=i;item['record_index']=len(retained);kept.append(item)
            files['forest/'+key+'.forest4.json']=b''.join(encoded(r)for r in retained)
    for name in ['agricultural_parcels.geojson','catalog.json','config.json','generated_managedItemData.json','land_use_zones.geojson']:files[name]=(reference/name).read_bytes()
    files['generated_placement_ledger.json']=encoded(kept)
    output.mkdir(parents=True)
    for name,raw in files.items():p=output/name;p.parent.mkdir(parents=True,exist_ok=True);p.write_bytes(raw)
    report={'schema':'nsjt-p40r-generated-top-geometry-filter/1','reference_manifest_sha256':sha(reference/'manifest.json'),'terrain_sha256':sha(terrain/'regional_geometry.npz'),'code_sha256':sha(__file__),'original_placements_changed':0,'before':len(ledger),'after':len(kept),'rejected_generated_only':removed,'tolerance_m':tolerance,'sampling':'All actual highest1% local-Z source vertices plus highest-edge midpoints transformed by native instance matrix and scale','unknown':'Intersections below the top band, alpha/wind/nativeLOD appearance, full continuous canopy clearance','native_status':'Unknown'}
    save(output/'top_geometry_qualification.json',report)
    final=copy.deepcopy(m);final['schema']='nsjt-p40r-qualified-environment/1';final['generated_forest_count']=len(kept);final['report']['accepted_count']=len(kept);final['report']['top_geometry_rejected']=len(removed);final['provenance']['top_geometry_qualification']={'report_sha256':sha(output/'top_geometry_qualification.json'),'reference_manifest_sha256':sha(reference/'manifest.json'),'terrain_sha256':sha(terrain/'regional_geometry.npz')};files['top_geometry_qualification.json']=(output/'top_geometry_qualification.json').read_bytes();final['files']={n:{'sha256':hashlib.sha256(raw).hexdigest(),'bytes':len(raw)}for n,raw in sorted(files.items())};save(output/'manifest.json',final)
    if any(sha(p)!=pin for p,pin in pins.items()):raise ValueError('Upstream environment changed')
    return report

if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--reference',type=Path,required=True);p.add_argument('--terrain',type=Path,required=True);p.add_argument('--output',type=Path,required=True);a=p.parse_args();r=qualify(a.reference,a.terrain,a.output);print(json.dumps({k:r[k]for k in('before','after','original_placements_changed')}))
