"""Frozen P4 landscape inputs and source-qualified spatial protection.

Reads the accepted ZIP; never changes/reconverts accepted assets or game data.
Projection is only a query accelerator. V2 physical ownership requires explicit
finite source semantics and a height branch. The historical projection builder
is retained as an explicit legacy evidence mode, never the default.
"""
from pathlib import Path
import argparse, hashlib, json, re, zipfile
import numpy as np
import shapely
from shapely.geometry import Polygon, box, mapping
from p1_geometry import parse_dae
from p35ri_geometry_qa import actual_points, boundary_segments
from nsjt_paths import data_root

ROOT=Path(__file__).resolve().parents[1]
DATA=data_root()
BASE=DATA/'p35r/integrated01/not_so_japan_toge.zip'
BASE_SHA='73e756d2a44d77745a150cc94b70bf42230dce06f4d5555413a33e6cdb7f3b0d'
CANDIDATE=DATA/'p33/engineering03/haruna_akagi_3_7500_3301/candidate.json'
LANDSCAPE=DATA/'p33/landscape03'
OUT=DATA/'p40/context01'

def load(p):return json.loads(Path(p).read_text(encoding='utf-8-sig'))
def sha(p):
    h=hashlib.sha256()
    with Path(p).open('rb') as f:
        for b in iter(lambda:f.read(1024*1024),b''):h.update(b)
    return h.hexdigest()
def save(p,v):Path(p).write_text(json.dumps(v,sort_keys=True,indent=2,allow_nan=False)+'\n',encoding='utf-8')
def lines(b):return [json.loads(v) for v in b.splitlines() if v.strip()]

def payload_triangles(data):
    parsed=parse_dae(data)
    if parsed['errors'] or parsed['unsupported']:
        raise ValueError('Unsupported required source geometry: '+str(parsed['errors']+parsed['unsupported']))
    parts=[]
    for inst in parsed['instances']:
        matrix=np.asarray(inst['matrix'])
        for prim in parsed['geometries'][inst['geometry_id']]['primitives']:
            t=prim['triangles']
            if len(t):parts.append((t.reshape(-1,3)@matrix[:3,:3].T+matrix[:3,3]).reshape(-1,3,3))
    if not parts:raise ValueError('No instantiated source triangles')
    return np.concatenate(parts)

def build_legacy_projection(output=OUT):
    output=Path(output)
    if output.exists():raise ValueError('Fresh context directory required')
    if sha(BASE)!=BASE_SHA:raise ValueError('Frozen world changed')
    output.mkdir(parents=True)
    reg=load(BASE.parent/'registry.json'); aliases={}
    for s in reg['sources']:aliases.setdefault(s['canonical_id'],[]).append(s['virtual_path'])
    resources={r['output_path']:r for r in reg['resources']}
    refs={r['id']:r for r in load(DATA/'p35r/integrated_geometry_qa02/source_scene_geometry.json')['records']}
    candidate=load(CANDIDATE);frames=candidate['frames']
    lane=Polygon([f['cross_section'][0][:2] for f in frames]+[f['cross_section'][-1][:2] for f in frames[::-1]])
    if not lane.is_valid:raise ValueError('Frozen lane invalid')
    road_xy=np.asarray([f['position'][:2] for f in frames])
    # Multi-kilometre scope is a declared pilot envelope, not a surveyed boundary.
    domain=shapely.LineString(road_xy).buffer(3500,quad_segs=16)
    geometries=[];segments=[];tri_parts=[];ledger=[];all_bounds=[];forest_xy=[];forest_records=[];cache={}
    with zipfile.ZipFile(BASE) as z:
        scene=[r for n in z.namelist() if n.endswith('/items.level.json') for r in lines(z.read(n))]
        for row in scene:
            ref=refs.get(row.get('name'))
            if not ref:continue
            bounds=np.asarray(ref['bounds_m']);all_bounds.append({'id':row['name'],'stage':ref['stage'],'bounds_m':bounds.tolist(),'shape':row.get('shapeName'),'hidden':row.get('hidden',False),'collisionType':row.get('collisionType','<omitted>')})
            if row.get('hidden') is True:continue
            member=row.get('shapeName','').lstrip('/');path=member.removeprefix('levels/not_so_japan_toge/')
            res=resources.get(path);names=aliases.get(res['canonical_id'],[]) if res else []
            # Name is a selection hypothesis; actual triangles establish footprint/boundary.
            selected=any(re.search(r'(?:_ground_|_mountain[a-z]?_|_road[a-z]?_)',Path(n).name,re.I) for n in names)
            if not selected:continue
            if not box(*bounds[0,:2],*bounds[1,:2]).intersects(domain):continue
            try:
                if member not in cache:cache[member]=payload_triangles(z.read(member))
                tri=actual_points(cache[member].reshape(-1,3),row).reshape(-1,3,3)
                polys=shapely.polygons(tri[:,:,:2]);area=shapely.area(polys);keep=area>1e-8
                projected=shapely.union_all(polys[keep])
                if not projected.is_valid:projected=shapely.make_valid(projected)
                geometries.append(projected);tri_parts.append(tri)
                edge=boundary_segments(tri)
                if len(edge):segments.append(edge)
                ledger.append({'id':row['name'],'stage':ref['stage'],'canonical_member':member,'source_names':names,'triangles':len(tri),'boundary_segments':len(edge),'projection_area_m2':projected.area,'status':'Actual source-equivalent packaged triangle projection; all declared LOD instances conservatively retained'})
            except (ValueError,KeyError) as e:
                ledger.append({'id':row['name'],'canonical_member':member,'status':'Blocked','reason':str(e)})
        for member in sorted(n for n in z.namelist() if n.endswith('.forest4.json')):
            for ordinal,row in enumerate(lines(z.read(member)),1):
                forest_xy.append(row['pos'][:2]);forest_records.append((member,ordinal))
    if len(forest_xy)!=69337:raise ValueError('Original forest coverage changed')
    ground=shapely.union_all(geometries)
    if not ground.is_valid:raise ValueError('Source protection projection invalid')
    with np.load(LANDSCAPE/'terrain_geometry.npz') as d:
        lv,lt=d['vertices'],d['triangles'];side=shapely.union_all(shapely.polygons(lv[lt,:2]))
    # Source planes are preserved separately, not treated as mountain relief.
    np.savez_compressed(output/'boundaries.npz',boundary_world_xyz=np.concatenate(segments),source_triangles=np.concatenate(tri_parts))
    np.savez_compressed(output/'forest_xy.npz',xy=np.asarray(forest_xy))
    features=[]
    for role,g in [('source_ground',ground),('road_lane',lane),('frozen_landscape03',side),('pilot_domain',domain)]:
        features.append({'type':'Feature','properties':{'role':role},'geometry':mapping(g)})
    save(output/'protected.geojson',{'type':'FeatureCollection','features':features})
    save(output/'source_boundary_ledger.json',ledger);save(output/'source_scene_bounds.json',all_bounds)
    context={'schema':'nsjt-p40-landscape-context/1','baseline_zip':str(BASE),'baseline_sha256':BASE_SHA,
        'candidate_path':str(CANDIDATE),'reference_routes_path':str(ROOT/'reports/p32_routes01/final02/real_routes.json'),
        'landscape_path':str(LANDSCAPE),'protected_geojson':str(output/'protected.geojson'),
        'boundary_npz':str(output/'boundaries.npz'),'original_forest_xy':str(output/'forest_xy.npz'),
        'protected_exclusions':mapping(ground),'source_boundary_policy':'Only actual selected ground/mountain/road triangle projections. Other scenery/forest requires separate 3D or conservative clearance verification.',
        'source_boundary_blockers':[r for r in ledger if r['status']=='Blocked'],
        'original_forest_count':69337,'original_forest_types':35,'level':'not_so_japan_toge',
        'input_hashes':{str(p):sha(p) for p in (BASE,BASE.parent/'registry.json',CANDIDATE,LANDSCAPE/'terrain_geometry.npz',ROOT/'reports/p32_routes01/final02/real_routes.json')},
        'artifact_hashes':{p.name:sha(p) for p in output.iterdir() if p.is_file()},
        'runtime_staging_authorized':False,'game_launch_authorized':False}
    save(output/'context.json',context)
    return {'context':str(output/'context.json'),'selected_source_consumers':len(ledger),'blocked':len(context['source_boundary_blockers']),'source_projection_area_m2':ground.area,'source_triangles':sum(r.get('triangles',0) for r in ledger),'original_forest':len(forest_xy)}


def build(output=OUT, *, reviewed_roles=()):
    """Build the shared V2 finite surface contract, without XY soil subtraction.

    A source role review is explicit input. Bounds and filenames nominate
    candidates only. Unknown active colliders remain clearance candidates;
    inactive references remain soft design data. Old contexts stay unchanged.
    """
    from p40_surfaces import SurfaceRegistry
    from p40r2_scenery import SourceCache
    output=Path(output)
    if output.exists():raise ValueError('Fresh semantic context directory required')
    if sha(BASE)!=BASE_SHA:raise ValueError('Frozen world changed')
    candidate=load(CANDIDATE);frames=candidate['frames']
    road_xy=np.asarray([f['position'][:2]for f in frames])
    domain=shapely.LineString(road_xy).buffer(3500,quad_segs=16)
    refs={r['id']:r for r in load(DATA/'p35r/integrated_geometry_qa02/source_scene_geometry.json')['records']}
    reg=load(BASE.parent/'registry.json');aliases={}
    for row in reg['sources']:aliases.setdefault(row['canonical_id'],[]).append(row['virtual_path'])
    resources={r['output_path']:r for r in reg['resources']}
    cache=SourceCache();selected=[];names={};bounds=[];forest=[]
    try:
        for consumer,source in sorted(cache.scene.items()):
            ref=refs.get(consumer)
            if not ref:continue
            b=np.asarray(ref['bounds_m'])
            if not box(*b[0,:2],*b[1,:2]).intersects(domain):continue
            selected.append(consumer);record=source['record']
            member=record['shapeName'].lstrip('/').removeprefix('levels/not_so_japan_toge/')
            res=resources.get(member);names[consumer]=aliases.get(res['canonical_id'],[])if res else[]
            bounds.append({'id':consumer,'bounds_m':b.tolist(),'bounds_are_ownership':False})
        registry=SurfaceRegistry.from_source_cache(cache,reviewed_roles,consumers=selected,names=names)
        for member in sorted(n for n in cache.archive.namelist()if n.endswith('.forest4.json')):
            forest.extend(row['pos'][:2]for row in lines(cache.archive.read(member)))
    finally:cache.close()
    if len(forest)!=69337:raise ValueError('Original forest coverage changed')
    output.mkdir(parents=True)
    semantic=registry.write(output/'semantic_surfaces')
    np.savez_compressed(output/'forest_xy.npz',xy=np.asarray(forest))
    # No projection obtains physical ground ownership, even when registered
    # ground/road facets are present. Consumers must request a finite branch.
    save(output/'protected.geojson',{'type':'FeatureCollection','features':[
        {'type':'Feature','properties':{'role':'pilot_domain','physical_ownership':False},'geometry':mapping(domain)}]})
    save(output/'source_scene_bounds.json',bounds)
    context={'schema':'nsjt-p40-landscape-context/2','baseline_zip':str(BASE),'baseline_sha256':BASE_SHA,
             'level':'not_so_japan_toge','semantic_surface_registry':str(output/'semantic_surfaces/registry.json'),
             'semantic_surface_contract_sha256':semantic['contract_sha256'],
             'source_boundary_policy':'Explicit finite semantic surface/branch contract; XY footprints never exclude physical soil',
             'projection_only_ownership_rejected':True,'protected_exclusions':None,
             'protected_geojson':str(output/'protected.geojson'),'candidate_path':str(CANDIDATE),
             'original_forest_xy':str(output/'forest_xy.npz'),'original_forest_count':len(forest),
             'surface_count':len(registry.surfaces),'native_contact':'Unknown',
             'unqualified_source_details':len(registry.unqualified_details),
             'unresolved_clearance_details':registry.clearance_issues(),
             'runtime_staging_authorized':False,'game_launch_authorized':False}
    save(output/'context.json',context)
    return context

if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--output',type=Path,default=OUT);p.add_argument('--reviewed-roles',type=Path);p.add_argument('--legacy-projection-evidence',action='store_true');a=p.parse_args()
    print(json.dumps(build_legacy_projection(a.output)if a.legacy_projection_evidence else build(a.output,reviewed_roles=load(a.reviewed_roles)if a.reviewed_roles else())))
