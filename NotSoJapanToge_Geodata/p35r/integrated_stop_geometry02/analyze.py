"""Independent finite-surface isolation for new20query read-only contract."""
import pathlib,sys,json,hashlib,zipfile,collections
import numpy as np
REPO=pathlib.Path(r'C:\Users\WypSteur\Desktop\Not so Japan Toge\beamng-japan-codex-starter')
sys.path.insert(0,str(REPO/'tools'))
import p35r_geometry as geometry
OUT=pathlib.Path(__file__).resolve().parent
PACKAGE=pathlib.Path(r'D:\NotSoJapanToge_Geodata\p35r\integrated01\not_so_japan_toge.zip')
CONTRACT=pathlib.Path(r'D:\NotSoJapanToge_Geodata\p35r\ray_comparison01\contract.json')
OLD=PACKAGE.parent/'diagnostic_contract.json'
SESSION=pathlib.Path(r'D:\NotSoJapanToge_RuntimeEvidence\p35ri_runtime01\session_integrated01')
PINS={PACKAGE:'73e756d2a44d77745a150cc94b70bf42230dce06f4d5555413a33e6cdb7f3b0d',
CONTRACT:'f3e0e349140821cdd095756f7a352aeccfd503bf290514af0a915865581590f5',
OLD:'6defe13efcdd07bbc6451a94530b13fd770c62b10c4ca618b086ac8caf0f1b69'}
def sha(p):return hashlib.sha256(pathlib.Path(p).read_bytes()).hexdigest()
def read(p):return json.loads(pathlib.Path(p).read_text(encoding='utf-8-sig'))
def save(name,value):
    p=OUT/name
    if p.exists():raise ValueError('Fresh review file required')
    p.write_text(json.dumps(value,indent=2,sort_keys=True,allow_nan=False)+'\n')
def snapshot(p):return {str(x.relative_to(p)):sha(x) for x in p.rglob('*') if x.is_file()}
def exact_ray(start,end,triangles):
    a=np.asarray(start,float);delta=np.asarray(end)-a;length=float(np.linalg.norm(delta));direction=delta/length
    tri=np.asarray(triangles);e1=tri[:,1]-tri[:,0];e2=tri[:,2]-tri[:,0];h=np.cross(direction,e2);det=np.sum(e1*h,axis=1)
    ok=np.abs(det)>1e-12;inv=np.divide(1.,det,out=np.zeros_like(det),where=ok);s=a-tri[:,0]
    u=inv*np.sum(s*h,axis=1);q=np.cross(s,e1);v=inv*(q@direction);t=inv*np.sum(e2*q,axis=1)
    hit=ok&(u>=-1e-8)&(v>=-1e-8)&(u+v<=1+1e-8)&(t>=0)&(t<=length)
    return [float(v) for v in t[hit]]

def untriangulated_polygon_bounds(pack,shape,transform,lo,hi):
    """Discharge actual authored polygon vertex envelopes without triangulation.

    A nonplanar source quad stays untriangulated. If its entire convex vertex
    envelope misses the ray AABB, either native diagonal necessarily misses.
    A nominated envelope remains unresolved; no diagonal or surface is guessed.
    """
    data=geometry.parse_dae(pack.read(shape));count=nominated=0
    for inst in data['instances']:
        m=np.asarray(inst['matrix'])
        for primitive in data['geometries'][inst['geometry_id']]['primitives']:
            polygons=primitive.get('polygon_indices',[])
            for polygon in polygons:
                vertices=np.asarray(primitive['positions'])[polygon]@m[:3,:3].T+m[:3,3]
                vertices=vertices*np.asarray(transform['scale'])@np.asarray(transform['columns'][:3])+transform['position']
                count+=1
                nominated+=bool(np.all(vertices.max(0)>=lo) and np.all(vertices.min(0)<=hi))
    if not count:raise ValueError('No supported polygon envelopes for missing triangle primitive')
    return {'authored_polygons':count,'nominated_polygon_convex_bounds':nominated,'triangulation_assumed':False}

def analyze():
    for path,pin in PINS.items():
        if sha(path)!=pin:raise ValueError('Exact approved query/package pin differs')
    frozen=snapshot(SESSION);contract=read(CONTRACT);old=read(OLD)
    if contract['package_sha256']!=PINS[PACKAGE] or contract['source_contract_sha256']!=PINS[OLD]:raise ValueError('Contract reference identity mismatch')
    if len(contract['queries'])!=20 or len({q['id'] for q in contract['queries']})!=20:raise ValueError('Twenty unique queries required')
    for original,current in zip(old['probes'],contract['queries'][:12]):
        expected_end=np.array(original['start_m'])-[0,0,original['length_m']]
        if original['id']!=current['id'] or original['start_m']!=current['start_m'] or not np.array_equal(expected_end,current['end_m']) or original['expected_hit']!=current['static_expected_hit']:
            raise ValueError('Original12 segment or finite expectation changed')
    native=read(SESSION/'diagnostic_collection/result.json')['observations'];objects={r['id']:r for r in native if r.get('kind')=='object' and r.get('class')=='TSStatic'}
    with zipfile.ZipFile(PACKAGE) as pack:
        scene=[r for n in pack.namelist() if n.endswith('/items.level.json') for r in geometry.ndjson(pack.read(n))]
        ts={r['name']:r for r in scene if r['class']=='TSStatic'}
        if set(objects)!=set(ts):raise ValueError('Actual packaged TSStatic/native observation coverage mismatch')
        # Fresh source/native-column Forest bounds, all69,337 records, source
        # shape catalog only. Do not use old row-major or both-hypothesis caches.
        catalog=read(REPO/'reports/p1/pilot_geometry_catalog.json');forests=read(PACKAGE.parent/'forest_manifest.json')
        forestbounds=[];forestids=[];placements=read(geometry.CANDIDATE/'placements.json')
        for stage,sid in geometry.STAGES.items():
            source=geometry.SOURCES/(sid+'.zip')
            if sha(source)!=geometry.PINS[stage]:raise ValueError('Source archive changed')
            cat=next(s for s in catalog['stages'] if s['stage_id']==sid);assets={a['member'].lower():a for a in cat['assets']}
            with zipfile.ZipFile(source) as z:
                definition_member=next(n for n in z.namelist() if n.lower()=='levels/'+sid+'/art/forest/manageditemdata.json')
                defs=json.loads(z.read(definition_member));r,t=geometry.stage_matrix(placements[stage])
                for file in forests:
                    if file['stage']!=stage:continue
                    source_member=file.get('source',file.get('source_member'));canonical=file['canonical_member']
                    originals=geometry.ndjson(z.read(source_member));rows=geometry.ndjson(pack.read(canonical))
                    if len(rows)!=len(originals):raise ValueError('Forest file count changed')
                    for i,(src,row) in enumerate(zip(originals,rows),1):
                        basis=np.array(row['rotationMatrix']).reshape(3,3).T;expected_basis=r@np.array(src['rotationMatrix']).reshape(3,3).T
                        if not np.allclose(basis,expected_basis,atol=1e-13,rtol=0) or not np.allclose(row['pos'],np.asarray(src['pos'])@r.T+t,atol=1e-10,rtol=0):raise ValueError('Packaged forest transform mismatch')
                        if row['scale']!=src['scale']:raise ValueError('Forest authored scale changed')
                        b=assets[defs[src['type']]['shapeFile'].lstrip('/').lower()]['local_instantiated_bounds']
                        vertices=geometry.corners([b['min_xyz'],b['max_xyz']])*row['scale']@basis.T+row['pos']
                        forestbounds.append(geometry.bounds(vertices));forestids.append(stage+':'+source_member+':'+str(i))
        if len(forestbounds)!=69337:raise ValueError('Incomplete Forest bounds')
        forestbounds=np.asarray(forestbounds);cache={};details=[]
        for query in contract['queries']:
            a,b=np.array(query['start_m']),np.array(query['end_m']);lo=np.minimum(a,b)-.02;hi=np.maximum(a,b)+.02
            mask=np.all(forestbounds[:,1]>=lo,axis=1)&np.all(forestbounds[:,0]<=hi,axis=1)
            forest_candidates=[forestids[i] for i in np.flatnonzero(mask)]
            physical=[];render=[];mesh_candidates=[];shape_hits=[]
            for name,obj in objects.items():
                bound=obj['bounds']
                if 'min' not in bound:raise ValueError('Missing actual native mesh bounds')
                if not(np.all(np.asarray(bound['max'])>=lo) and np.all(np.asarray(bound['min'])<=hi)):continue
                row=ts[name];tr=obj['transform'];shape=row['shapeName'].lstrip('/');polygon_evidence=None
                try:
                    local=geometry.triangle_payload(pack,shape,cache)
                    triangles=local*np.asarray(tr['scale'])@np.asarray(tr['columns'][:3])+tr['position']
                    hit=exact_ray(a,b,triangles)
                except ValueError as error:
                    if not str(error).startswith('No supported instantiated triangles:'):raise
                    polygon_evidence=untriangulated_polygon_bounds(pack,shape,tr,lo,hi)
                    if polygon_evidence['nominated_polygon_convex_bounds']:
                        raise ValueError('Untriangulated polygon bound still nominates query: '+query['id']+' '+name)
                    hit=[]
                candidate={'id':name,'collisionType':row.get('collisionType','<omitted>'),'render_enabled_field':row.get('isRenderEnabled','<omitted>'),
                           'hidden':row.get('hidden','<omitted>'),'shape':row['shapeName'],'two_sided_finite_triangle_distances_m':hit,
                           'untriangulated_polygon_discharge':polygon_evidence}
                mesh_candidates.append(candidate)
                if hit:
                    shape_hits.append(name);render.append(name)
                    if row.get('collisionType')!='None':physical.append(name)
            # Bounds nomination is conservative for every Forest detail. No
            # forest candidate means no shape triangle can intersect the ray.
            if forest_candidates:raise ValueError('Query needs exact nominated Forest triangle refinement: '+query['id'])
            if query['id'] in {p['id'] for p in old['probes']}:
                expected=query['static_expected_hit']
                if bool(physical)!=expected:raise ValueError('Original finite geometry result changed: '+query['id'])
            elif physical or render:raise ValueError('New finite-empty control meets actual mesh surface: '+query['id'])
            details.append({'id':query['id'],'start_m':a.tolist(),'end_m':b.tolist(),'length_m':float(np.linalg.norm(b-a)),
                'native_result':'Unknown; not run','forest_bound_candidates':forest_candidates,'mesh_bounds_candidates':mesh_candidates,
                'known_finite_colliding_mesh_hits':physical,'known_finite_any_authored_mesh_hits':render,
                'crosses_z0':bool(min(a[2],b[2])<=0<=max(a[2],b[2])),'query_margin_m':.02})
    if snapshot(SESSION)!=frozen:raise ValueError('Frozen session changed during read-only investigation')
    save('query_clearance.json',details)
    counts={'native_TSStatic_bounds':len(objects),'source_and_generated_TSStatic_accounted':len(ts),'native_column_forest_bounds':len(forestbounds),
            'source_queries_unchanged':12,'new_queries':8,'finite_empty_new_queries':8}
    result={'schema':'nsjt-p35rr-independent-query-isolation/1','status':'Passed bounded finite geometry isolation','counts':counts,
      'package_sha256':PINS[PACKAGE],'contract_sha256':PINS[CONTRACT],'source_contract_sha256':PINS[OLD],
      'native_new_queries':'Unknown; not run','global_z0_fallback':'Unknown; no causal inference made',
      'method':'Actual captured TSStatic world AABBs; exact packaged instantiated DAE triangles for every nominated source/generated/plane/control/sky shape; fresh69,337native-column forest AABBs; two-sided finite segment tests',
      'frozen_session22files_unchanged':True,'no_code_build_profile_source_native_edits_or_launch':True}
    save('result.json',result)
    sources=[PACKAGE,CONTRACT,OLD,SESSION/'diagnostic_collection/result.json',pathlib.Path(__file__),REPO/'tools/p35r_geometry.py',REPO/'tools/p1_geometry.py']
    save('input_hashes.json',{str(p):sha(p) for p in sources});print(json.dumps(result))

if __name__=='__main__':analyze()
