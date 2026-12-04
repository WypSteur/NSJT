"""Incremental single-world asset patch over the retained P4.0R assembly.

Unchanged meshes/materials are referenced in place, not reconverted or copied.
Only a separate passed physical/structural gate can authorize ZIP preparation.
This module never stages assets or starts BeamNG.
"""
from pathlib import Path
import argparse,copy,json,zipfile,hashlib
import numpy as np
import shapely
from shapely.geometry import shape
from p40_context import DATA,BASE,BASE_SHA,load,save,sha,lines
from p40_build import Compiler,PREFIX,ndjson
from p22_registry import CanonicalRegistry,fingerprint

REFERENCE=DATA/'p40r/canonical_overlay_qualified06'
TERRAIN_SCENE=PREFIX+'main/MissionGroup/P40RTerrain/items.level.json'

def collision_partitions(faces,labels,collision,collision_enabled=None):
    """Retain visual coverage while an explicitly proven source owns contact.

    The caller must validate the source-qualified ownership ledger. This is
    never a general option for removing awkward generated collision objects.
    """
    faces=np.asarray(faces);labels=np.asarray(labels)
    enabled=np.ones(len(faces),bool)if collision_enabled is None else np.asarray(collision_enabled,bool)
    if len(enabled)!=len(faces):raise ValueError('Collision ownership length mismatch')
    if collision=='None':enabled=np.ones(len(faces),bool)
    answer=[]
    for label in sorted(set(labels)):
        for state in (True,False):
            take=(labels==label)&(enabled==state)
            if take.any():answer.append((label+(''if state or collision=='None'else'_source_collision_owned'),faces[take],collision if state else'None',label))
    return answer

def source_collision_overrides(chunks,enabled):
    """Far visual-only chunks are inherited policy, never new source claims."""
    enabled=np.asarray(enabled,bool);eligible=np.zeros(len(enabled),bool)
    for chunk in chunks:
        first,last=chunk['triangle_range']
        if chunk['collisionType']!='None':eligible[first:last]=True
    return eligible&~enabled

class WorldView:
    def __init__(self,patch=None,reference=REFERENCE):
        self.reference=Path(reference);self.patch=None if patch is None else Path(patch)
    def members(self):
        with zipfile.ZipFile(BASE)as z:names=set(z.namelist())
        names|=set(load(self.reference/'manifest.json')['files'])
        if self.patch:names|=set(load(self.patch/'manifest.json')['files'])
        return names
    def read(self,member):
        if self.patch and (self.patch/'patch'/member).is_file():return(self.patch/'patch'/member).read_bytes()
        p=self.reference/'overlay'/member
        if p.is_file():return p.read_bytes()
        with zipfile.ZipFile(BASE)as z:return z.read(member)

class IncrementalCompiler(Compiler):
    def __init__(self,reference=REFERENCE):
        super().__init__();self.reference=Path(reference);self.registry=CanonicalRegistry.load(self.reference/'registry.json');self.initial=copy.deepcopy(self.registry.to_dict());self.reused=[]
    def register(self,kind,label,raw,semantics,deps=None,extension=''):
        content=hashlib.sha256(raw).hexdigest();semantic=fingerprint({'value':semantics,'dependencies':deps or {},'context':{},'runtime_role':''})
        equivalent=[r for r in self.registry.resources.values()if r['resource_type']==kind and r['semantic_fingerprint']==semantic and r['identity'].get('content_sha256')==content and r['identity']['extension']==extension]
        if len(equivalent)>1:raise ValueError('Ambiguous existing generated canonical resource')
        if equivalent:return copy.deepcopy(equivalent[0])
        return self.registry.register(resource_type=kind,archive_sha256=fingerprint({'generator':'nsjt-p40r2/1','role':label,'payload':content}),virtual_path='generated/p40r2/'+label,content_sha256=content,semantics=semantics,dependencies=deps or {},extension=extension,provenance={'origin':'Project generated terrain integration','rights':'Private restricted source dependencies retained','generator_role':label})

def build(terrain,environment,output,reference=REFERENCE):
    terrain=Path(terrain);environment=Path(environment);output=Path(output);reference=Path(reference)
    if output.exists():raise ValueError('Fresh incremental patch required')
    if sha(BASE)!=BASE_SHA:raise ValueError('Protected functional world changed')
    from p40r_build import verified_files
    env=load(environment/'manifest.json');verified_files(environment,env)
    prior=WorldView(reference=reference);comp=IncrementalCompiler(reference);m=load(terrain/'manifest.json');a=np.load(terrain/'regional_geometry.npz');v,t,codes=a['vertices'],a['triangles'],a['landuse']
    if m.get('geometry_sha256')!=sha(terrain/'regional_geometry.npz'):raise ValueError('Prepared geometry differs from its manifest')
    enabled=a['collision_enabled']if'collision_enabled'in a.files else np.ones(len(t),bool)
    if len(enabled)!=len(t):raise ValueError('Collision ownership mask length mismatch')
    delegated=source_collision_overrides(m['chunks'],enabled)
    if delegated.any():
        p=terrain/'collision_ownership.json';ledger=load(p)
        if m.get('collision_ownership_sha256')!=sha(p):raise ValueError('Unpinned collision ownership ledger')
        records=ledger.get('source_owned_patches',[])
        if any(not r.get('source_consumer')or not r.get('source_facets')or r.get('verification')!='Verified exact coplanar source physical ownership'for r in records):raise ValueError('Unqualified collision ownership override')
        listed=[f for r in records for f in r['generated_triangles']]
        if len(listed)!=len(set(listed))or sorted(listed)!=np.flatnonzero(delegated).tolist():raise ValueError('Collision ownership ledger and mask disagree')
    mapping=load(reference/'resource_mapping.json');resources={r['canonical_id']:r for r in comp.initial['resources']}
    materials={r['role'].rsplit('/',1)[-1]:resources[r['canonical_id']]for r in mapping if r['role'].startswith('p40r/terrain/')}
    if set(materials)!={'grass','forest','field_green','field_dry'}:raise ValueError('Verified existing terrain Material identities required')
    parcels=load(environment/'agricultural_parcels.geojson');polygons=[shape(f['geometry'])for f in parcels['features']];assignment=np.full(len(t),-1,int)
    if polygons:
        pairs=shapely.STRtree(polygons).query(shapely.points(v[t,:2].mean(1)),predicate='intersects')
        if pairs.size:
            order=np.lexsort((pairs[1],pairs[0]));q,p=pairs[:,order];_,first=np.unique(q,return_index=True);assignment[q[first]]=p[first]
    for chunk in m['chunks']:
        first,last=chunk['triangle_range']
        if first==last:continue
        faces=t[first:last];kind=np.asarray(np.where(codes[faces[:,0]]==500,'forest','grass'),dtype=object);pp=assignment[first:last];kind[pp>=0]=np.where(pp[pp>=0]%2==0,'field_green','field_dry')
        for label,subset,collision,material in collision_partitions(faces,kind,chunk['collisionType'],enabled[first:last]):comp.triangles('p40r/'+chunk['id']+'_'+label,v,subset,materials[material],collision,'P40RTerrain')
    comp.files[TERRAIN_SCENE]=ndjson(comp.scenes)
    # Existing six canonical aliases keep their exact native definitions. The
    # environment has old authoring aliases; rewrite only generated records.
    aliases=load(reference/'forest_alias_mapping.json')
    for old,name in aliases.items():
        rows=lines((environment/'forest'/(old+'.forest4.json')).read_bytes())
        for row in rows:
            if row['type']!=old:raise ValueError('Generated Forest type mismatch')
            row['type']=name
        comp.files[PREFIX+'forest/'+name+'.forest4.json']=ndjson(rows)
    for source,target in [('agricultural_parcels.geojson','agricultural_parcels.geojson'),('land_use_zones.geojson','land_use_zones.geojson')]:comp.files[PREFIX+'art/generated/p40r/'+target]=(environment/source).read_bytes()
    comp.registry.validate();registry=comp.registry.to_dict();after={r['canonical_id']:r for r in registry['resources']}
    if any(after.get(r['canonical_id'])!=r for r in comp.initial['resources']):raise ValueError('Accepted canonical resource/alias changed')
    if any(s not in registry['sources']for s in comp.initial['sources']):raise ValueError('Accepted source mapping changed')
    output.mkdir(parents=True);files={};reused={};existing=prior.members()
    for member,raw in comp.files.items():
        pin=hashlib.sha256(raw).hexdigest()
        if member in existing:
            old=prior.read(member)
            if old==raw:reused[member]=pin;continue
            if '/art/canonical/'in member:raise ValueError('Immutable canonical payload overwrite')
        p=output/'patch'/member;p.parent.mkdir(parents=True,exist_ok=True);p.write_bytes(raw);files[member]=pin
    save(output/'registry.json',registry);save(output/'scene_patch.json',comp.scenes);save(output/'resource_mapping.json',comp.mapping)
    old_shapes={r['shapeName']for r in lines(prior.read(TERRAIN_SCENE))};new_shapes={r['shapeName']for r in comp.scenes}
    report={'schema':'nsjt-p40r2-incremental-assembly/1','baseline_sha256':BASE_SHA,'reference':str(reference),'reference_manifest_sha256':sha(reference/'manifest.json'),'output_metadata_sha256':{str(p):sha(p)for p in(output/'registry.json',output/'scene_patch.json',output/'resource_mapping.json')},'inputs':{str(p):sha(p)for p in[terrain/'manifest.json',terrain/'regional_geometry.npz',environment/'manifest.json',Path(__file__)]},'files':files,'reused_files':reused,'patch_bytes':sum((output/'patch'/n).stat().st_size for n in files),'reused_payload_bytes':sum(len(prior.read(n))for n in reused),'retired_generated_terrain_shapes':sorted(old_shapes-new_shapes),'unchanged_generated_terrain_shapes':len(old_shapes&new_shapes),'active_terrain_consumers':len(comp.scenes),'new_canonical_resources':len(after)-len(resources),'terrain_triangles':len(t),'terrain_collision_triangles':comp.collision_triangles,'original_forest_placements':69337,'generated_forest_placements':env['generated_forest_count'],'complete_zip_created':False,'staging_authorized':False,'launch_authorized':False,'runtime_readiness':'Requires independent physical and structural gates'}
    save(output/'manifest.json',report);return report

if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--terrain',type=Path,required=True);p.add_argument('--environment',type=Path,required=True);p.add_argument('--output',type=Path,required=True);a=p.parse_args();print(json.dumps(build(a.terrain,a.environment,a.output)))
