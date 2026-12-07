"""Read-only P4.0R all-source broad/narrow geometry clearance.

Triangle contacts are offline, all-declared-detail evidence. They are never
interpreted as native active-LOD or tire-contact acceptance. Sources and game
profiles are inputs only; output directories must be new.
"""
from __future__ import annotations
import argparse, hashlib, itertools, json, zipfile
from pathlib import Path
import numpy as np
import shapely
from p1_geometry import parse_dae
from p35ri_geometry_qa import actual_points

from nsjt_paths import data_root
DATA=data_root()
BASE=DATA/'p35r/integrated01/not_so_japan_toge.zip'
BASE_SHA='73e756d2a44d77745a150cc94b70bf42230dce06f4d5555413a33e6cdb7f3b0d'
PREFIX='levels/not_so_japan_toge/'

def load(p):return json.loads(Path(p).read_text(encoding='utf-8-sig'))
def sha(p):
    with Path(p).open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
def save(p,v):Path(p).write_text(json.dumps(v,indent=2,sort_keys=True,allow_nan=False)+'\n')
def lines(b):return [json.loads(v) for v in b.splitlines() if v.strip()]

def triangle_contacts(a,b,tolerance=1e-8):
    """Paired closed-triangle SAT, including coplanar edge-separation axes.

    Degenerate triangles reject rather than claim a complete geometry check.
    Positive means intersection OR boundary touch within numerical tolerance.
    """
    a,b=np.asarray(a,float),np.asarray(b,float)
    if a.shape!=b.shape or a.ndim!=3 or a.shape[1:]!=(3,3):raise ValueError('Paired Nx3x3 triangles required')
    if not np.isfinite(a).all() or not np.isfinite(b).all():raise ValueError('Nonfinite triangles')
    ea=np.roll(a,-1,axis=1)-a;eb=np.roll(b,-1,axis=1)-b
    na=np.cross(ea[:,0],ea[:,1]);nb=np.cross(eb[:,0],eb[:,1])
    if np.any(np.linalg.norm(na,axis=1)<1e-12) or np.any(np.linalg.norm(nb,axis=1)<1e-12):raise ValueError('Degenerate triangles require explicit disposition')
    axes=np.concatenate((na[:,None],nb[:,None],np.cross(ea[:,:,None],eb[:,None]).reshape(-1,9,3),np.cross(na[:,None],ea),np.cross(nb[:,None],eb)),axis=1)
    lengths=np.linalg.norm(axes,axis=2);axes=np.divide(axes,lengths[:,:,None],out=np.zeros_like(axes),where=lengths[:,:,None]>1e-12)
    # Recenter before projection to avoid world-coordinate cancellation.
    origin=a[:,0,None];pa=np.einsum('nvc,nkc->nkv',a-origin,axes);pb=np.einsum('nvc,nkc->nkv',b-origin,axes)
    separated=(pa.max(2)<pb.min(2)-tolerance)|(pb.max(2)<pa.min(2)-tolerance)
    return ~np.any(separated,axis=1)

def contact_points(a,b,tolerance=1e-7):
    """Geometric contact witnesses, including coplanar intersection polygon."""
    a,b=np.asarray(a,float),np.asarray(b,float);na=np.cross(a[1]-a[0],a[2]-a[0]);nb=np.cross(b[1]-b[0],b[2]-b[0]);na/=np.linalg.norm(na);nb/=np.linalg.norm(nb)
    if np.linalg.norm(np.cross(na,nb))<1e-9 and abs((b[0]-a[0])@na)<tolerance:
        drop=int(np.argmax(abs(na)));keep=[i for i in range(3) if i!=drop]
        intersection=shapely.Polygon(a[:,keep]).intersection(shapely.Polygon(b[:,keep]))
        coords=shapely.get_coordinates(intersection);points=np.zeros((len(coords),3));points[:,keep]=coords
        points[:,drop]=a[0,drop]-((points[:,keep]-a[0,keep])@na[keep])/na[drop]
        return points
    found=[]
    for edges,tri,n in ((a,b,nb),(b,a,na)):
        u=tri[1]-tri[0];v=tri[2]-tri[0];uu=u@u;uv=u@v;vv=v@v;den=uu*vv-uv*uv
        for p,q in zip(edges,np.roll(edges,-1,axis=0)):
            d0=(p-tri[0])@n;d1=(q-tri[0])@n
            if d0*d1>0 and min(abs(d0),abs(d1))>tolerance:continue
            points=[p,q] if abs(d0-d1)<1e-12 else [p+(q-p)*np.clip(d0/(d0-d1),0,1)]
            for hit in points:
                d=hit-tri[0];x=(vv*(d@u)-uv*(d@v))/den;y=(uu*(d@v)-uv*(d@u))/den
                if x>=-tolerance and y>=-tolerance and x+y<=1+tolerance and abs(d@n)<=tolerance:found.append(hit)
    return np.unique(np.asarray(found).reshape(-1,3),axis=0)

def classify_contact(a,b,tolerance_m=1e-5):
    """Distinguish closed-set boundary contacts from surface penetration.

    This does not invent a solid from open source faces or XY projection.
    Coplanar positive-area overlap and transverse interior/interior crossings
    require disposition. Intentional shared edges can be accepted separately.
    """
    a,b=np.asarray(a,float),np.asarray(b,float);points=contact_points(a,b)
    if not len(points):return {'classification':'SAT contact without stable point witness','point_count':0}
    na=np.cross(a[1]-a[0],a[2]-a[0]);nb=np.cross(b[1]-b[0],b[2]-b[0]);na/=np.linalg.norm(na);nb/=np.linalg.norm(nb)
    if np.linalg.norm(np.cross(na,nb))<1e-8 and abs((b[0]-a[0])@na)<1e-6:
        drop=int(np.argmax(abs(na)));keep=[i for i in range(3) if i!=drop]
        area=shapely.Polygon(a[:,keep]).intersection(shapely.Polygon(b[:,keep])).area/max(abs(na[drop]),1e-30)
        return {'classification':'coplanar positive-area overlap' if area>tolerance_m**2 else 'coplanar boundary touch','overlap_area_m2':float(area),'point_count':len(points),'witnesses':points[:4].tolist()}
    mid=points.mean(0)
    def edge_distance(tri):
        edges=np.roll(tri,-1,axis=0)-tri
        return float(np.min(np.linalg.norm(np.cross(edges,mid-tri),axis=1)/np.linalg.norm(edges,axis=1)))
    da,db=edge_distance(a),edge_distance(b)
    label='transverse interior/interior crossing' if min(da,db)>tolerance_m else 'edge/face T-contact' if max(da,db)>tolerance_m else 'shared boundary contact'
    return {'classification':label,'point_count':len(points),'midpoint_distance_from_triangle_edges_m':[da,db],'witnesses':points[:4].tolist()}

def root_heights(points,root_z,root_frame=None):
    p=np.asarray(points,float).reshape(-1,3)
    if root_frame is None:return p[:,2]-root_z
    return ((p-root_frame['position'])@np.linalg.inv(np.asarray(root_frame['rotationMatrix']).reshape(3,3)))[:,2]

class TerrainIndex:
    @classmethod
    def from_surface_registry(cls,registry,*,branch_ids,purpose='clearance'):
        """Finite semantic adapter; the XY tree only accelerates 3D queries."""
        patches=[]
        for branch in sorted(set(branch_ids)):
            patches.extend(registry.select(branch_id=branch,purpose=purpose))
        if not patches:raise ValueError('No finite surfaces with the requested semantic disposition')
        q=np.concatenate([p.triangles for p in patches])
        result=cls(q.reshape(-1,3),np.arange(len(q)*3).reshape(-1,3))
        result.semantic_surface_rows=[{'surface_id':p.surface_id,'branch_id':p.branch_id,
            'source_facet_id':int(i),'consumer':p.consumer}for p in patches for i in p.facet_ids]
        result.semantic_contract_sha256=registry.contract()['contract_sha256']
        return result
    """Actual serialized triangle authority, not a reconstruction function."""
    def __init__(self,vertices,triangles):
        self.tri=np.asarray(vertices,float)[np.asarray(triangles,int)]
        if self.tri.ndim!=3 or self.tri.shape[1:]!=(3,3) or not np.isfinite(self.tri).all():raise ValueError('Invalid terrain triangles')
        self.low=self.tri.min(1);self.high=self.tri.max(1)
        self.boxes=shapely.box(self.low[:,0],self.low[:,1],self.high[:,0],self.high[:,1]);self.tree=shapely.STRtree(self.boxes)
        self.polys=shapely.polygons(self.tri[:,:,:2])
    @classmethod
    def from_npz(cls,path):
        with np.load(path) as a:return cls(a['vertices'],a['triangles'])
    def bounds_candidates(self,bounds):
        b=np.asarray(bounds,float)
        return self.tree.query(shapely.box(*b[0,:2],*b[1,:2]))
    def sample(self,points):
        """All XY-qualified surface heights; preserves multi-valued surfaces."""
        p=np.asarray(points,float);pairs=self.tree.query(shapely.points(p[:,:2]));result=[[] for _ in p]
        if not len(pairs[0]):return result
        i,j=pairs;tri=self.tri[j];u=tri[:,1,:2]-tri[:,0,:2];v=tri[:,2,:2]-tri[:,0,:2];d=p[i,:2]-tri[:,0,:2]
        den=u[:,0]*v[:,1]-u[:,1]*v[:,0];valid=abs(den)>1e-12
        x=np.divide(d[:,0]*v[:,1]-d[:,1]*v[:,0],den,out=np.zeros_like(den),where=valid);y=np.divide(u[:,0]*d[:,1]-u[:,1]*d[:,0],den,out=np.zeros_like(den),where=valid)
        valid&=(x>=-1e-9)&(y>=-1e-9)&(x+y<=1+1e-9)
        z=tri[:,0,2]+x*(tri[:,1,2]-tri[:,0,2])+y*(tri[:,2,2]-tri[:,0,2])
        for qi,tj,height in zip(i[valid],j[valid],z[valid]):result[qi].append((int(tj),float(height)))
        return result
    def compare_triangles(self,source,root_z=None,root_band=.15,burial_screen=True,root_frame=None,include_all_pairs=False):
        source=np.asarray(source,float)
        low=source.min(1);high=source.max(1)
        pairs=self.tree.query(shapely.box(low[:,0],low[:,1],high[:,0],high[:,1]));raw=len(pairs[0])
        if raw:
            i,j=pairs
            mask=(self.high[j,2]>=low[i,2]-1e-8)&(self.low[j,2]<=high[i,2]+1e-8)
            pairs=pairs[:,mask]
        hits=[];degenerate=0
        for first in range(0,len(pairs[0]),4096):
            i,j=pairs[:,first:first+4096];a=source[i];b=self.tri[j]
            good=(np.linalg.norm(np.cross(a[:,1]-a[:,0],a[:,2]-a[:,0]),axis=1)>1e-12)&(np.linalg.norm(np.cross(b[:,1]-b[:,0],b[:,2]-b[:,0]),axis=1)>1e-12)
            degenerate+=int((~good).sum());i,j=i[good],j[good]
            yes=triangle_contacts(source[i],self.tri[j]) if len(i) else []
            hits.extend((int(x),int(y)) for x,y in zip(i[yes],j[yes]))
        # A terrain sheet may completely bury a small object without crossing
        # its surface. Actual vertices + facet centroids provide an explicit
        # sampling screen, not proof of solid containment.
        points=np.unique(np.concatenate((source.reshape(-1,3),source.mean(1))),axis=0) if burial_screen else np.empty((0,3))
        samples=self.sample(points);depths=[]
        for p,values in zip(points,samples):
            for j,z in values:
                if z-p[2]>.10:depths.append({'point':p.tolist(),'terrain_triangle':j,'depth_m':float(z-p[2])})
        above=[];witnesses=[]
        if root_z is not None:
            for i,j in hits:
                contact=contact_points(source[i],self.tri[j])
                # Original Forest instances may be pitched/rolled. A world-Z
                # threshold wrongly calls their uphill root edges canopy.
                heights=root_heights(contact,root_z,root_frame)
                if len(contact) and heights.max()>root_band:
                    k=int(np.argmax(heights));above.append((i,j));witnesses.append({'source_triangle':i,'terrain_triangle':j,'contact_point':contact[k].tolist(),'above_root_m':float(heights[k]),'height_axis':'original_plant_local_up' if root_frame is not None else 'world_vertical'})
        else:above=hits
        result={'xy_triangle_aabb_pairs':raw,'z_qualified_pairs':len(pairs[0]),'surface_contact_pairs':len(hits),
                'above_root_contact_pairs':len(above),'contact_examples':[{'source_triangle':i,'terrain_triangle':j} for i,j in hits[:12]],
                'above_root_examples':[{'source_triangle':i,'terrain_triangle':j} for i,j in above[:12]],
                'above_root_contact_witnesses':witnesses[:12],
                'maximum_contact_height_above_root_m':max((w['above_root_m'] for w in witnesses),default=0.) if root_z is not None else None,
                'burial_sample_count':len(depths),'max_burial_sample_depth_m':max([d['depth_m'] for d in depths],default=0.),'burial_examples':depths[:12],
                'above_root_burial_samples':int(np.sum(root_heights([d['point'] for d in depths],root_z,root_frame)>root_band)) if root_z is not None else None,
                'degenerate_candidate_pairs':degenerate,'root_band_m':root_band if root_z is not None else None}
        if include_all_pairs:result['all_contact_pairs']=hits
        return result

def payload_triangles(payload):
    d=parse_dae(payload);parts=[];metadata=[];line_count=0
    for inst in d['instances']:
        m=np.asarray(inst['matrix'])
        for primitive in d['geometries'][inst['geometry_id']]['primitives']:
            t=primitive['triangles'];line_count+=len(primitive.get('lines',[]))
            if len(t):
                first=sum(len(p) for p in parts);parts.append((t.reshape(-1,3)@m[:3,:3].T+m[:3,3]).reshape(-1,3,3))
                metadata.append({'first_triangle':first,'count':len(t),'node':inst.get('node_id'),'node_path':inst.get('node_path'),'geometry':inst['geometry_id'],'material_symbol':primitive.get('material'),'material_binding':inst.get('material_bindings',{}).get(primitive.get('material'))})
    if d['errors'] or d['unsupported']:raise ValueError(str(d['errors']+d['unsupported']))
    if not parts:raise ValueError('No supported source surface triangles')
    return np.concatenate(parts),{'geometry_parts':metadata,'line_segments_not_surface':line_count,'declared_detail_policy':'All instantiated source details retained; native active detail unknown'}

def source_obstacles(archive):
    """Every retained source scene consumer plus both protected finite planes."""
    refs={r['id']:r for r in load(DATA/'p35r/integrated_geometry_qa02/source_scene_geometry.json')['records']}
    rows=[]
    for member in sorted(n for n in archive.namelist() if n.endswith('/items.level.json')):
        for row in lines(archive.read(member)):
            if row.get('class')!='TSStatic':continue
            ref=refs.get(row.get('name'))
            is_plane='planar' in str(row.get('name','')).lower() or 'planar' in member.lower()
            if not ref and not is_plane:continue
            rows.append({'id':row['name'],'kind':'original_scene' if ref else 'protected_option_b_plane','record':row,'bounds_m':ref['bounds_m'] if ref else None,'provenance':ref})
    # Match finite planes by their actual prepared names even if not containing
    # a guessed role word. No source plane may disappear from scope.
    plane_rows=load(DATA/'p35/planar01/proposed_scene.json')
    if isinstance(plane_rows,dict):plane_rows=plane_rows.get('objects',plane_rows.get('scene',[]))
    names={r['id'] for r in rows}
    scene={r.get('name'):r for n in archive.namelist() if n.endswith('/items.level.json') for r in lines(archive.read(n))}
    for row in plane_rows:
        if row.get('name') in scene and row['name'] not in names:rows.append({'id':row['name'],'kind':'protected_option_b_plane','record':scene[row['name']],'bounds_m':None,'provenance':{'prepared_plane':row}})
    return rows

def audit(terrain_npz,output,environment=None):
    output=Path(output)
    if output.exists():raise ValueError('Fresh clearance output required')
    if sha(BASE)!=BASE_SHA:raise ValueError('Functional baseline changed')
    output.mkdir(parents=True);terrain=TerrainIndex.from_npz(terrain_npz)
    catalog=load(DATA/'p40/catalog01/vegetation.json');types={r['canonical_type']:r for r in catalog['types']}
    results=[];cache={};scope={'original_scene_records':0,'original_forest_placements':0,'protected_option_b_planes':0,'frozen_road':1,'generated_vegetation':0};candidate_counts={};unknown=[]
    def check(row,tri,meta):
        bounds=np.array([tri.reshape(-1,3).min(0),tri.reshape(-1,3).max(0)])
        nominated=terrain.bounds_candidates(bounds)
        if not len(nominated):return
        candidate_counts[row['kind']]=candidate_counts.get(row['kind'],0)+1
        q=terrain.compare_triangles(tri,row.get('root_z'),root_frame=row.get('root_frame'));q.update({k:v for k,v in row.items() if k!='record'});q['geometry']=meta
        if row['kind']=='protected_option_b_plane':q['interpretation']='Layered finite source plane: overlying regional terrain is not by itself a collision/visual defect; actual surface crossing separately reported'
        elif row['kind']=='original_forest':
            height=row['measured_plant_local_height_m'];ratio=q['maximum_contact_height_above_root_m']/height if height else None
            q['contact_height_fraction_of_plant_height']=ratio
            q['proposed_contact_zone']='upper_geometry_candidate' if ratio is not None and ratio>.5 else 'mid_geometry_candidate' if ratio is not None and ratio>.2 else 'root_or_low_stem_candidate'
            q['interpretation']='Actual geometry contact; height bands are review aids, not botanical labels. Preserve ordinary roots/low stems; leaf/trunk semantic and active-detail interpretation remain Unknown.'
        else:q['interpretation']='Actual all-detail surface contact or vertical burial screen; distinguish intended source-boundary contact and native detail before acceptance'
        if q['surface_contact_pairs'] or q['burial_sample_count'] or q['degenerate_candidate_pairs']:results.append(q)
    with zipfile.ZipFile(BASE) as z:
        def payload(member):
            member=member.lstrip('/')
            if member not in cache:cache[member]=payload_triangles(z.read(member))
            return cache[member]
        scene=source_obstacles(z)
        for row in scene:
            scope['original_scene_records' if row['kind']=='original_scene' else 'protected_option_b_planes']+=1
            r=row['record'];bounds=row['bounds_m']
            if bounds is not None and not len(terrain.bounds_candidates(bounds)):continue
            if r.get('hidden') is True and r.get('collisionType')=='None':continue
            try:
                tri,meta=payload(r['shapeName']);check(dict(row,collision_type=r.get('collisionType','<omitted>')),actual_points(tri.reshape(-1,3),r).reshape(-1,3,3),meta)
            except (ValueError,KeyError) as e:unknown.append({'id':row['id'],'kind':row['kind'],'reason':str(e)})
        for member in sorted(n for n in z.namelist() if n.endswith('.forest4.json')):
            for ordinal,r in enumerate(lines(z.read(member)),1):
                scope['original_forest_placements']+=1;t=types[r['type']];b=np.asarray(t['local_bounds']);corners=np.array(list(itertools.product(*zip(*b))));s=float(r['scale']);rot=np.asarray(r['rotationMatrix']).reshape(3,3)
                p=corners@rot*s+r['pos'];bounds=np.array([p.min(0),p.max(0)])
                if not len(terrain.bounds_candidates(bounds)):continue
                row={'id':member+':'+str(ordinal),'kind':'original_forest','type':r['type'],'root_z':float(r['pos'][2]),'position':r['pos'],'source_names':t['source_names'],'measured_plant_local_height_m':float(t['measured_height_m']*s),'height_denominator_axis':'original_plant_local_up','root_frame':{'position':r['pos'],'rotationMatrix':r['rotationMatrix']}}
                try:
                    tri,meta=payload(t['shape']);check(row,tri@rot*s+r['pos'],meta)
                except (ValueError,KeyError) as e:unknown.append(dict(row,reason=str(e)))
    with np.load(DATA/'p33/engineering03/haruna_akagi_3_7500_3301/geometry.npz') as road:
        check({'id':'haruna_akagi_3_7500_3301','kind':'frozen_road'},road['vertices'][road['triangles']],{'protected':'Unchanged physical deck, exact actual geometry'})
    if scope['original_scene_records']!=2354 or scope['original_forest_placements']!=69337 or scope['protected_option_b_planes']!=2:raise ValueError('Complete retained source scope mismatch: '+str(scope))
    save(output/'contacts.json',results);save(output/'unknown.json',unknown)
    summary={'schema':'nsjt-p40r-source-clearance/1','terrain':str(terrain_npz),'terrain_sha256':sha(terrain_npz),'baseline_sha256':BASE_SHA,'scope':scope,'xy_broadphase_candidates':candidate_counts,'contact_consumers':len(results),'unknown_consumers':len(unknown),'contacts_by_kind':{k:sum(r['kind']==k for r in results) for k in sorted({r['kind'] for r in results})},'above_root_consumers':sum(r['kind']=='original_forest' and r['above_root_contact_pairs']>0 for r in results),'status':'Requires attributed review' if results or unknown else 'Bounded offline screen Passed','native_active_lod':'Unknown','burial_policy':'Actual vertices and facet centroids, multi-valued terrain heights retained; not watertight solid containment proof','correction_policy':'Adjust generated terrain or generated vegetation only; original placements/geometry immutable','game_launched':False}
    save(output/'result.json',summary);return summary

def vegetation_audit(environment,terrain_npz,output):
    """Generated plants versus actual terrain and all original obstacle classes.

    Full source geometry is loaded only after conservative native-column bounds
    nominate an actual 3D candidate. New plant geometry is never substituted by
    root points for the narrow phase. Original Forest records remain separate.
    """
    output=Path(output);environment=Path(environment)
    if output.exists():raise ValueError('Fresh vegetation clearance output required')
    if sha(BASE)!=BASE_SHA:raise ValueError('Functional baseline changed')
    output.mkdir(parents=True);terrain=TerrainIndex.from_npz(terrain_npz)
    catalog=load(DATA/'p40/catalog01/vegetation.json');types={r['canonical_type']:r for r in catalog['types']}
    generated_defs=load(environment/'generated_managedItemData.json');by_shape={r['shape']:r for r in types.values()}
    obstacles=[];unknown=[];contacts=[];roots=[];scoped={'original_scene':0,'original_forest':0,'protected_option_b_plane':0,'generated':0};cache={};actual_narrow=0
    with np.load(DATA/'p33/engineering03/haruna_akagi_3_7500_3301/geometry.npz') as a:road_index=TerrainIndex(a['vertices'],a['triangles'])
    with zipfile.ZipFile(BASE) as z:
        def geometry(member):
            member=member.lstrip('/')
            if member not in cache:cache[member]=payload_triangles(z.read(member))
            return cache[member][0]
        for r in source_obstacles(z):
            scoped['original_scene' if r['kind']=='original_scene' else 'protected_option_b_plane']+=1
            row=r['record']
            if row.get('hidden') is True and row.get('collisionType')=='None':continue
            if r['bounds_m'] is None:
                tri=actual_points(geometry(row['shapeName']).reshape(-1,3),row).reshape(-1,3,3);r['bounds_m']=[tri.reshape(-1,3).min(0),tri.reshape(-1,3).max(0)]
            obstacles.append(r)
        for member in sorted(n for n in z.namelist() if n.endswith('.forest4.json')):
            for ordinal,row in enumerate(lines(z.read(member)),1):
                scoped['original_forest']+=1;t=types[row['type']];b=np.asarray(t['local_bounds']);corner=np.array(list(itertools.product(*zip(*b))));rot=np.asarray(row['rotationMatrix']).reshape(3,3);v=corner@rot*row['scale']+row['pos']
                obstacles.append({'id':member+':'+str(ordinal),'kind':'original_forest','record':row,'shape':t['shape'],'bounds_m':[v.min(0),v.max(0)]})
        lows=np.asarray([r['bounds_m'][0] for r in obstacles]);highs=np.asarray([r['bounds_m'][1] for r in obstacles]);tree=shapely.STRtree(shapely.box(lows[:,0],lows[:,1],highs[:,0],highs[:,1]))
        for member in sorted((environment/'forest').glob('*.forest4.json')):
            for ordinal,row in enumerate(lines(member.read_bytes()),1):
                scoped['generated']+=1;ident=member.name+':'+str(ordinal);definition=generated_defs[row['type']];local=geometry(definition['shapeFile']);rot=np.asarray(row['rotationMatrix']).reshape(3,3);tri=local@rot*row['scale']+row['pos'];low=tri.reshape(-1,3).min(0);high=tri.reshape(-1,3).max(0)
                ground=terrain.sample([row['pos']])[0];error=min((abs(height-row['pos'][2]) for _,height in ground),default=None)
                if error is None or error>.03:roots.append({'id':ident,'position':row['pos'],'root_error_m':error,'reason':'No actual terrain surface' if error is None else 'Root displaced from actual serialized terrain'})
                # The 3m height is a declared engineering vehicle-clearance
                # screen, not an asserted stock-car dimension or native query.
                points=np.unique(np.concatenate((tri.reshape(-1,3),tri.mean(1))),axis=0);road_samples=road_index.sample(points);envelope=[]
                for point,values in zip(points,road_samples):
                    for j,height in values:
                        if height-.05<=point[2]<=height+3.:envelope.append({'point':point.tolist(),'road_triangle':j,'height_above_road_m':float(point[2]-height)})
                if envelope:contacts.append({'generated':ident,'other':'frozen_road_vehicle_envelope','kind':'actual_geometry_road_clearance_samples','position':row['pos'],'samples':envelope[:12],'sample_count':len(envelope),'height_design_m':3.,'limitation':'Vertex/facet-centroid prism screen; exact surface intersections checked separately'})
                road_contact=road_index.compare_triangles(tri,burial_screen=False)
                if road_contact['surface_contact_pairs']:contacts.append({'generated':ident,'other':'frozen_road','kind':'actual_road_surface_intersection','position':row['pos'],'evidence':road_contact})
                # Canopy/terrain intersections above root are a separate local
                # slope screen from pointwise ground contact.
                contact=terrain.compare_triangles(tri,root_z=row['pos'][2],burial_screen=False,root_frame={'position':row['pos'],'rotationMatrix':row['rotationMatrix']})
                if contact['above_root_contact_pairs']:
                    height=float(np.ptp(tri.reshape(-1,3)[:,2]));ratio=contact['maximum_contact_height_above_root_m']/height
                    zone='upper_geometry_candidate' if ratio>.5 else 'mid_geometry_candidate' if ratio>.2 else 'root_or_low_stem_candidate'
                    contacts.append({'generated':ident,'other':'generated_terrain','kind':'terrain_above_root','position':row['pos'],'contact_height_fraction_of_plant_height':ratio,'proposed_contact_zone':zone,'evidence':contact,'interpretation':'Dimension-relative review aid only; no automatic removal of normally embedded roots/trunk bases'})
                selected=tree.query(shapely.box(*low[:2],*high[:2]));selected=selected[np.all(highs[selected]>=low-1e-8,axis=1)&np.all(lows[selected]<=high+1e-8,axis=1)]
                if not len(selected):continue
                index=TerrainIndex(tri.reshape(-1,3),np.arange(tri.size//3).reshape(-1,3))
                for i in selected:
                    obstacle=obstacles[i];r=obstacle['record'];actual_narrow+=1
                    try:
                        if obstacle['kind']=='original_forest':original=geometry(obstacle['shape'])@np.asarray(r['rotationMatrix']).reshape(3,3)*r['scale']+r['pos']
                        else:original=actual_points(geometry(r['shapeName']).reshape(-1,3),r).reshape(-1,3,3)
                        hit=index.compare_triangles(original,burial_screen=False)
                        if hit['surface_contact_pairs']:contacts.append({'generated':ident,'other':obstacle['id'],'kind':obstacle['kind'],'position':row['pos'],'evidence':hit})
                    except (ValueError,KeyError) as e:unknown.append({'generated':ident,'other':obstacle['id'],'reason':str(e)})
    if scoped['original_scene']!=2354 or scoped['original_forest']!=69337 or scoped['protected_option_b_plane']!=2:raise ValueError('Incomplete original vegetation clearance scope')
    summary={'schema':'nsjt-p40r-generated-vegetation-clearance/1','terrain_sha256':sha(terrain_npz),'environment_manifest_sha256':sha(environment/'manifest.json'),'scope':scoped,'actual_narrow_phase_pairs':actual_narrow,'contact_records':len(contacts),'root_failures':len(roots),'unknown':len(unknown),'contact_zone_counts':{k:sum(r.get('proposed_contact_zone')==k for r in contacts) for k in ('root_or_low_stem_candidate','mid_geometry_candidate','upper_geometry_candidate')},'status':'Requires attributed root/stem/canopy review' if contacts or roots or unknown else 'Bounded offline screen Passed','native_active_lod':'Unknown','root_band_policy':'0.15m contact screen; dimension-relative0.2/0.5height bins are proposals, not inferred botanical semantics or acceptance thresholds','source_changed':False,'game_launched':False}
    save(output/'contacts.json',contacts);save(output/'root_failures.json',roots);save(output/'unknown.json',unknown);save(output/'result.json',summary);return summary

if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--terrain',type=Path,required=True);p.add_argument('--output',type=Path,required=True);p.add_argument('--environment',type=Path);a=p.parse_args();print(json.dumps(vegetation_audit(a.environment,a.terrain,a.output) if a.environment else audit(a.terrain,a.output)))
