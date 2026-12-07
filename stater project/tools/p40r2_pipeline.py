"""One incremental hybrid-landscape pipeline, with explicit qualification gates.

Preparation never stages or launches the game. Environment changes require
closed geometry; standalone packaging additionally requires independent full
readiness. Original stages and accepted canonical payloads are immutable.
"""
from pathlib import Path
import argparse,copy,hashlib,json,zipfile
import numpy as np
import shapely
from shapely.geometry import shape,mapping
from p40_context import DATA,BASE,BASE_SHA,load,save,sha,lines
from p40r2_surface import HybridSampler,vertex_metadata
from p40r2_verify import MANDATORY,readiness

GEOMETRY_GATES=('source_preservation','road_and_junction_preservation','integrated_ownership','integration_boundaries','source_intersections','domain_accuracy','vehicle_clearance')

def require_gates(receipt,required,geometry=None):
    receipt=Path(receipt);r=load(receipt);g=r.get('gates',{})
    if any(g.get(k,{}).get('status')!='Passed'for k in required):raise ValueError('Required independently reviewed gates not Passed')
    if geometry is not None and r.get('geometry_sha256')!=sha(geometry):raise ValueError('Geometry review applies to another artifact')
    evidence=r.get('evidence_hashes',{})
    if not evidence or any(sha(p)!=pin for p,pin in evidence.items()):raise ValueError('Independent evidence missing or changed')
    return r

def prepare_geometry(composition,reference,output):
    """Adapt actual hybrid ownership output without re-exporting source assets."""
    composition=Path(composition);reference=Path(reference);output=Path(output)
    if output.exists():raise ValueError('Fresh prepared terrain required')
    m=load(composition/'manifest.json')
    if m.get('output_hashes',{}).get('geometry.npz')!=sha(composition/'geometry.npz'):raise ValueError('Composed geometry differs from its manifest')
    a=np.load(composition/'geometry.npz');v,t=a['vertices'],a['triangles'];owners=a['owners'];chunks=m['chunks']
    if len(t)>600000:raise ValueError('Unchanged global triangle cap exceeded')
    covered=np.zeros(len(t),int)
    for c in chunks:
        first,last=c['triangle_range'];covered[first:last]+=1
        if np.any(owners[first:last]!=c['owner']):raise ValueError('Noncontiguous owner/chunk range')
    if np.any(covered!=1):raise ValueError('Every actual facet needs exactly one chunk disposition')
    metadata=vertex_metadata(v,reference);q=v[t];normal=np.cross(q[:,1]-q[:,0],q[:,2]-q[:,0]);length=np.linalg.norm(normal,axis=1)
    if not np.isfinite(v).all()or np.any(length<=1e-12):raise ValueError('Invalid hybrid terrain facets')
    polygons=shapely.polygons(q[normal[:,2]>1e-12,:,:2]);domain=shapely.union_all(polygons)
    output.mkdir(parents=True);np.savez_compressed(output/'regional_geometry.npz',**({k:a[k]for k in a.files}|metadata));save(output/'domain.geojson',mapping(domain))
    manifest={'schema':'nsjt-p40r2-prepared-hybrid-terrain/1','chunks':chunks,'triangles':len(t),'vertices':len(v),'role_counts':{str(int(k)):int(sum(a['roles']==k))for k in np.unique(a['roles'])},'input_hashes':{str(p):sha(p)for p in(composition/'geometry.npz',composition/'manifest.json',Path(__file__))},'geometry_sha256':sha(output/'regional_geometry.npz'),'runtime_ready':False,'qualification':'Prepared engineering geometry only; independent physical gates required before environment update or packaging'}
    if 'collision_enabled'in a.files:
        from p40r2_build import source_collision_overrides
        delegated=source_collision_overrides(chunks,a['collision_enabled'])
        if delegated.any():
            path=composition/'collision_ownership.json'
            if m.get('collision_ownership_sha256')!=sha(path):raise ValueError('Source collision ownership input is not hash-bound')
            raw=path.read_bytes();ledger=load(path)
            if 'source_owned_patches'not in ledger:raise ValueError('Typed source-owned facet ledger required at pipeline boundary')
            (output/'collision_ownership.json').write_bytes(raw);manifest['collision_ownership_sha256']=sha(output/'collision_ownership.json');manifest['input_hashes'][str(path)]=sha(path)
    save(output/'manifest.json',manifest);return manifest

def update_environment(reference,terrain,geometry_review,output):
    """Reproject/filter existing generated plants; original Forest never edited.

    Existing positions/identities/rotations/scales stay unchanged except the
    generated root Z. No new density or plant count target is introduced.
    Agricultural polygons are clipped to actual plantable slope domains.
    """
    from p40r_build import verified_files
    from p40_environment import encoded
    from p40r_environment import top_samples
    from p1_geometry import parse_dae
    reference=Path(reference);terrain=Path(terrain);output=Path(output)
    if output.exists():raise ValueError('Fresh generated environment required')
    require_gates(geometry_review,GEOMETRY_GATES,terrain/'regional_geometry.npz')
    if sha(BASE)!=BASE_SHA:raise ValueError('Protected original world changed')
    old=load(reference/'manifest.json');verified_files(reference,old);cfg=load(reference/'config.json');a=np.load(terrain/'regional_geometry.npz')
    if 'branch_ids' not in a.files:raise ValueError('Production environment requires explicit terrain branches')
    manifest=load(terrain/'manifest.json');contract_path=terrain/manifest.get('semantic_contract','semantic_contract.json')
    if not contract_path.is_file() or manifest.get('semantic_contract_sha256')!=sha(contract_path):
        raise ValueError('Hash-bound shared semantic terrain contract required')
    sampler=HybridSampler(a['vertices'],a['triangles'],a['roles'],a['landuse'],a['source_lonlat'],branch_ids=a['branch_ids'],semantic_contract=load(contract_path))
    definitions=load(reference/'generated_managedItemData.json');ledger=load(reference/'generated_placement_ledger.json');by_record={(r['type'],r['record_index']):r for r in ledger};kept=[];removed=[];changed=[];files={}
    with zipfile.ZipFile(BASE)as archive:
        samples={key:top_samples(parse_dae(archive.read(d['shapeFile'].lstrip('/'))))for key,d in definitions.items()}
        for key in sorted(definitions):
            rows=lines((reference/'forest'/(key+'.forest4.json')).read_bytes());retained=[]
            for i,source_row in enumerate(rows,1):
                row=copy.deepcopy(source_row);item=copy.deepcopy(by_record[(key,i)])
                branch=item.get('terrain_branch_id')
                if not branch:raise ValueError('Generated placement requires explicit terrain_branch_id; no highest/first-hit migration')
                soil=sampler.sample([row['pos'][:2]],[branch])
                if not soil['valid'][0]:removed.append({'id':item['id'],'reason':'No actual upward generated soil under root'});continue
                row['pos'][2]=float(soil['z'][0]);world=samples[key]@np.asarray(row['rotationMatrix']).reshape(3,3)*row['scale']+row['pos'];top=sampler.sample(world[:,:2],[branch]*len(world));delta=top['z']-world[:,2];bad=top['valid']&(delta>.03)
                if bad.any():removed.append({'id':item['id'],'reason':'Actual source top geometry buried by new serialized soil','maximum_top_burial_m':float(delta[bad].max())});continue
                if row['pos'][2]!=source_row['pos'][2]:changed.append({'id':item['id'],'old_z':source_row['pos'][2],'new_z':row['pos'][2]})
                retained.append(row);item.update(previous_record_index=i,record_index=len(retained),position=row['pos'],generated_terrain_normal=soil['normal'][0].tolist(),terrain_slope_degrees=float(soil['slope_degrees'][0]));kept.append(item)
            files['forest/'+key+'.forest4.json']=b''.join(encoded(r)for r in retained)
    # Clip only generated agricultural geometry; the source stages never enter
    # this clipping set. Native crop appearance/parcel artistry remain Unknown.
    tri=sampler.v[sampler.t];norm=np.cross(tri[:,1]-tri[:,0],tri[:,2]-tri[:,0]);norm/=np.linalg.norm(norm,axis=1)[:,None];allowed=np.zeros(len(tri),bool);allowed[sampler.ids]=True;allowed&=(np.degrees(np.arccos(np.clip(norm[:,2],-1,1)))<=cfg['parcel_max_slope_degrees']);parcels=load(reference/'agricultural_parcels.geojson');features=[]
    for feature in parcels['features']:
        branch=feature.get('properties',{}).get('terrain_branch_id')
        if not branch:raise ValueError('Generated agricultural parcel requires an explicit terrain branch')
        permitted=shapely.union_all(shapely.polygons(tri[allowed&(sampler.branches==branch),:,:2]))
        clipped=shape(feature['geometry']).intersection(permitted)
        if clipped.is_empty or clipped.area<1e-8:continue
        f=copy.deepcopy(feature);f['geometry']=mapping(clipped);f['properties']['area_m2']=float(clipped.area);features.append(f)
    parcels['features']=features
    for name in('catalog.json','config.json','generated_managedItemData.json','land_use_zones.geojson'):files[name]=(reference/name).read_bytes()
    files['agricultural_parcels.geojson']=encoded(parcels);files['generated_placement_ledger.json']=encoded(kept)
    output.mkdir(parents=True)
    for name,raw in files.items():p=output/name;p.parent.mkdir(parents=True,exist_ok=True);p.write_bytes(raw)
    result={'schema':'nsjt-p40r2-incremental-environment/1','before':len(ledger),'after':len(kept),'root_z_changes':changed,'rejected_generated_only':removed,'original_placements_changed':0,'source_native_alpha_lod_wind':'Unknown; top band screen is not complete canopy acceptance','geometry_review_sha256':sha(geometry_review)};save(output/'update_ledger.json',result)
    m=copy.deepcopy(old);m.update(schema='nsjt-p40r2-qualified-environment/1',generated_forest_count=len(kept),parcel_count=len(features),parcel_area_m2=sum(f['properties']['area_m2']for f in features));m['provenance']['p40r2']={'reference_manifest_sha256':sha(reference/'manifest.json'),'geometry_sha256':sha(terrain/'regional_geometry.npz'),'review_sha256':sha(geometry_review)};files['update_ledger.json']=(output/'update_ledger.json').read_bytes();m['files']={n:{'sha256':hashlib.sha256(raw).hexdigest(),'bytes':len(raw)}for n,raw in sorted(files.items())};save(output/'manifest.json',m);return result

def package(patch,review,output):
    """Stream one world ZIP from immutable baseline + overlay + changed files.

    No old tree is materialized or deleted. Retired generated payloads stay in
    their historical directories; exclusion from this package is recorded.
    """
    from p40r2_build import WorldView,REFERENCE
    patch=Path(patch);output=Path(output)
    if output.exists():raise ValueError('Fresh standalone release required')
    require_gates(review,MANDATORY);r=load(review)
    if not readiness(r['gates'])['native_candidate_ready']or r.get('patch_manifest_sha256')!=sha(patch/'manifest.json'):raise ValueError('Readiness receipt not bound to exact patch')
    if sha(BASE)!=BASE_SHA:raise ValueError('Protected functional world changed')
    world=WorldView(patch);m=load(patch/'manifest.json');excluded={p.lstrip('/')for p in m['retired_generated_terrain_shapes']}
    evidence=r['evidence_hashes'];required={str(patch/'manifest.json'):sha(patch/'manifest.json')}
    required.update(m['inputs']);required.update(m['output_metadata_sha256'])
    if any(evidence.get(path)!=pin or sha(path)!=pin for path,pin in required.items()):raise ValueError('Full readiness must bind actual geometry, environment, registry, scene and toolchain')
    from p40r2_build import TERRAIN_SCENE
    original_generated={r['shapeName'].lstrip('/')for r in lines(WorldView().read(TERRAIN_SCENE))}
    if not excluded<=original_generated:raise ValueError('Exclusion is not a recorded predecessor-generated terrain shape')
    if any(not p.startswith('levels/not_so_japan_toge/art/canonical/')or not p.endswith('.dae')for p in excluded):raise ValueError('Only recorded retired generated mesh payloads may be excluded')
    members=sorted(world.members()-excluded)
    if any(not p.startswith('levels/not_so_japan_toge/')or '..'in Path(p).parts or '\\'in p for p in members):raise ValueError('Package escapes one authored level')
    reference_files=load(REFERENCE/'manifest.json')['files'];output.mkdir(parents=True);hashes={};destination=output/'not_so_japan_toge.zip'
    with zipfile.ZipFile(BASE)as base,zipfile.ZipFile(destination,'w',compression=zipfile.ZIP_DEFLATED,compresslevel=6,allowZip64=True)as z:
        for name in members:
            p=patch/'patch'/name;q=REFERENCE/'overlay'/name;raw=p.read_bytes()if p.is_file()else q.read_bytes()if q.is_file()else base.read(name)
            if p.is_file()or q.is_file():
                pin=(m['files']if p.is_file()else reference_files).get(name);pin=pin.get('sha256')if isinstance(pin,dict)else pin
                if pin!=hashlib.sha256(raw).hexdigest():raise ValueError('Generated package payload differs from reviewed manifest: '+name)
            info=zipfile.ZipInfo(name,date_time=(2020,1,1,0,0,0));info.compress_type=zipfile.ZIP_DEFLATED;info.create_system=0;info.external_attr=0x20;z.writestr(info,raw,compresslevel=6);hashes[name]=hashlib.sha256(raw).hexdigest()
    result={'schema':'nsjt-p40r2-self-contained-release/1','package_sha256':sha(destination),'package_bytes':destination.stat().st_size,'members':hashes,'excluded_retired_generated_payloads':sorted(excluded),'readiness_sha256':sha(review),'original_archive_runtime_dependencies':[],'staging_authorized':False,'launch_authorized':False,'native_acceptance':'Unknown'};save(output/'manifest.json',result);return result

if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('command',choices=['prepare','environment','package']);p.add_argument('--input',required=True,type=Path);p.add_argument('--output',required=True,type=Path);p.add_argument('--reference',type=Path);p.add_argument('--review',type=Path);p.add_argument('--terrain',type=Path);a=p.parse_args()
    if a.command=='prepare':r=prepare_geometry(a.input,a.reference,a.output)
    elif a.command=='environment':r=update_environment(a.reference,a.terrain,a.review,a.output)
    else:r=package(a.input,a.review,a.output)
    print(json.dumps(r))
