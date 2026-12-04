"""Verify successor overlay composition without suppressing geometric blockers.

No package staging or native start. A serialized engineering overlay can pass
preservation while still failing source-joint, visibility or clearance gates.
"""
from pathlib import Path
import argparse,json,zipfile
from collections import Counter
import numpy as np
import shapely
from shapely.geometry import shape,Point
import xml.etree.ElementTree as ET
from p40_context import ROOT,DATA,BASE,BASE_SHA,load,sha,save,lines
from p40r_build import OLD_FOUNDATION
from p40_build import PREFIX
from p22_registry import CanonicalRegistry
from p40_terrain import boundary_edges

FOLDER=PREFIX+'main/MissionGroup/P33GeneratedCorridors/items.level.json'
ALLOWED={FOLDER,PREFIX+'main/MissionGroup/items.level.json',PREFIX+'art/forest/managedItemData.json'}

def preservation_policy(overrides):
    if set(overrides)-ALLOWED:raise ValueError('Protected inherited override: '+str(sorted(set(overrides)-ALLOWED)))

def readiness(terrain,topology,visibility=None,clearance=None,boundary=None):
    issues=[]
    if terrain['sampled_error_gate']!='Passed':issues.append('Actual triangle interpolation error screen remains Blocked')
    if terrain.get('unresolved_multisurface_seed_conflicts',0):issues.append('Road/source multivalue transition constraints require accepted 3D geometry')
    if topology['road_lane_overlap_area_m2']>1e-5:issues.append('Generated terrain enters protected road lane')
    if topology['interior_open_edges']:issues.append('Generated terrain has unintended open interior edges')
    if not topology.get('finite',False) or not topology.get('positive_winding',False) or topology.get('area_residual_m2',float('inf'))>1e-3:issues.append('Finite oriented regional terrain coverage gate incomplete')
    for label,review in [('Source-boundary continuity and 3D transition qualification',boundary),('Actual driver-view coverage or finite boundary exposure',visibility),('Attributed original scenery/Forest and generated vegetation clearance',clearance)]:
        if review is None or review.get('gate')!='Passed':issues.append(label+' incomplete')
        elif not topology.get('terrain_sha256')or review.get('terrain_sha256')!=topology['terrain_sha256']:issues.append(label+' review is not bound to actual terrain hash')
    return issues

def terrain_topology(terrain):
    terrain=Path(terrain);a=np.load(terrain/'regional_geometry.npz');v,t=a['vertices'],a['triangles'];domain=shape(load(terrain/'domain.geojson'))
    candidate=load(DATA/'p33/engineering03/haruna_akagi_3_7500_3301/candidate.json');cross=np.asarray([f['cross_section']for f in candidate['frames']]);lane=shapely.Polygon(np.r_[cross[:,0,:2],cross[::-1,-1,:2]])
    polys=shapely.polygons(v[t,:2]);signed=np.cross(v[t[:,1]]-v[t[:,0]],v[t[:,2]]-v[t[:,0]])
    edges=boundary_edges(v,t);mids=v[edges,:2].mean(1);openmask=shapely.distance(shapely.points(mids),domain.boundary)>1e-5
    overlaps=shapely.intersection(polys,lane)
    return {'terrain_sha256':sha(terrain/'regional_geometry.npz'),'vertices':len(v),'triangles':len(t),
        'finite':bool(np.isfinite(v).all()),'positive_winding':bool((signed[:,2]>0).all()),
        'mesh_area_m2':float(shapely.area(polys).sum()),'domain_area_m2':domain.area,
        'area_residual_m2':float(abs(shapely.area(polys).sum()-domain.area)),
        'road_lane_overlap_area_m2':float(shapely.area(overlaps).sum()),
        'boundary_edges':len(edges),'interior_open_edges':int(openmask.sum()),
        'scope':'Actual NPZ triangle geometry; serialized DAE roundtrip verified separately; XY source projection is not a solid mountain'}

def verify(overlay,terrain,visibility=None,clearance=None,boundary=None):
    overlay=Path(overlay);terrain=Path(terrain);m=load(overlay/'manifest.json');checks=[]
    def require(label,condition):
        checks.append({'check':label,'passed':bool(condition)})
        if not condition:raise ValueError(label)
    require('Frozen functional world exact hash',sha(BASE)==BASE_SHA==m['baseline_sha256'])
    for r in load(ROOT/'reports/p33_verification03/baseline_integrity.local.json')['checks']:
        require('Retained source/accepted hash '+r['path'],sha(r['path'])==r['expected_sha256'])
    for p,pin in m['inputs'].items():require('Pinned overlay input '+p,sha(p)==pin)
    files={p.relative_to(overlay/'overlay').as_posix():p for p in (overlay/'overlay').rglob('*')if p.is_file()}
    require('Exact overlay file manifest',set(files)==set(m['files']))
    for n,pin in m['files'].items():require('Emitted member hash '+n,sha(files[n])==pin)
    old=load(BASE.parent/'registry.json');new=load(overlay/'registry.json');CanonicalRegistry.load(overlay/'registry.json').validate()
    after={r['canonical_id']:r for r in new['resources']};before={r['canonical_id']:r for r in old['resources']}
    require('Every accepted canonical resource unchanged',all(after.get(r['canonical_id'])==r for r in old['resources']))
    new_sources={s['source_id']:s for s in new['sources']}
    require('Every accepted source alias unchanged',all(new_sources.get(s['source_id'])==s for s in old['sources']))
    with zipfile.ZipFile(BASE)as z:
        names=set(z.namelist());preservation_policy(names&set(files));effective=names|set(files)
        def read(n):return files[n].read_bytes()if n in files else z.read(n)
        # Retained registry paths may be absent from the accepted package:
        # some are historical terrain metadata, others have bundled providers.
        # Preserve these records; absence of a catalog path is not by itself
        # absence of an active Material. New resources/dependencies stay strict.
        inherited_nonruntime=[r['canonical_id']for r in old['resources']if PREFIX+r['output_path']not in effective]
        for r in new['resources']:
            if r['canonical_id']in before:continue
            require('New canonical typed output exists '+r['canonical_id'],PREFIX+r['output_path']in effective)
            for role,cid in r.get('dependencies',{}).items():require('New typed dependency runtime provider '+r['canonical_id']+'/'+role,cid in after and PREFIX+after[cid]['output_path']in effective)
        old_rows=[r for n in sorted(names)if n.endswith('/items.level.json')for r in lines(z.read(n))]
        rows=[r for n in sorted(effective)if n.endswith('/items.level.json')for r in lines(read(n))]
        by_name={r['name']:r for r in rows if r.get('name')};old_kept=[r for r in old_rows if r.get('shapeName')!=OLD_FOUNDATION]
        require('Exactly one obsolete generated foundation removed',sum(r.get('shapeName')==OLD_FOUNDATION for r in old_rows)==1 and not any(r.get('shapeName')==OLD_FOUNDATION for r in rows))
        require('All protected original and road scene rows identical',all(by_name.get(r.get('name'))==r for r in old_kept if r.get('name')))
        require('No accepted shape/material/media/Forest payload overridden',not any(n in files for n in names if n.endswith(('.dae','.dds','.png','.ter','.lua','.forest4.json','.materials.json'))))
        require('Original generated foundation resource retained inactive',OLD_FOUNDATION.lstrip('/')in effective)
        counts=Counter(r.get('class')for r in rows);scene_names=[r['name']for r in rows if r.get('name')];ids=[r['persistentId']for r in rows if r.get('persistentId')]
        require('Unique scene names',len(scene_names)==len(set(scene_names)));require('Unique persistent IDs',len(ids)==len(set(ids)))
        require('One Forest / LevelInfo / authored level',counts['Forest']==counts['LevelInfo']==1 and {n.split('/')[1]for n in effective if n.startswith('levels/')}=={'not_so_japan_toge'})
        require('No TerrainBlock added; Option B remains inherited',counts['TerrainBlock']==0)
        for n in sorted(effective):
            if not n.endswith('/items.level.json'):continue
            for r in lines(read(n)):
                if r.get('class')=='SimGroup':require('Group child file '+r['name'],n.rsplit('/',1)[0]+'/'+r['name']+'/items.level.json'in effective)
                if r.get('shapeName'):require('Scene shape closure '+r['name'],r['shapeName'].lstrip('/')in effective)
        manager=PREFIX+'art/forest/managedItemData.json';old_defs=json.loads(z.read(manager));defs=json.loads(read(manager))
        require('All35original Forest definitions identical',len(old_defs)==35 and all(defs.get(k)==v for k,v in old_defs.items()))
        require('Six separate generated Forest aliases',len(defs)==41)
        for name,d in defs.items():require('Forest canonical shape closure '+name,d['shapeFile'].lstrip('/')in effective)
        original=generated=0
        for n in sorted(effective):
            if not n.endswith('.forest4.json'):continue
            rr=lines(read(n))
            if n in names:require('Original Forest file byte-identical '+n,n not in files);original+=len(rr)
            else:generated+=len(rr)
            require('Forest placement types resolve '+n,all(r['type']in defs for r in rr))
            if n not in names:require('Generated Forest filename equals exact type '+n,all(Path(n).name==r['type']+'.forest4.json'for r in rr))
        require('69337 original placements individually retained',original==69337)
        require('Generated placement count matches compiler',generated==m['generated_forest_placements'])
        mats={}
        for n in sorted(effective):
            if n.endswith('.materials.json'):
                for k,d in json.loads(read(n)).items():
                    require('Material identity unique '+k,k not in mats);mats[k]=d
                    if n in files:require('New canonical Material name/mapTo exact '+k,d.get('name')==k==d.get('mapTo'))
        targets=[d['mapTo']for d in mats.values()if d.get('class')=='Material'and d.get('mapTo')]
        require('Active Material mapTo targets unique',len(targets)==len(set(targets)))
        ns='{http://www.collada.org/2005/11/COLLADASchema}'
        for n in sorted(files):
            if not n.endswith('.dae'):continue
            raw=read(n);root=ET.fromstring(raw);require('Default COLLADA namespace '+n,b'<COLLADA xmlns='in raw and b'ns0:'not in raw)
            materials={e.get('id'):e.get('name')for e in root.findall(ns+'library_materials/'+ns+'material')};instances={e.get('symbol'):e.get('target','').removeprefix('#')for e in root.iter(ns+'instance_material')}
            require('Actual material binding closure '+n,all(instances.get(p.get('material'))in materials and materials[instances[p.get('material')]]in mats for p in root.iter(ns+'triangles')))
        for n in files:
            if not n.endswith('.materials.json'):continue
            for d in json.loads(read(n)).values():
                for stage in d.get('Stages',[]):
                    for key,value in stage.items():
                        if key.endswith('Map')and isinstance(value,str)and value.startswith('/levels/'):
                            require('Cooked texture closure '+value,value.lstrip('/')in effective or value.lstrip('/').replace('.png','.dds')in effective)
        require('No original stage ZIP embedded or required',not any(n.lower().endswith('.zip')for n in effective) and all('levels/st_'not in read(n).decode('utf-8',errors='ignore')for n in files if n.endswith(('.json','.dae','.lua'))))
    top=terrain_topology(terrain);issues=readiness(load(terrain/'manifest.json'),top,visibility,clearance,boundary)
    return {'schema':'nsjt-p40r-engineering-verification/1','engineering_preservation':'Passed','checks':checks,'topology':top,
        'overlay_sha256':sha(overlay/'manifest.json'),'terrain_sha256':sha(terrain/'regional_geometry.npz'),
        'overlay_files':len(files),'overlay_bytes':sum(p.stat().st_size for p in files.values()),
        'original_forest_placements':original,'generated_forest_placements':generated,
        'inherited_catalog_paths_absent_from_frozen_base':inherited_nonruntime,
        'runtime_readiness':'Blocked'if issues else'Eligible for separately authorized proposal','mandatory_blockers':issues,
        'integrated_zip_created':False,'staging_authorized':False,'launch_authorized':False}

if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--overlay',type=Path,required=True);p.add_argument('--terrain',type=Path,required=True);p.add_argument('--output',type=Path,required=True);a=p.parse_args()
    if a.output.exists():raise ValueError('Fresh verification output required')
    result=verify(a.overlay,a.terrain);a.output.parent.mkdir(parents=True,exist_ok=True);save(a.output,result);print(json.dumps({k:result[k]for k in('engineering_preservation','runtime_readiness','overlay_bytes','mandatory_blockers')}))
