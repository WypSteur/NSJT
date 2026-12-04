"""Source-qualified exposed boundary constraints, never a native LOD selector.

Only source-equivalent geometry from the pinned accepted world is inspected.
Generated foundation heights are diagnostic history, not successor constraints.
"""
from __future__ import annotations
import argparse, hashlib, json, re, zipfile
from pathlib import Path
import numpy as np
import shapely
from shapely.geometry import LineString, Point, shape, mapping
from scipy.spatial import cKDTree
from p1_geometry import parse_dae
from p35ri_geometry_qa import actual_points, boundary_segments
from p40_context import BASE, BASE_SHA, DATA, CANDIDATE, load, save, sha, lines

DEFAULT_CONTEXT=DATA/'p40/context01/context.json'
DEFAULT_CONFLICTS=DATA/'p40/source_conflicts02/source_boundary_conflicts.json'

def segment_projection(xy, segments):
    """Exact nearest segment foot; returns gap, world foot and segment index.

    Equal-distance segments at different heights are explicit via alternatives;
    selecting the convenient height is deliberately left to a caller's policy.
    """
    xy=np.asarray(xy,float).reshape(-1,2);s=np.asarray(segments,float).reshape(-1,2,3)
    if not len(s):raise ValueError('Nonempty 3D source constraints required')
    tree=shapely.STRtree(shapely.linestrings(s[:,:,:2]))
    pairs=tree.query_nearest(shapely.points(xy),all_matches=True)
    gap=np.full(len(xy),np.inf);foot=np.full((len(xy),3),np.nan);ix=np.full(len(xy),-1,int);alts=[[]for _ in xy]
    for qi,si in pairs.T:
        a,b=s[si];d=b-a;den=d[:2]@d[:2]
        if den<1e-18:continue
        t=np.clip((xy[qi]-a[:2])@d[:2]/den,0,1);p=a+t*d;dist=np.linalg.norm(xy[qi]-p[:2])
        alts[qi].append({'segment':int(si),'z':float(p[2]),'distance_m':float(dist)})
        if dist<gap[qi]:gap[qi]=dist;foot[qi]=p;ix[qi]=si
    return {'distance':gap,'foot':foot,'index':ix,'alternatives':alts}

def first_hit_projection(xy,selected_segments,xy_tolerance_m=1e-5,height_tolerance_m=.10):
    """Deterministic nearest selected contour, upper ownership at same XY.

    Co-located original cliff branches use the first vertical hit. Equidistant
    distinct XY feet with incompatible heights remain ambiguous, rather than
    accepting STRtree insertion order as a landscape design decision.
    """
    xy=np.asarray(xy,float).reshape(-1,2);s=np.asarray(selected_segments,float)
    out=segment_projection(xy,s);tree=shapely.STRtree(shapely.linestrings(s[:,:,:2]));ambiguous=np.zeros(len(xy),bool)
    alternatives=[]
    for j,p in enumerate(xy):
        candidate=[]
        for i in tree.query(Point(p),predicate='dwithin',distance=float(out['distance'][j]+xy_tolerance_m)):
            a,b=s[i];d=b-a;u=np.clip((p-a[:2])@d[:2]/max(d[:2]@d[:2],1e-30),0,1);foot=a+u*d
            if np.linalg.norm(foot[:2]-p)<=out['distance'][j]+xy_tolerance_m:candidate.append((int(i),foot))
        if not candidate:alternatives.append([]);continue
        near_foot=out['foot'][j,:2];same=[q for q in candidate if np.linalg.norm(q[1][:2]-near_foot)<=xy_tolerance_m]
        chosen=max(same,key=lambda q:(float(q[1][2]),-q[0]))
        out['index'][j]=chosen[0];out['foot'][j]=chosen[1]
        ambiguous[j]=any(np.linalg.norm(q[1][:2]-chosen[1][:2])>xy_tolerance_m and abs(q[1][2]-chosen[1][2])>height_tolerance_m for q in candidate)
        alternatives.append([{'segment':q[0],'world_foot':q[1].tolist()}for q in sorted(candidate,key=lambda q:q[0])])
    out['ambiguous_distinct_xy_feet']=ambiguous;out['qualified_alternatives']=alternatives
    return out

def coincident_height_conflicts(segments, tolerance_xy=1e-5, tolerance_z=.10):
    """Find endpoint coincidences carrying incompatible source heights."""
    s=np.asarray(segments,float).reshape(-1,2,3);v=s.reshape(-1,3)
    if not len(v):return []
    pairs=sorted(cKDTree(v[:,:2]).query_pairs(tolerance_xy));out=[]
    for a,b in pairs:
        if abs(v[a,2]-v[b,2])>tolerance_z:
            out.append({'segment_a':a//2,'end_a':a%2,'segment_b':b//2,'end_b':b%2,
                        'xy_gap_m':float(np.linalg.norm(v[a,:2]-v[b,:2])),
                        'height_difference_m':float(v[a,2]-v[b,2]),'xyz_a':v[a].tolist(),'xyz_b':v[b].tolist()})
    return out

def upper_exterior_constraints(segments, ledger, source_triangles, tolerance_m=1e-5):
    """First actual +Z vertical-ray surface, geometrically visible from above.

    This is explicit generated-terrain interface ownership, not native LOD or
    native material visibility. All lower branches are retained in disposition.
    Original facet projections split intervals; competing plane intersections
    split them further, so a hidden lower segment cannot survive a midpoint-only
    test. Original vertical-cliff upper rims are separate valid 3D first hits;
    downward-only first hits remain unresolved rather than adopted.
    """
    tri=np.asarray(source_triangles,float);polys=shapely.polygons(tri[:,:,:2]);valid=np.abs(shapely.area(polys))>1e-10
    polys=polys[valid];tri_indices=np.flatnonzero(valid);tree=shapely.STRtree(polys)
    normal=np.cross(tri[:,1]-tri[:,0],tri[:,2]-tri[:,0]);normal/=np.maximum(np.linalg.norm(normal,axis=1)[:,None],1e-30)
    raw_segments=np.asarray(segments,float);edge_tree=shapely.STRtree(shapely.linestrings(raw_segments[:,:,:2]))
    selected=[];selected_ledger=[];disposition=[]
    for si,s in enumerate(raw_segments):
        a,b=s;d=b-a;den=d[:2]@d[:2];line=LineString(s[:,:2]);candidates=[];cuts=[0.,1.]
        # The edge belongs to its source facet by construction. GEOS exact
        # predicates may miss that same edge after affine float roundoff; retain
        # this proven parent rather than inventing a neighboring replacement.
        parent=ledger[si].get('source_facet_index')
        if parent is not None:
            candidates.append((0.,1.,float(a[2]),float(d[2]),int(parent),True))
        # A vertical original cliff has a legitimate upper rim even though its
        # XY facet has zero area. Intersect the actual 3D contour edges too;
        # their upper hull is the first vertical-ray intersection of that cliff.
        for ei in edge_tree.query(line,predicate='dwithin',distance=tolerance_m):
            edge=raw_segments[ei];projected=(edge[:,:2]-a[:2])@d[:2]/den
            offset=edge[:,:2]-(a[:2]+projected[:,None]*d[:2])
            if np.max(np.linalg.norm(offset,axis=1))>tolerance_m:continue
            e0,e1=projected
            if abs(e1-e0)<1e-12:continue
            lo=max(0.,min(e0,e1));hi=min(1.,max(e0,e1))
            if hi-lo<1e-10:continue
            slope=(edge[1,2]-edge[0,2])/(e1-e0);intercept=edge[0,2]-e0*slope
            ti=ledger[ei].get('source_facet_index')
            if ti is None:continue
            candidates.append((float(lo),float(hi),float(intercept),float(slope),int(ti),True));cuts.extend((lo,hi))
        # Tolerant geometric broad phase plus analytic barycentric clipping:
        # coincident transformed edges can differ by sub-nanometre XY roundoff.
        for li in tree.query(line,predicate='dwithin',distance=tolerance_m):
            ti=int(tri_indices[li]);t=tri[ti];mat=np.column_stack((t[1,:2]-t[0,:2],t[2,:2]-t[0,:2]))
            # z(u)=offset + slope*u on the current contour segment.
            bc0=np.linalg.solve(mat,a[:2]-t[0,:2]);bcd=np.linalg.solve(mat,d[:2]);dz=t[1:,2]-t[0,2]
            z0=float(t[0,2]+bc0@dz);zs=float(bcd@dz)
            weights0=np.r_[1-bc0.sum(),bc0];weightsd=np.r_[-bcd.sum(),bcd]
            edges=t[[1,2,0],:2]-t[[2,0,1],:2]
            alt=np.abs(np.linalg.det(mat))/np.linalg.norm(edges,axis=1)
            lo,hi=0.,1.
            for w,wd,h in zip(weights0,weightsd,alt):
                # Bound barycentric extrapolation too: near-vertical sliver
                # facets must not extrapolate their huge Z gradient across a
                # 1e-5m XY neighborhood and falsely occlude a real upper edge.
                threshold=-min(tolerance_m/max(h,1e-15),1e-8)
                if abs(wd)<1e-14:
                    if w<threshold:lo,hi=1.,0.;break
                elif wd>0:lo=max(lo,(threshold-w)/wd)
                else:hi=min(hi,(threshold-w)/wd)
            if hi-lo<1e-10:continue
            candidates.append((lo,hi,z0,zs,ti,False));cuts.extend((lo,hi))
        for j,c1 in enumerate(candidates):
            for c2 in candidates[j+1:]:
                lo=max(c1[0],c2[0]);hi=min(c1[1],c2[1]);diff=c1[3]-c2[3]
                if hi<=lo or abs(diff)<1e-12:continue
                crossing=(c2[2]-c1[2])/diff
                if lo<crossing<hi:cuts.append(crossing)
        cuts=np.unique(np.round(cuts,12))
        for lo,hi in zip(cuts[:-1],cuts[1:]):
            if (hi-lo)*np.sqrt(den)<1e-5:continue
            mid=(lo+hi)/2;hits=[v for v in candidates if v[0]-1e-10<=mid<=v[1]+1e-10]
            source_z=a[2]+mid*d[2];outseg=np.stack((a+lo*d,a+hi*d));reason='Unresolved: no nondegenerate source facet vertical-ray interval'
            if hits:
                top=max(h[2]+mid*h[3]for h in hits);first=[h for h in hits if abs(h[2]+mid*h[3]-top)<=tolerance_m]
                upward=[h for h in first if normal[h[4],2]>1e-6]
                vertical_rims=[h for h in first if h[5]and abs(normal[h[4],2])<=1e-6]
                if top-source_z>tolerance_m:reason='Lower original branch retained; occluded by higher actual source facet in vertical +Z view'
                elif not upward and not vertical_rims:reason='Unresolved: first vertical-ray surface has no upward-facing facet or original vertical-cliff upper rim'
                elif abs(top-source_z)<=tolerance_m:
                    reason='Selected: first vertical-ray source surface with upward facet or actual vertical-cliff upper rim'
                    selected.append(outseg);selected_ledger.append({**ledger[si],'raw_constraint_index':si,'interval':[float(lo),float(hi)],'vertical_ray_source_facets':[h[4]for h in first],
                        'upward_facet_normals':[normal[h[4]].tolist()for h in upward],'original_vertical_cliff_facets':[h[4]for h in vertical_rims],'ownership':'Geometric first vertical-ray interface, including original vertical cliff upper rims; not native active LOD selection'})
                else:reason='Unresolved: contour edge lies above actual intersected source facet'
            disposition.append({'raw_constraint_index':si,'interval':[float(lo),float(hi)],'segment_world_xyz':outseg.tolist(),'disposition':reason,'geometric_first_hit_z_m':float(top)if hits else None,'original_source_retained':True})
    # Identical shared edges have one terrain constraint, all provenances retained.
    unique={};out=[];records=[]
    for s,r in zip(selected,selected_ledger):
        key=tuple(sorted(tuple(np.round(v,7))for v in s))
        if key in unique:records[unique[key]]['equivalent_provenance'].append(r)
        else:unique[key]=len(out);out.append(s);records.append({**r,'equivalent_provenance':[]})
    return np.asarray(out,float).reshape(-1,2,3),records,disposition

def group_conflicts(conflicts, distance_m=250.):
    """Deterministic spatial connected components, source-stage separated."""
    n=len(conflicts);p=np.asarray([c['point_world_xyz_m'][:2]for c in conflicts]);parent=list(range(n))
    def find(i):
        while parent[i]!=i:parent[i]=parent[parent[i]];i=parent[i]
        return i
    if n:
        for a,b in sorted(cKDTree(p).query_pairs(distance_m)):
            if conflicts[a]['source_consumer']['stage']==conflicts[b]['source_consumer']['stage']:
                ra,rb=find(a),find(b);parent[max(ra,rb)]=min(ra,rb)
    groups={}
    for i in range(n):groups.setdefault(find(i),[]).append(i)
    return [groups[k]for k in sorted(groups)]

def _lines(g):
    if g.is_empty:return []
    if g.geom_type=='LineString':return [g]
    return [s for q in getattr(g,'geoms',[])for s in _lines(q)]

def exposed_constraints(segments, exterior, tolerance=1e-6):
    """Clip source 3D edge segments to actual projected union boundary.

    Z is interpolated solely on each original 3D segment. No mesh midpoint,
    all-LOD height minimum, old foundation height or native-active guess is used.
    """
    selected=[];parents=[]
    band=exterior.buffer(tolerance)
    raw=np.asarray(segments,float)
    # A closed mountain has a projected silhouette even without open 3D edges.
    # All actual facet edges are screened, not merely count-one topology edges.
    possible=np.flatnonzero(shapely.intersects(shapely.linestrings(raw[:,:,:2]),band))
    for i in possible:
        s=raw[i]
        a,b=s;d=b-a;den=d[:2]@d[:2]
        if den<1e-18:continue
        for g in _lines(LineString(s[:,:2]).intersection(band)):
            points=np.asarray(g.coords)[[0,-1],:2]
            if np.linalg.norm(points[1]-points[0])<min(tolerance*4,1e-5):continue
            t=np.clip((points-a[:2])@d[:2]/den,0,1)
            selected.append(a+t[:,None]*d);parents.append(i)
    return np.asarray(selected,float).reshape(-1,2,3),np.asarray(parents,int)

def load_constraints(context):
    """Return (source segments Nx2x3, ledger); use prepared artifact if supplied.

    The returned surfaces do not include replaceable landscape03. Ambiguous
    projected source heights remain independent entries and must be screened.
    """
    c=load(context)if isinstance(context,(str,Path))else context
    if c.get('source_constraints_npz'):
        p=Path(c['source_constraints_npz']);s=np.load(p)['segments']
        return s,load(p.with_name(c.get('source_constraints_ledger','constraint_ledger.json')))
    p=Path(c['boundary_npz']);tri=np.load(p)['source_triangles']
    all_s=tri[:,[[0,1],[1,2],[2,0]],:].reshape(-1,2,3)
    geo=load(c['protected_geojson']);g=shapely.union_all([shape(f['geometry'])for f in geo['features']if f['properties']['role']=='source_ground'])
    seg,ix=exposed_constraints(all_s,g.boundary)
    source_ledger=load(p.parent/'source_boundary_ledger.json');owners=[]
    for r in source_ledger:owners.extend([r]*r['triangles'])
    ledger=[{'source_facet_index':int(k//3),'facet_edge_index':int(k%3),'source_consumer':owners[k//3],'selection':'Actual facet edge on exposed projected-union contour, including closed-source silhouettes; source heights retained independently'}for k in ix]
    return seg,ledger

def _facet_projection(point,tri):
    poly=shapely.Polygon(tri[:,:2]);q=shapely.nearest_points(Point(point[:2]),poly)[1]
    xy=np.array(q.coords[0]);a,b,c=tri
    mat=np.column_stack((b[:2]-a[:2],c[:2]-a[:2]));det=np.linalg.det(mat)
    if abs(det)<1e-12:return None
    u,v=np.linalg.solve(mat,xy-a[:2]);return np.r_[xy,a[2]+u*(b[2]-a[2])+v*(c[2]-a[2])]

def build(output,context=DEFAULT_CONTEXT,conflicts_path=DEFAULT_CONFLICTS,group_distance_m=250.):
    output=Path(output)
    if output.exists():raise ValueError('Fresh versioned boundary output required')
    if sha(BASE)!=BASE_SHA:raise ValueError('Accepted world hash mismatch')
    c=load(context)if isinstance(context,(str,Path))else context
    old=load(conflicts_path);cs=old['conflicts'];segments,ledger=load_constraints(c)
    source_tri=np.load(c['boundary_npz'])['source_triangles']
    upper,upper_ledger,branch_disposition=upper_exterior_constraints(segments,ledger,source_tri)
    frames=load(CANDIDATE)['frames'];cross=np.asarray([f['cross_section']for f in frames]);road_edges=np.concatenate([np.stack((cross[:-1,i],cross[1:,i]),axis=1)for i in(0,-1)])
    road=segment_projection([v['point_world_xyz_m'][:2]for v in cs],road_edges)
    boundary=segment_projection([v['point_world_xyz_m'][:2]for v in cs],segments)
    source_ledger=load(Path(c['boundary_npz']).parent/'source_boundary_ledger.json')
    offsets={};n=0
    for r in source_ledger:offsets[r['id']]=n;n+=r['triangles']
    scene={r['name']:r for r in []};details={};facet_refs={}
    with zipfile.ZipFile(BASE)as z:
        scene={r['name']:r for name in z.namelist()if name.endswith('/items.level.json')for r in lines(z.read(name))if 'name'in r}
        for sid in sorted({v['source_consumer']['id']for v in cs}):
            r=next(r for r in source_ledger if r['id']==sid);p=parse_dae(z.read(r['canonical_member']))
            if p['errors']or p['unsupported']:raise ValueError('Source parser not complete')
            instances=[];cursor=0
            for inst in p['instances']:
                triangles=[];refs=[]
                for pi,prim in enumerate(p['geometries'][inst['geometry_id']]['primitives']):
                    t=prim['triangles'];m=np.asarray(inst['matrix']);world=actual_points((t.reshape(-1,3)@m[:3,:3].T+m[:3,3]),scene[sid]).reshape(-1,3,3)
                    triangles.extend(world);refs.extend({'geometry_id':inst['geometry_id'],'node_path':inst['node_path'],'primitive_index':pi,'triangle_within_primitive':ti,'primitive_material':prim['material']}for ti in range(len(t)))
                names=inst['node_path'];suffixes=[{'node_name':s,'numeric_suffix':int(re.search(r'(-?\d+)$',s).group(1))}for s in names if re.search(r'(-?\d+)$',s)]
                instances.append({'node_path':names,'geometry_id':inst['geometry_id'],'triangles':len(triangles),'name_numeric_suffixes':suffixes})
                for j,(tri,ref)in enumerate(zip(triangles,refs)):facet_refs[(sid,cursor+j)]=(tri,ref)
                cursor+=len(triangles)
            details[sid]={'instances':instances,'instance_count':len(instances),'source_flags':{k:scene[sid][k]for k in ('hidden','isRenderEnabled','collisionType','rotationMatrix','scale','position')if k in scene[sid]},'active_native_detail':'Unknown; one declared geometry instance is not competing instantiated LOD geometry'}
    enriched=[]
    for i,v in enumerate(cs):
        row=dict(v);sid=v['source_consumer']['id'];ti=v['source_triangle_index']-offsets[sid];tri,ref=facet_refs[(sid,ti)]
        if not np.allclose(tri,v['source_triangle_world_xyz_m'],atol=1e-8,rtol=0):raise ValueError('Original facet provenance/order mismatch')
        normal=np.cross(tri[1]-tri[0],tri[2]-tri[0]);normal/=np.linalg.norm(normal)
        row.update({'sample_id':f'p40r_boundary_sample_{v["generated_vertex"]}','declared_geometry':ref,'source_facet_normal':normal.tolist(),
                    'road_edge_xy_distance_m':float(road['distance'][i]),'nearest_road_edge_xyz':road['foot'][i].tolist(),
                    'source_to_road_vertical_difference_m':float(road['foot'][i,2]-v['source_surface_z_m']),
                    'exposed_boundary_nearest_distance_m':float(boundary['distance'][i]),'exposed_boundary_alternatives':boundary['alternatives'][i],
                    'old_foundation_reconstruction_authorized':True,'native_visibility':'Unknown','native_collision_consequence':'Unknown'})
        enriched.append(row)
    regions=[]
    for inds in group_conflicts(enriched,group_distance_m):
        rows=[enriched[i]for i in inds];xy=np.asarray([r['point_world_xyz_m']for r in rows]);sid=sorted(set(r['source_consumer']['id']for r in rows)); rid='p40r_region_'+hashlib.sha256('|'.join(sorted(r['sample_id']for r in rows)).encode()).hexdigest()[:12]
        regions.append({'id':rid,'sample_ids':[r['sample_id']for r in rows],'stage':rows[0]['source_consumer']['stage'],'sample_count':len(rows),'source_consumers':sid,'bounds_xyz_m':[xy.min(0).tolist(),xy.max(0).tolist()],
                        'old_foundation_coincident_samples':sum(r['frozen_foundation_boundary_gap_m']<1e-5 for r in rows),
                        'minimum_road_edge_xy_distance_m':min(r['road_edge_xy_distance_m']for r in rows),'maximum_old_height_residual_m':max(abs(r['height_difference_m'])for r in rows),
                        'proposed_disposition':'Remove old generated-only foundation constraint; rebuild against source-qualified exposed edges and frozen physical road. Source multivalue checks remain mandatory.',
                        'potential_visual_exposure':'Source perimeter, not native visibility proof','collision_policy':'No original collision change; successor terrain needs actual intersection/clearance QA'})
    incompatible=coincident_height_conflicts(segments)
    output.mkdir(parents=True)
    np.savez_compressed(output/'source_constraints.npz',segments=segments,road_edges=road_edges)
    np.savez_compressed(output/'upper_exterior_constraints.npz',segments=upper,road_edges=road_edges)
    save(output/'upper_exterior_ledger.json',upper_ledger)
    save(output/'source_branch_disposition.json',branch_disposition)
    save(output/'constraint_ledger.json',ledger)
    save(output/'conflict_regions.json',{'schema':'nsjt-p40r-boundary-regions/1','groups':regions,'samples':enriched,'source_details':details,'grouping_distance_m':group_distance_m,'source_original_changed':False,'old_foundation_constraints_removed':True})
    save(output/'coincident_source_heights.json',{'count':len(incompatible),'conflicts':incompatible,'policy':'Do not collapse different original Z values to one convenient height. Use declared surface ownership / local 3D treatment or explicit unresolved status.'})
    upper_conflicts=coincident_height_conflicts(upper)
    save(output/'upper_exterior_coincidences.json',{'count':len(upper_conflicts),'conflicts':upper_conflicts})
    report={'schema':'nsjt-p40r-source-constraints/1','samples':len(cs),'regions':len(regions),'source_segments':len(segments),'coincident_source_height_conflicts':len(incompatible),'consumer_details':details,
            'upper_exterior_segments':len(upper),'upper_exterior_coincident_heights':len(upper_conflicts),'branch_disposition_counts':{k:sum(r['disposition']==k for r in branch_disposition)for k in sorted(set(r['disposition']for r in branch_disposition))},
            'native_authorized':False,'original_foundation_preserved_as_history':True,'old_foundation_in_successor_constraints':False,'active_native_LOD_claimed':False,
            'input_hashes':{str(p):sha(p)for p in(BASE,CANDIDATE,Path(conflicts_path),Path(c['boundary_npz']),Path(c['protected_geojson']))},
            'artifact_hashes':{p.name:sha(p)for p in sorted(output.iterdir())if p.is_file()}}
    save(output/'manifest.json',report)
    return report

def scope_report(output,prepared,coverage_path,planes_path,context=DEFAULT_CONTEXT):
    """Quantify actual successor-domain involvement without discarding history."""
    output=Path(output);prepared=Path(prepared)
    if output.exists():raise ValueError('Fresh scoped boundary output required')
    c=load(context);geo=load(c['protected_geojson']);coverage=shape(load(coverage_path))
    masks=[shape(f['geometry'])for f in geo['features']if f['properties']['role']in('source_ground','road_lane')]
    plane_tri=np.load(planes_path)['triangles'];masks.append(shapely.union_all(shapely.polygons(plane_tri[:,:,:2])))
    domain=coverage.buffer(.081).difference(shapely.union_all(masks));band=domain.boundary.buffer(.01)
    seg=np.load(prepared/'upper_exterior_constraints.npz')['segments'];records=load(prepared/'upper_exterior_ledger.json')
    clipped,parent=exposed_constraints(seg,domain.boundary,tolerance=.01)
    cs=load(prepared/'upper_exterior_coincidences.json')['conflicts']
    active=[r for r in cs if domain.boundary.distance(Point(r['xyz_a'][:2]))<.01]
    branches=load(prepared/'source_branch_disposition.json')
    unresolved=[r for r in branches if r['disposition'].startswith('Unresolved')and LineString(np.array(r['segment_world_xyz'])[:,:2]).intersection(band).length>1e-5]
    samples=[]
    for r in load(prepared/'conflict_regions.json')['samples']:
        samples.append({**r,'successor_domain_xy_distance_m':float(domain.distance(Point(r['point_world_xyz_m'][:2]))),
                        'successor_domain_boundary_distance_m':float(domain.boundary.distance(Point(r['point_world_xyz_m'][:2]))),
                        'successor_disposition':'Old generated foundation constraint removed. Geometric first-hit upper source contour retained; successor actual triangle seam/clearance review required.'})
    groups=group_conflicts([{'point_world_xyz_m':r['xyz_a'],'source_consumer':{'stage':records[r['segment_a']]['source_consumer']['stage']}}for r in active],250)
    report={'schema':'nsjt-p40r-source-boundary-scope/1','prepared_boundary':str(prepared),'domain_area_m2':float(domain.area),'source_constraints_active':len(clipped),
        'global_endpoint_pair_events':len(cs),'active_endpoint_pair_events':len(active),'active_distinct_xy_rounded_mm':len(set(tuple(np.round(r['xyz_a'][:2],3))for r in active)),
        'active_hard_edge_groups':[[active[i]for i in g]for g in groups],'active_unresolved_branches':unresolved,'samples':samples,
        'policy':'Original projected-source upper exterior + original vertical-cliff upper rims own generated terrain interfaces. Lower originals retain source disposition. Authored cliff branch height discontinuities require local3Dgenerated collars/actual seam analysis; not identical-normal matching.',
        'mandatory_followup':f'Evaluate actual successor triangles at {len(set(tuple(np.round(r["xyz_a"][:2],3))for r in active))} active different-height source joins; do not claim heightfield closure solely from selected upper endpoints or assume every join is an authored cliff.',
        'input_hashes':{str(p):sha(p)for p in(prepared/'upper_exterior_constraints.npz',prepared/'source_branch_disposition.json',Path(coverage_path),Path(planes_path),Path(c['protected_geojson']))}}
    output.mkdir(parents=True);np.savez_compressed(output/'active_constraints.npz',segments=clipped)
    save(output/'active_constraint_ledger.json',[{**records[k],'prepared_constraint_index':int(k)}for k in parent])
    save(output/'domain.geojson',mapping(domain));save(output/'scope.json',report)
    return report

def repair_source_cliff_fans(vertices,triangles,source_segments,source_triangles,road_lane,
                            *,xy_tolerance_m=1e-4,height_screen_m=.1,maximum_cliff_height_m=50.,
                            maximum_fan_reach_m=128.,policy=None):
    """Generated-only topological collar at an actual original cliff endpoint.

    Requires a proven original vertical facet spanning both branch heights and
    one simple open generated triangle fan. A duplicate XY vertex carries each
    source height; a 3D transition face joins them along an existing fan spoke.
    This explicitly continues an authored hard cliff, never invents a generic
    retaining wall or attempts to fake a heightfield. Every refusal is returned.
    The caller must independently verify source/scenery intersections, visual
    exposure and collision suitability of the resulting actual geometry.
    """
    if policy!='continue_verified_source_cliff':raise ValueError('Explicit verified-source-cliff continuation policy required')
    v=np.asarray(vertices,float).copy();t=np.asarray(triangles,int).copy();s=np.asarray(source_segments,float)
    st=np.asarray(source_triangles,float);norm=np.cross(st[:,1]-st[:,0],st[:,2]-st[:,0]);length=np.linalg.norm(norm,axis=1)
    vertical=(length>1e-10)&(np.abs(norm[:,2])/np.maximum(length,1e-30)<1e-6)
    vtri=st[vertical];proxy=shapely.linestrings(vtri[:,:,:2]);vtree=shapely.STRtree(proxy)
    events=coincident_height_conflicts(s,xy_tolerance_m,height_screen_m);points={tuple(np.round(r['xyz_a'][:2],4)):np.array(r['xyz_a'][:2])for r in events}
    reports=[];extra=[];xy_tree=cKDTree(v[:,:2])
    for key,p in sorted(points.items()):
        gap,vi=xy_tree.query(p);record={'source_corner_xy':p.tolist(),'generated_vertex':int(vi),'generated_vertex_xy_gap_m':float(gap),'status':'Refused'}
        if gap>xy_tolerance_m:record['reason']='No exact generated source-boundary corner';reports.append(record);continue
        incident=np.flatnonzero(np.any(t==vi,axis=1));adj={}
        for fi in incident:
            a,b=[int(x)for x in t[fi]if x!=vi]
            adj.setdefault(a,[]).append((b,int(fi)));adj.setdefault(b,[]).append((a,int(fi)))
        ends=sorted(k for k in adj if len(adj[k])==1)
        if len(ends)!=2 or any(len(x)>2 for x in adj.values()):record['reason']='Generated corner is not one simple boundary fan';reports.append(record);continue
        chain=[ends[0]];faces=[];previous=-1
        while chain[-1]!=ends[1]:
            options=[(a,b)for a,b in adj[chain[-1]]if a!=previous]
            if len(options)!=1:break
            previous,current=chain[-1],options[0][0];chain.append(current);faces.append(options[0][1])
        if chain[-1]!=ends[1]or len(faces)!=len(incident)or not faces:
            record['reason']='Fan is incomplete for generated3Dcollar';reports.append(record);continue
        z=[]
        for end in (chain[0],chain[-1]):
            # Match the adjoining source contour away from the multivalue corner.
            mid=(v[vi,:2]+v[end,:2])/2;proj=segment_projection([mid],s);ids=[r['segment']for r in proj['alternatives'][0]]
            if proj['distance'][0]>xy_tolerance_m:z=[];break
            heights=[]
            for idx in ids:
                a,b=s[idx];d=b-a;u=np.clip((p-a[:2])@d[:2]/max(d[:2]@d[:2],1e-30),0,1);foot=a+u*d
                if np.linalg.norm(foot[:2]-p)<=xy_tolerance_m:heights.append(float(foot[2]))
            if not heights:z=[];break
            z.append(max(heights)) # Both branches already geometric first-hit constraints.
        if len(z)!=2 or abs(z[1]-z[0])<=height_screen_m:
            record['reason']='Adjacent first-hit source edges have no proven different-height ownership';reports.append(record);continue
        low,high=sorted(z)
        if high-low>maximum_cliff_height_m:record['reason']='Source cliff exceeds declared generated continuation profile';reports.append(record);continue
        possible=vtree.query(Point(p),predicate='dwithin',distance=xy_tolerance_m)
        evidence=[int(np.flatnonzero(vertical)[j])for j in possible if vtri[j,:,2].min()<=low+height_screen_m and vtri[j,:,2].max()>=high-height_screen_m]
        if not evidence:record['reason']='No actual original vertical facet spans both source branches';reports.append(record);continue
        split=max(1,len(faces)//2);single_face=len(faces)==1
        spoke_point=(v[chain[0]]+v[chain[-1]])*.5 if single_face else v[chain[split]]
        reach=float(np.linalg.norm(spoke_point[:2]-p))
        if reach>maximum_fan_reach_m:record['reason']='Generated collar reach exceeds profile';reports.append(record);continue
        if road_lane is not None and LineString([p,spoke_point[:2]]).intersects(road_lane):
            record['reason']='Transition would intersect protected physical road envelope';reports.append(record);continue
        if single_face:
            # A clipped source-outline corner can have only one incident face.
            # Subdivide its opposite edge, preserving the original planar face
            # and winding, then apply the same verified 3D fan operation.
            spoke=len(v);v=np.vstack((v,spoke_point));fi=faces[0];old=t[fi].copy()
            a,b=chain[0],chain[-1]
            oriented=(int(vi),a)in [(int(old[k]),int(old[(k+1)%3]))for k in range(3)]
            f0=[vi,a,spoke]if oriented else[vi,spoke,a]
            f1=[vi,spoke,b]if oriented else[vi,b,spoke]
            t[fi]=f0;newfi=len(t);t=np.vstack((t,np.asarray(f1,int)));faces=[fi,newfi];chain=[a,spoke,b]
        else:spoke=chain[split]
        first=len(v);v=np.vstack((v,np.r_[p,z[0]],np.r_[p,z[1]]))
        for k,fi in enumerate(faces):t[fi,t[fi]==vi]=first+(k>=split)
        # Winding joins opposite orientations of the shared fan spoke.
        left=t[faces[split-1]];edge_order=[(left[k],left[(k+1)%3])for k in range(3)]
        face=[first,first+1,spoke]if (first,spoke)in edge_order else [first,spoke,first+1]
        extra.append(face)
        record.update({'status':'Generated3DCollar','source_vertical_facet_evidence':evidence,'source_branch_z_m':z,'generated_transition_face':face,
                       'collar_reach_m':reach,'continued_authored_cliff_height_m':high-low,'physical_road_changed':False,
                       'normal_policy':'Original hard cliff continued locally; vertical normal deliberate, not arbitrary heightfield wall','native_render_collision':'Unknown','required_independent_checks':['source/scenery intersection','road clearance','render continuity','collision suitability']})
        reports.append(record)
    if extra:t=np.vstack((t,np.asarray(extra,int)))
    return v,t,reports

def road_source_crossings(source_segments,source_ledger,road_edges,height_screen_m=.1):
    """Exact projected intersections, with both independent original 3D heights.

    A projected crossing is not automatically a 3D collision. This report never
    changes the protected road or substitutes a generic support floor.
    """
    s=np.asarray(source_segments,float);r=np.asarray(road_edges,float);tree=shapely.STRtree(shapely.linestrings(r[:,:,:2]));out=[]
    def points(g):
        if g.is_empty:return []
        if g.geom_type=='Point':return [np.asarray(g.coords[0])]
        if g.geom_type=='LineString':return [np.asarray(g.coords[0]),np.asarray(g.coords[-1])]
        return [p for child in getattr(g,'geoms',[])for p in points(child)]
    def z_at(segment,p):
        a,b=segment;d=b-a;u=np.clip((p-a[:2])@d[:2]/max(d[:2]@d[:2],1e-30),0,1);return float(a[2]+u*d[2])
    for si,line in enumerate(shapely.linestrings(s[:,:,:2])):
        for ri in tree.query(line,predicate='intersects'):
            for p in points(line.intersection(tree.geometries[ri])):
                zs,zr=z_at(s[si],p),z_at(r[ri],p)
                if abs(zs-zr)>height_screen_m:
                    out.append({'source_constraint':si,'source_provenance':source_ledger[si],'road_edge':int(ri),
                        'world_xy':p.tolist(),'source_z_m':zs,'protected_road_edge_z_m':zr,'height_difference_m':zr-zs,
                        'interpretation':'Different Z at projected intersection; requires actual3Downership/contact/transition analysis, not a proven physical clash'})
    return out

def segment_triangle_contact(a,b,triangle,tolerance=1e-8):
    """Finite 3D segment/triangle contact, including boundaries; no ray API."""
    t=np.asarray(triangle,float);d=np.asarray(b)-a;e1=t[1]-t[0];e2=t[2]-t[0]
    h=np.cross(d,e2);det=e1@h
    if abs(det)<1e-12:return None
    inv=1/det;s=np.asarray(a)-t[0];u=inv*(s@h)
    if u<-tolerance or u>1+tolerance:return None
    q=np.cross(s,e1);v=inv*(d@q)
    if v<-tolerance or u+v>1+tolerance:return None
    along=inv*(e2@q)
    if along<-tolerance or along>1+tolerance:return None
    return np.asarray(a)+np.clip(along,0,1)*d

def triangle_contacts(a,b,tolerance=1e-8):
    """Actual 3D noncoplanar contacts plus coplanar positive-area overlap."""
    a,b=np.asarray(a,float),np.asarray(b,float);na=np.cross(a[1]-a[0],a[2]-a[0]);nb=np.cross(b[1]-b[0],b[2]-b[0]);la=np.linalg.norm(na);lb=np.linalg.norm(nb)
    if min(la,lb)<1e-12:return [],False
    na/=la;nb/=lb
    coplanar=np.linalg.norm(np.cross(na,nb))<1e-8 and np.max(np.abs((b-a[0])@na))<tolerance
    if coplanar:
        drop=int(np.argmax(np.abs(na)));pa=shapely.Polygon(np.delete(a,drop,axis=1));pb=shapely.Polygon(np.delete(b,drop,axis=1));g=pa.intersection(pb)
        return [],g.area>1e-8
    hits=[]
    for tri,other in ((a,b),(b,a)):
        for i,j in ((0,1),(1,2),(2,0)):
            hit=segment_triangle_contact(tri[i],tri[j],other,tolerance)
            if hit is not None and not any(np.linalg.norm(hit-p)<tolerance for p in hits):hits.append(hit)
    return hits,False

class SourceVerticalIndex:
    """Full actual source triangle geometry, with projection used as broadphase.

    No projected polygon is treated as solid occupancy. First downward hits
    from a declared road reference plane remain distinct from above-road faces.
    """
    def __init__(self,triangles,consumer_ledger=None):
        self.triangles=np.asarray(triangles,float)
        self.proxies=shapely.convex_hull(shapely.multipoints(self.triangles[:,:,:2]))
        self.tree=shapely.STRtree(self.proxies)
        n=np.cross(self.triangles[:,1]-self.triangles[:,0],self.triangles[:,2]-self.triangles[:,0]);self.normals=n/np.maximum(np.linalg.norm(n,axis=1)[:,None],1e-30)
        self.owners=[]
        if consumer_ledger:
            for r in consumer_ledger:self.owners.extend([r]*r['triangles'])
            if len(self.owners)!=len(self.triangles):raise ValueError('Source triangle ledger count mismatch')
    def hits(self,xy):
        p=np.asarray(xy,float);out=[]
        for i in self.tree.query(Point(p),predicate='dwithin',distance=1e-7):
            t=self.triangles[i];mat=np.column_stack((t[1,:2]-t[0,:2],t[2,:2]-t[0,:2]));det=np.linalg.det(mat)
            if abs(det)<1e-10:continue
            bc=np.linalg.solve(mat,p-t[0,:2]);weights=np.r_[1-bc.sum(),bc]
            if weights.min()<-1e-8:continue
            z=float(weights@t[:,2]);out.append({'source_triangle_index':int(i),'z_m':z,'normal':self.normals[i].tolist(),'source_consumer':self.owners[i]if self.owners else None})
        return sorted(out,key=lambda r:(-r['z_m'],r['source_triangle_index']))
    def first_downward(self,xy,origin_z):
        hits=self.hits(xy);below=[h for h in hits if h['z_m']<=origin_z+1e-5]
        return (below[0]if below else None),[h for h in hits if h['z_m']>origin_z+1e-5]
    def first_segment_hit(self,a,b,minimum_distance_m=1e-4):
        a,b=np.asarray(a,float),np.asarray(b,float);line=LineString([a[:2],b[:2]]);hits=[]
        for i in self.tree.query(line,predicate='intersects'):
            p=segment_triangle_contact(a,b,self.triangles[i])
            if p is None:continue
            distance=float(np.linalg.norm(p-a))
            if distance<minimum_distance_m:continue
            hits.append({'source_triangle_index':int(i),'world_xyz':p.tolist(),'distance_m':distance,'normal':self.normals[i].tolist(),'source_consumer':self.owners[i]if self.owners else None})
        return min(hits,key=lambda r:(r['distance_m'],r['source_triangle_index']))if hits else None
    def contacts(self,vertices,triangles,allowed_contact_edges,contact_tolerance_m=.025,maximum_failures=12):
        v=np.asarray(vertices,float);t=np.asarray(triangles,int);fails=[];allowed=shapely.union_all([LineString(e)for e in allowed_contact_edges])
        checked=0;contacts=0
        for gi,g in enumerate(v[t]):
            proxy=shapely.convex_hull(shapely.MultiPoint(g[:,:2]))
            for si in self.tree.query(proxy,predicate='intersects'):
                checked+=1;hits,coplanar=triangle_contacts(g,self.triangles[si]);contacts+=len(hits)
                bad=[p for p in hits if allowed.distance(Point(p[:2]))>contact_tolerance_m]
                if coplanar or bad:
                    fails.append({'generated_triangle':gi,'source_triangle':int(si),'source_consumer':self.owners[si]if self.owners else None,'coplanar_overlap':bool(coplanar),'contacts_world_xyz':[p.tolist()for p in bad]})
                    if len(fails)>=maximum_failures:return {'checked_triangle_pairs':checked,'contacts':contacts,'failures':fails,'complete':False}
        return {'checked_triangle_pairs':checked,'contacts':contacts,'failures':fails,'complete':True}

ROAD_COLLAR_PROFILE={'schema':'nsjt-p40r-road-edge-collar/1','along_road_half_length_m':8.,'along_step_m':4.,
    'outward_distances_m':[16.,32.,64.,96.,128.,192.,256.,384.],
    'outward_bearings_degrees':[0.,-30.,30.,-60.,60.],
    'surface_step_m':4.,'maximum_landscape_slope_degrees':45.,'maximum_target_drop_m':150.,
    'contact_qualification_m':.025,'seed':4001,
    'target_policy':'First actual downward source hit from local frozen road-edge elevation; retain all above-road surfaces as original overhangs'}

def _interpolated_edge(frames,chainage,side):
    distances=np.asarray([f['distance_m']for f in frames]);j=int(np.clip(np.searchsorted(distances,chainage,side='right')-1,0,len(frames)-2));u=(chainage-distances[j])/(distances[j+1]-distances[j]);a,b=frames[j],frames[j+1]
    edge_index=0 if side==0 else -1;edge=(1-u)*np.array(a['cross_section'][edge_index])+u*np.array(b['cross_section'][edge_index]);ac=np.array(a['cross_section']);bc=np.array(b['cross_section']);ac=(1-u)*ac+u*bc
    outward=(ac[0]-ac[-1])[:2]if side==0 else(ac[-1]-ac[0])[:2];outward/=np.linalg.norm(outward)
    normal=(1-u)*np.array(a['normal'])+u*np.array(b['normal']);normal/=np.linalg.norm(normal)
    return edge,outward,normal

def road_collar_geometry(frames,crossing,source,profile):
    """Search actual sloped strips outside the immutable lane; no tall wall."""
    from shapely.geometry import Polygon
    f=frames;m=len(f)-1;ri=crossing['road_edge'];side=ri//m;j=ri%m
    edge0=np.array(f[j]['cross_section'][0 if side==0 else -1]);edge1=np.array(f[j+1]['cross_section'][0 if side==0 else -1]);d=edge1-edge0;p=np.array(crossing['world_xy']);u=np.clip((p-edge0[:2])@d[:2]/(d[:2]@d[:2]),0,1)
    center=f[j]['distance_m']+u*(f[j+1]['distance_m']-f[j]['distance_m']);start=max(0.,center-profile['along_road_half_length_m']);end=min(f[-1]['distance_m'],center+profile['along_road_half_length_m'])
    if profile.get('along_interval_mode')=='containing_frozen_edge':
        # A local transition may use exactly one full existing physical-deck
        # edge cell, preserving both frozen endpoints and the actual crossing.
        start,end=f[j]['distance_m'],f[j+1]['distance_m']
    frozen_s=np.asarray([r['distance_m']for r in f])
    # Every actual outer-deck vertex is mandatory. A coarser chord can cut a
    # concave protected lane even when each selected anchor is correct.
    chainage=np.unique(np.r_[frozen_s[(frozen_s>start)&(frozen_s<end)],np.arange(start,end,profile['along_step_m']),start,center,end]);samples=[_interpolated_edge(f,s,side)for s in chainage];anchors=np.array([r[0]for r in samples]);outward=np.array([r[1]for r in samples]);road_normals=np.array([r[2]for r in samples])
    cross=np.array([r['cross_section']for r in f]);lane=Polygon(np.r_[cross[:,0,:2],cross[::-1,-1,:2]])
    attempts=[]
    for distance in profile['outward_distances_m']:
        for angle in profile['outward_bearings_degrees']:
            yaw=np.deg2rad(angle);rot=np.array([[np.cos(yaw),-np.sin(yaw)],[np.sin(yaw),np.cos(yaw)]]);directions=outward@rot.T;target_xy=anchors[:,:2]+distance*directions;targets=[];above=[];reason=None
            for xy,anchor in zip(target_xy,anchors):
                hit,upper=source.first_downward(xy,anchor[2]);above.append(upper)
                if profile.get('vertical_search','downward')=='nearest_first_hit_either_direction':
                    # The first +Z and first -Z contacts are both measured from
                    # the same immutable road reference. Select the nearer first
                    # hit, never skip an occluder to pick a convenient surface.
                    up=min(upper,key=lambda r:r['z_m'])if upper else None
                    available=[r for r in (hit,up)if r is not None]
                    hit=min(available,key=lambda r:(abs(r['z_m']-anchor[2]),r['z_m']))if available else None
                if hit is None:reason='No actual downward source surface at every target row';break
                if hit['normal'][2]<=1e-6:reason='First downward source hit is not upward-facing; lower convenient facet not selected';break
                if abs(anchor[2]-hit['z_m'])>profile['maximum_target_drop_m']:reason='Actual target vertical separation exceeds declared landscape profile';break
                targets.append(hit)
            attempt={'distance_m':distance,'bearing_degrees':angle}
            if reason:attempts.append({**attempt,'rejected':reason});continue
            target_z=np.array([r['z_m']for r in targets]);target_normals=np.array([r['normal']for r in targets]);normal0=-(road_normals[:,:2]*directions).sum(1)/road_normals[:,2];normal1=-(target_normals[:,:2]*directions).sum(1)/target_normals[:,2]
            original_target_grade=normal1.copy()
            if profile.get('target_normal_policy')=='declared_generated_hard_edge_at_steep_source':
                # The original cliff point and normal remain immutable. A
                # separate generated surface may meet it at an intentional
                # hard edge; do not extend a near-vertical source tangent into
                # a kilometre-scale Hermite overshoot merely to match normals.
                limit=profile['maximum_generated_target_grade']
                normal1=np.clip(normal1,-limit,limit)
            fractions=np.linspace(0,1,max(2,int(np.ceil(distance/profile['surface_step_m']))+1));h=fractions;z=(2*h**3-3*h**2+1)[None,:]*anchors[:,2,None]+(h**3-2*h**2+h)[None,:]*(normal0*distance)[:,None]+(-2*h**3+3*h**2)[None,:]*target_z[:,None]+(h**3-h**2)[None,:]*(normal1*distance)[:,None]
            xy=anchors[:,None,:2]+fractions[None,:,None]*distance*directions[:,None,:];v=np.concatenate((xy,z[:,:,None]),axis=2).reshape(-1,3);tri=[];cols=len(fractions)
            for row in range(len(chainage)-1):
                for col in range(cols-1):
                    a=row*cols+col;b=a+1;c=a+cols;dd=c+1
                    for face in([a,b,dd],[a,dd,c]):
                        xyz=v[face];signed=np.cross(xyz[1]-xyz[0],xyz[2]-xyz[0])[2]
                        tri.append(face if signed>0 else face[::-1])
            tri=np.asarray(tri,int);norm=np.cross(v[tri[:,1]]-v[tri[:,0]],v[tri[:,2]]-v[tri[:,0]]);norm/=np.linalg.norm(norm,axis=1)[:,None];slope=np.degrees(np.arccos(np.clip(norm[:,2],-1,1)))
            polys=shapely.polygons(v[tri,:2]);footprint=shapely.union_all(polys);area=float(footprint.area);lane_overlap=float(footprint.intersection(lane).area)
            if lane_overlap>1e-6:attempts.append({**attempt,'rejected':'Generated shoulder intrudes protected physical lane','lane_overlap_m2':lane_overlap});continue
            if slope.max()>profile['maximum_landscape_slope_degrees']:attempts.append({**attempt,'rejected':'Actual triangle slope exceeds landscape profile','maximum_slope_degrees':float(slope.max())});continue
            contacts=source.contacts(v,tri,[anchors[:,:2],target_xy],profile['contact_qualification_m'])
            if contacts['failures']:attempts.append({**attempt,'rejected':'Actual generated/source triangle contact outside declared source/road edges','contact_evidence':contacts});continue
            return {'vertices':v,'triangles':tri,'anchors':anchors,'targets':np.c_[target_xy,target_z],
                'report':{'status':'Local3DPrototype','crossing':crossing,'side':int(side),'chainage_m':float(center),'along_interval_m':[float(start),float(end)],'outward_distance_m':distance,'bearing_degrees':angle,'maximum_triangle_slope_degrees':float(slope.max()),'minimum_triangle_slope_degrees':float(slope.min()),'projected_area_m2':area,'protected_lane_overlap_m2':lane_overlap,
                'target_source_hits':targets,'above_target_original_surfaces':above,'actual_source_contact_test':contacts,'attempts':attempts,'profile':profile,
                'original_source_directional_grade':original_target_grade.tolist(),'generated_target_directional_grade':normal1.tolist(),'intentional_generated_hard_edge_rows':np.flatnonzero(abs(original_target_grade-normal1)>1e-8).tolist(),
                'physical_road_changed':False,'original_source_changed':False,'native_ready':False,'remaining_gates':['Full original props/Forest/finite-plane clearance','Regional terrain/endcap integration','Native visual/contact behavior','Source overhang driver-view exposure']}}
    return {'report':{'status':'Rejected','crossing':crossing,'chainage_m':float(center),'side':int(side),'attempts':attempts,'profile':profile,'physical_road_changed':False,'original_source_changed':False}}

def road_ray_collar_geometry(frames,crossing,source,profile):
    """Generated-only first actual outward 3D contact, including vertical cliffs.

    Unlike a fixed target distance, this adapts each target to the real source
    surface. No source height/normal is changed; generated terrain may meet an
    authored cliff at a declared hard edge rather than tangent extrapolation.
    """
    from shapely.geometry import Polygon
    f=frames;m=len(f)-1;ri=crossing['road_edge'];side=ri//m;j=ri%m
    first=np.array(f[j]['cross_section'][0 if side==0 else -1]);last=np.array(f[j+1]['cross_section'][0 if side==0 else -1]);d=last-first;p=np.array(crossing['world_xy']);u=np.clip((p-first[:2])@d[:2]/(d[:2]@d[:2]),0,1);center=f[j]['distance_m']+u*(f[j+1]['distance_m']-f[j]['distance_m'])
    if profile.get('along_interval_mode')=='containing_frozen_edge':start,end=f[j]['distance_m'],f[j+1]['distance_m']
    else:start,end=max(0.,center-profile['along_road_half_length_m']),min(f[-1]['distance_m'],center+profile['along_road_half_length_m'])
    frozen_s=np.asarray([r['distance_m']for r in f]);chainage=np.unique(np.r_[frozen_s[(frozen_s>start)&(frozen_s<end)],start,center,end]);a=[_interpolated_edge(f,s,side)for s in chainage];anchors=np.array([r[0]for r in a]);out=np.array([r[1]for r in a]);normal=np.array([r[2]for r in a]);cross=np.array([r['cross_section']for r in f]);lane=Polygon(np.r_[cross[:,0,:2],cross[::-1,-1,:2]]);attempts=[]
    for grade in profile.get('outward_probe_grades',[0.,-.1,.1,-.25,.25,-.5,.5]):
        for angle in profile['outward_bearings_degrees']:
            yaw=np.deg2rad(angle);rot=np.array([[np.cos(yaw),-np.sin(yaw)],[np.sin(yaw),np.cos(yaw)]]);directions=out@rot.T;targets=[];hits=[];reason=None
            for anchor,direction in zip(anchors,directions):
                endpoint=anchor+np.r_[direction,grade]*max(profile['outward_distances_m']);hit=source.first_segment_hit(anchor,endpoint)
                if hit is None:reason='No first actual outward3Dsource contact at every frozen road row';break
                point=np.array(hit['world_xyz']);reach=float(np.linalg.norm(point[:2]-anchor[:2]))
                if reach<profile.get('minimum_collar_reach_m',.1):reason='Source already contacts road within declared minimum generated collar reach';break
                targets.append(point);hits.append(hit)
            attempt={'outward_probe_grade':grade,'bearing_degrees':angle}
            if reason:attempts.append({**attempt,'rejected':reason});continue
            targets=np.asarray(targets);reach=np.linalg.norm(targets[:,:2]-anchors[:,:2],axis=1);cols=max(2,int(np.ceil(reach.max()/profile['surface_step_m']))+1);h=np.linspace(0,1,cols);initial=-(normal[:,:2]*directions).sum(1)/normal[:,2]
            z=(2*h**3-3*h**2+1)[None,:]*anchors[:,2,None]+(h**3-2*h**2+h)[None,:]*(initial*reach)[:,None]+(-2*h**3+3*h**2)[None,:]*targets[:,2,None]+(h**3-h**2)[None,:]*(grade*reach)[:,None]
            xy=anchors[:,None,:2]+h[None,:,None]*(targets[:,:2]-anchors[:,:2])[:,None,:];v=np.concatenate((xy,z[:,:,None]),axis=2).reshape(-1,3);tri=[]
            for row in range(len(chainage)-1):
                for col in range(cols-1):
                    aa=row*cols+col;bb=aa+1;cc=aa+cols;dd=cc+1
                    for face in([aa,bb,dd],[aa,dd,cc]):
                        xyz=v[face];signed=np.cross(xyz[1]-xyz[0],xyz[2]-xyz[0])[2];tri.append(face if signed>0 else face[::-1])
            t=np.asarray(tri,int);n=np.cross(v[t[:,1]]-v[t[:,0]],v[t[:,2]]-v[t[:,0]]);norms=np.linalg.norm(n,axis=1)
            if np.any(norms<1e-10):attempts.append({**attempt,'rejected':'Degenerate actual generated collar facet'});continue
            n/=norms[:,None];slopes=np.degrees(np.arccos(np.clip(n[:,2],-1,1)));footprint=shapely.union_all(shapely.polygons(v[t,:2]));overlap=float(footprint.intersection(lane).area)
            if overlap>1e-6:attempts.append({**attempt,'rejected':'Generated shoulder intrudes protected physical lane','lane_overlap_m2':overlap});continue
            if slopes.max()>profile['maximum_landscape_slope_degrees']:attempts.append({**attempt,'rejected':'Actual triangle slope exceeds landscape profile','maximum_slope_degrees':float(slopes.max())});continue
            contacts=source.contacts(v,t,[anchors[:,:2],targets[:,:2]],profile['contact_qualification_m'])
            if contacts['failures']:attempts.append({**attempt,'rejected':'Actual generated/source triangle contact outside declared source/road edges','contact_evidence':contacts});continue
            return {'vertices':v,'triangles':t,'anchors':anchors,'targets':targets,'report':{
                'status':'Local3DPrototype','crossing':crossing,'side':int(side),'chainage_m':float(center),'along_interval_m':[float(start),float(end)],'outward_distance_m':float(reach.max()),'outward_row_reach_m':reach.tolist(),'bearing_degrees':angle,'outward_probe_grade':grade,
                'maximum_triangle_slope_degrees':float(slopes.max()),'minimum_triangle_slope_degrees':float(slopes.min()),'projected_area_m2':float(footprint.area),'protected_lane_overlap_m2':overlap,'target_source_hits':hits,'actual_vertical_target_columns':[source.hits(q[:2])for q in targets],
                'actual_source_contact_test':contacts,'attempts':attempts,'profile':profile,'intentional_generated_hard_edge_rows':list(range(len(anchors))),
                'generated_normal_policy':'Original cliff geometry/normals preserved; generated-only terrain meets first actual outward3Dsource contact at a declared hard edge',
                'physical_road_changed':False,'original_source_changed':False,'native_ready':False,'remaining_gates':['Full original props/Forest/finite-plane clearance','Regional terrain/endcap integration','Native visual/contact behavior','Source overhang driver-view exposure']}}
    return {'report':{'status':'Rejected','crossing':crossing,'chainage_m':float(center),'side':int(side),'attempts':attempts,'profile':profile,'physical_road_changed':False,'original_source_changed':False}}

def build_road_collar_prototypes(output,profile=None,crossing_indices=None):
    """Bounded reproducible actual-source prototype; never stages a package."""
    from p40_road_visual import textured_dae
    output=Path(output)
    if output.exists():raise ValueError('Fresh road-collar prototype output required')
    if sha(BASE)!=BASE_SHA:raise ValueError('Accepted original world changed')
    config=dict(ROAD_COLLAR_PROFILE,**(profile or {}));context=load(DEFAULT_CONTEXT);prepared=DATA/'p40r/boundaries07';q=np.load(prepared/'upper_exterior_constraints.npz');segments=q['segments'];ledger=load(prepared/'upper_exterior_ledger.json');source_tri=np.load(context['boundary_npz'])['source_triangles'];source_ledger=load(Path(context['boundary_npz']).parent/'source_boundary_ledger.json');source=SourceVerticalIndex(source_tri,source_ledger);frames=load(CANDIDATE)['frames'];crossings=road_source_crossings(segments,ledger,q['road_edges']);output.mkdir(parents=True);reports=[]
    for i,crossing in enumerate(crossings):
        if crossing_indices is not None and i not in crossing_indices:continue
        r=(road_ray_collar_geometry if config.get('target_probe_mode')=='first_outward_3d_contact'else road_collar_geometry)(frames,crossing,source,config);report=r['report'];report['prototype_id']=f'p40r_road_collar_{i:02d}'
        if report['status']=='Local3DPrototype':
            p=output/report['prototype_id'];p.mkdir();v,t=r['vertices'],r['triangles'];np.savez_compressed(p/'geometry.npz',vertices=v,triangles=t,road_anchors=r['anchors'],source_targets=r['targets']);origin=v.mean(0);material='p40r_generated_rock_collar';raw=textured_dae(v-origin,t,v[:,:2]/8.,material,report['prototype_id']);(p/'shape.dae').write_bytes(raw);report['dae_origin']=origin.tolist();report['material_slot']=material;report['material_policy']='Independent project landscape material required before canonical composition; no original shared material edit';report['geometry_sha256']=sha(p/'geometry.npz');report['dae_sha256']=sha(p/'shape.dae')
        reports.append(report)
    save(output/'reports.json',reports)
    manifest={'schema':'nsjt-p40r-road-collar-prototypes/1','crossings':len(crossings),'selected_crossing_indices':crossing_indices,'generated_prototypes':sum(r['status']=='Local3DPrototype'for r in reports),'rejected':sum(r['status']=='Rejected'for r in reports),'profile':config,
        'source_triangles':len(source_tri),'input_hashes':{str(p):sha(p)for p in(BASE,CANDIDATE,Path(context['boundary_npz']),prepared/'upper_exterior_constraints.npz',Path(__file__))},
        'native_ready':False,'original_source_changed':False,'physical_road_changed':False,'runtime_package_emitted':False}
    save(output/'manifest.json',manifest);return manifest

def export_road_collar_overlay(prepared,output):
    """Export actual disjoint collar union and boundary constraints for a rebuild.

    Refuses overlapping generated strips. It does not compose terrain layers or
    hide the need to trim superseded regional geometry beneath these footprints.
    """
    from p40_terrain import boundary_edges
    prepared=Path(prepared);output=Path(output)
    if output.exists():raise ValueError('Fresh collar-overlay output required')
    rows=[r for r in load(prepared/'reports.json')if r['status']=='Local3DPrototype'];parts=[];segments=[];ledger=[];vertices=[];triangles=[];offset=0
    for r in rows:
        p=prepared/r['prototype_id']/'geometry.npz'
        if sha(p)!=r['geometry_sha256']:raise ValueError('Generated collar geometry changed after qualification')
        a=np.load(p);v,t=a['vertices'],a['triangles'];g=shapely.union_all(shapely.polygons(v[t,:2]));parts.append((r['prototype_id'],g));e=boundary_edges(v,t)
        anchor_line=LineString(a['road_anchors'][:,:2]);target_line=LineString(a['source_targets'][:,:2]);trim_boundary=None
        if r.get('generated_trim'):
            from p40r_clearance import payload_triangles
            trim=r['generated_trim'];record=trim['source_consumer']['record']
            with zipfile.ZipFile(BASE)as archive:raw=archive.read(record['shapeName'].lstrip('/'))
            if hashlib.sha256(raw).hexdigest()!=trim['source_dae_sha256']:raise ValueError('Qualified trim source changed')
            local,_=payload_triangles(raw);world=actual_points(local.reshape(-1,3),record).reshape(-1,3,3)
            trim_boundary=shapely.union_all(shapely.polygons(world[:,:,:2])).boundary
        for edge in v[e]:
            if np.linalg.norm(edge[1,:2]-edge[0,:2])<1e-8:continue
            role='protected_road_edge'if all(anchor_line.distance(Point(q[:2]))<1e-5 for q in edge)else'source_target_edge'if all(target_line.distance(Point(q[:2]))<1e-5 for q in edge)else'qualified_original_consumer_trim'if trim_boundary is not None and all(trim_boundary.distance(Point(q[:2]))<1e-5 for q in edge)else'generated_collar_endcap'
            entry={'collar_id':r['prototype_id'],'role':role,'source_crossing':r['crossing'],'geometry_sha256':r['geometry_sha256']}
            if role=='qualified_original_consumer_trim':entry['trim_source_consumer']=r['generated_trim']['source_consumer'];entry['height_closure']='Unknown, projection trim preserves old generated facet heights; not a passed source-height seam'
            segments.append(edge);ledger.append(entry)
        vertices.extend(v);triangles.extend(t+offset);offset+=len(v)
    overlaps=[]
    for i,(name,g)in enumerate(parts):
        for other,g2 in parts[i+1:]:
            area=float(g.intersection(g2).area)
            if area>1e-6:overlaps.append({'a':name,'b':other,'area_m2':area})
    if overlaps:raise ValueError('Generated collar footprints overlap; join or reject before composition: '+str(overlaps))
    union=shapely.union_all([g for _,g in parts]);output.mkdir(parents=True)
    np.savez_compressed(output/'collar_geometry.npz',vertices=np.asarray(vertices),triangles=np.asarray(triangles,int))
    np.savez_compressed(output/'boundary_constraints.npz',segments=np.asarray(segments))
    save(output/'boundary_ledger.json',ledger);save(output/'collar_union.geojson',mapping(union))
    manifest={'schema':'nsjt-p40r-road-collar-overlay/1','prepared':str(prepared),'collars':len(rows),'vertices':len(vertices),'triangles':len(triangles),'boundary_segments':len(segments),'projected_union_m2':float(union.area),'projected_overlap_pairs':overlaps,
        'trim_policy':'Remove these actual XY footprints from superseded generated regional terrain; preserve source and physical road. Existing prototype endcaps require geometric coupling, not coplanar decorative covers.',
        'native_ready':False,'original_source_changed':False,'physical_road_changed':False,
        'input_hashes':{str(prepared/'reports.json'):sha(prepared/'reports.json')},'artifact_hashes':{p.name:sha(p)for p in output.iterdir()if p.is_file()}}
    save(output/'manifest.json',manifest);return manifest

def compose_qualified_collar_bundle(prepared,output,overrides):
    """Version local prototype files with explicit qualified generated overrides.

    Only small derivative collar artifacts are copied; the baseline stages,
    canonical asset library and all previous prototypes remain read-only.
    """
    import shutil
    prepared=Path(prepared);output=Path(output)
    if output.exists():raise ValueError('Fresh qualified collar bundle required')
    rows=load(prepared/'reports.json');replacements={};pins={str(prepared/'reports.json'):sha(prepared/'reports.json')}
    for path in overrides:
        path=Path(path);pins[str(path/'reports.json')]=sha(path/'reports.json')
        for r in load(path/'reports.json'):
            key=r['prototype_id']
            if key in replacements:raise ValueError('Ambiguous collar override: '+key)
            if r['status']!='Local3DPrototype' or not (r.get('generated_trim')or r.get('generated_target_refinement')):raise ValueError('Only explicit qualified generated correction overrides accepted')
            replacements[key]=(path,r)
    unknown=set(replacements)-{r['prototype_id']for r in rows}
    if unknown:raise ValueError('Unknown override prototype: '+str(sorted(unknown)))
    output.mkdir(parents=True);result=[]
    for old in rows:
        folder,r=replacements.get(old['prototype_id'],(prepared,old))
        if r['status']=='Local3DPrototype':
            source=folder/r['prototype_id'];target=output/r['prototype_id'];target.mkdir()
            for name,key in [('geometry.npz','geometry_sha256'),('shape.dae','dae_sha256')]:
                path=source/name
                if sha(path)!=r[key]:raise ValueError('Qualified prototype artifact mismatch: '+str(path))
                shutil.copyfile(path,target/name)
        result.append(r)
    save(output/'reports.json',result)
    overlay=export_road_collar_overlay(output,output/'overlay')
    save(output/'manifest.json',{'schema':'nsjt-p40r-qualified-road-collar-bundle/1','prepared':str(prepared),'overrides':[str(Path(p))for p in overrides],
        'generated_prototypes':sum(r['status']=='Local3DPrototype'for r in result),'rejected_crossings':[r['prototype_id']for r in result if r['status']=='Rejected'],
        'pairwise_projected_overlap_pairs':overlay['projected_overlap_pairs'],'original_source_changed':False,'physical_road_changed':False,
        'original_road_collision_visibility_flags_preserved':True,'native_ready':False,'runtime_package_emitted':False,
        'remaining_gates':['One source-road crossing has no qualified prototype','Trimmed source-height edge closure','Regional terrain/endcap coupling','Full original scenery/Forest clearance','Native visual/contact behavior'],
        'input_hashes':{**pins,str(BASE):sha(BASE),str(Path(__file__)):sha(Path(__file__))}})
    return load(output/'manifest.json')

def conform_collar_target_to_source_facets(prepared,output,prototype_id):
    """Split generated target chords at actual source facet boundaries.

    This corrects a chord crossing a source height kink; it never smooths the
    original mesh. New frozen-road anchors interpolate existing edge cells.
    Newly measured target heights rebuild only this local collar. Original
    source normals remain provenance, not a discontinuous row-normal override.
    """
    from p40_road_visual import textured_dae
    prepared=Path(prepared);output=Path(output)
    if output.exists():raise ValueError('Fresh target-conformance output required')
    if sha(BASE)!=BASE_SHA:raise ValueError('Accepted original world changed')
    row=next(r for r in load(prepared/'reports.json')if r['prototype_id']==prototype_id)
    path=prepared/prototype_id/'geometry.npz'
    if sha(path)!=row['geometry_sha256']:raise ValueError('Qualified collar hash mismatch')
    a=np.load(path);anchors=a['road_anchors'];targets=a['source_targets'];context=load(DEFAULT_CONTEXT)
    source_tri=np.load(context['boundary_npz'])['source_triangles'];source_ledger=load(Path(context['boundary_npz']).parent/'source_boundary_ledger.json');source=SourceVerticalIndex(source_tri,source_ledger)
    fractions=[]
    def all_xy_points(g):
        if g.is_empty:return []
        if g.geom_type=='Point':return [np.asarray(g.coords[0])]
        if g.geom_type in ('LineString','LinearRing'):return [np.asarray(g.coords[0]),np.asarray(g.coords[-1])]
        return [p for child in getattr(g,'geoms',[])for p in all_xy_points(child)]
    for j in range(len(targets)-1):
        p,q=targets[j,:2],targets[j+1,:2];d=q-p;length=np.linalg.norm(d);line=LineString([p,q]);cuts=[0.,1.]
        for si in source.tree.query(line,predicate='intersects'):
            g=shapely.Polygon(source_tri[si,:,:2])
            if g.area<1e-12:continue
            for xy in all_xy_points(line.intersection(g.boundary)):
                u=float(np.clip((xy-p)@d/(d@d),0,1));cuts.append(u)
        cuts=sorted(cuts);unique=[cuts[0]]
        for u in cuts[1:]:
            if (u-unique[-1])*length>1e-6:unique.append(u)
        for u in unique[:-1]:fractions.append((j,u))
    fractions.append((len(targets)-2,1.))
    na=np.asarray([anchors[j]*(1-u)+anchors[j+1]*u for j,u in fractions]);xy=np.asarray([targets[j,:2]*(1-u)+targets[j+1,:2]*u for j,u in fractions]);ntarget=[];hits=[]
    profile=row['profile']
    for anchor,p in zip(na,xy):
        hit,above=source.first_downward(p,anchor[2])
        if profile.get('vertical_search')=='nearest_first_hit_either_direction':
            up=min(above,key=lambda r:r['z_m'])if above else None;available=[r for r in(hit,up)if r is not None]
            hit=min(available,key=lambda r:(abs(r['z_m']-anchor[2]),r['z_m']))if available else None
        if hit is None or hit['normal'][2]<1e-6:raise ValueError('New target row lacks qualified upward first source hit')
        ntarget.append([*p,float(hit['z_m'])]);hits.append(hit)
    ntarget=np.asarray(ntarget);frames=load(CANDIDATE)['frames'];side=row['side'];outer=np.asarray([f['cross_section'][0 if side==0 else -1]for f in frames]);edge=outer[1:]-outer[:-1];tree=shapely.STRtree(shapely.linestrings(np.stack([outer[:-1,:2],outer[1:,:2]],axis=1)));chainage=[];normals=[]
    for p in na:
        j=int(tree.nearest(Point(p[:2])));u=np.clip((p[:2]-outer[j,:2])@edge[j,:2]/(edge[j,:2]@edge[j,:2]),0,1);s=frames[j]['distance_m']*(1-u)+frames[j+1]['distance_m']*u
        road_anchor,_,n=_interpolated_edge(frames,s,side)
        if np.linalg.norm(road_anchor-p)>1e-5:raise ValueError('New target row would leave actual frozen road edge')
        chainage.append(s);normals.append(n)
    # Preserve the accepted local generated profile rather than injecting a
    # discontinuous source-normal change across two almost coincident rows.
    # Only the small source-target height correction is smoothly propagated
    # toward the unchanged road edge with zero derivative at both ends.
    if len(a['vertices'])%len(anchors):raise ValueError('Only explicit rectangular collar rows supported')
    columns=len(a['vertices'])//len(anchors);original_rows=a['vertices'].reshape(len(anchors),columns,3)
    rebuilt=np.asarray([original_rows[j]*(1-u)+original_rows[j+1]*u for j,u in fractions]);h=np.linspace(0,1,columns);height_delta=ntarget[:,2]-rebuilt[:,-1,2]
    rebuilt[:,:,2]+=height_delta[:,None]*(3*h*h-2*h*h*h)[None,:]
    v=rebuilt.reshape(-1,3);faces=[]
    for j in range(len(na)-1):
        for k in range(columns-1):
            aa=j*columns+k;bb=aa+1;cc=aa+columns;dd=cc+1
            for face in([aa,bb,dd],[aa,dd,cc]):
                xyz=v[face]
                if np.cross(xyz[1]-xyz[0],xyz[2]-xyz[0])[2]<0:face.reverse()
                faces.append(face)
    t=np.asarray(faces,int);cross=np.asarray([f['cross_section']for f in frames]);lane=shapely.Polygon(np.r_[cross[:,0,:2],cross[::-1,-1,:2]]);footprint=shapely.union_all(shapely.polygons(v[t,:2]));overlap=float(footprint.intersection(lane).area)
    if overlap>1e-6:raise ValueError('Source-conforming collar intrudes frozen road lane')
    n=np.cross(v[t[:,1]]-v[t[:,0]],v[t[:,2]]-v[t[:,0]]);norm=np.linalg.norm(n,axis=1)
    if np.any(norm<1e-10):raise ValueError('Degenerate source-conforming generated facet')
    slopes=np.degrees(np.arccos(np.clip(n[:,2]/norm,-1,1)))
    if slopes.max()>profile['maximum_landscape_slope_degrees']:raise ValueError('Source-conforming generated slope exceeds declared profile: '+str(float(slopes.max())))
    contacts=source.contacts(v,t,[na[:,:2],ntarget[:,:2]],profile['contact_qualification_m'])
    if contacts['failures']:raise ValueError('Source-conforming collar still crosses actual source outside target')
    output.mkdir(parents=True);folder=output/prototype_id;folder.mkdir();np.savez_compressed(folder/'geometry.npz',vertices=v,triangles=t,road_anchors=na,source_targets=ntarget);origin=v.mean(0);(folder/'shape.dae').write_bytes(textured_dae(v-origin,t,v[:,:2]/8.,row['material_slot'],prototype_id))
    refinement={'schema':'nsjt-p40r-source-facet-target-refinement/1','original_target_rows':len(targets),'source_facet_conforming_target_rows':len(ntarget),'source_target_hits':hits,'road_chainage_m':chainage,'source_changed':False,'road_changed':False,'maximum_triangle_slope_degrees':float(slopes.max()),'protected_lane_overlap_m2':overlap,'direct_source_contact_test':contacts,'native_ready':False,
        'maximum_generated_target_height_correction_m':float(max(abs(height_delta))),'target_normal_policy':'Original source normals unchanged; generated-only contact retains prior collar normal profile plus zero-end-derivative smoothstep height correction, not claimed tangent-equivalent'}
    row=dict(row,geometry_sha256=sha(folder/'geometry.npz'),dae_sha256=sha(folder/'shape.dae'),dae_origin=origin.tolist(),generated_target_refinement=refinement,target_source_hits=hits)
    save(output/'reports.json',[row]);save(output/'refinement_report.json',refinement)
    save(output/'manifest.json',{'schema':refinement['schema'],'prototype_id':prototype_id,'vertices':len(v),'triangles':len(t),'native_ready':False,'source_changed':False,'road_changed':False,'input_hashes':{str(p):sha(p)for p in(BASE,path,prepared/'reports.json',Path(__file__))}})
    return refinement

def trim_generated_projection(vertices,triangles,protected_projection):
    """Subtract a qualified source footprint from generated facets only.

    Every retained/new point is evaluated on its original generated triangle
    by barycentric interpolation. This is a conservative generated-only trim,
    not proof that its new exposed boundary is a closed landscape seam.
    """
    v=np.asarray(vertices,float);t=np.asarray(triangles,int);out=[];faces=[];lookup={};parents=[];removed=0.;cut=0
    if not protected_projection.is_valid:raise ValueError('Valid qualified source footprint required')
    for i,face in enumerate(t):
        xyz=v[face];p=shapely.Polygon(xyz[:,:2])
        if p.area<=1e-12:raise ValueError('Cannot projection-trim vertical/degenerate generated facets')
        g=p.difference(protected_projection);removed+=p.area-g.area
        if g.equals(p):pieces=[p]
        else:
            cut+=1
            pieces=list(shapely.get_parts(shapely.constrained_delaunay_triangles(g)))
        for piece in pieces:
            if piece.is_empty or piece.area<1e-12:continue
            xy=np.asarray(piece.exterior.coords)[:-1]
            if len(xy)!=3:raise ValueError('Constrained triangulation did not produce triangles')
            bc=np.linalg.solve((xyz[1:,:2]-xyz[0,:2]).T,(xy-xyz[0,:2]).T).T
            z=xyz[0,2]+bc@(xyz[1:,2]-xyz[0,2]);pts=np.c_[xy,z];indices=[]
            for point in pts:
                # Stable integer keys merge construction-roundoff duplicates;
                # source and protected input arrays are never rewritten.
                key=tuple(np.round(point,9))
                if key not in lookup:lookup[key]=len(out);out.append(point)
                indices.append(lookup[key])
            if np.cross(pts[1]-pts[0],pts[2]-pts[0])[2]<0:indices.reverse()
            faces.append(indices);parents.append(i)
    return np.asarray(out,float).reshape(-1,3),np.asarray(faces,int).reshape(-1,3),{
        'schema':'nsjt-generated-projection-trim/1','original_generated_triangles':len(t),'result_triangles':len(faces),
        'cut_generated_triangles':cut,'removed_projected_area_m2':float(removed),'parent_triangle':parents,
        'z_policy':'Exact barycentric evaluation on pre-trim generated triangle; no source or generated height adjustment',
        'source_changed':False,'closed_seam_proven':False}

def trim_collar_against_original_consumer(prepared,output,prototype_id,source_consumer_id):
    """Bounded reproducible original-consumer provenance and generated trim.

    A source consumer must have actual transverse contacts before it can
    qualify an exclusion. The complete consumer footprint is used rather than
    a guessed road centreline/AABB or a hidden collision-support substitute.
    """
    from p40r_clearance import source_obstacles,payload_triangles,TerrainIndex,classify_contact
    from p40_road_visual import textured_dae
    prepared=Path(prepared);output=Path(output)
    if output.exists():raise ValueError('Fresh generated trim output required')
    if sha(BASE)!=BASE_SHA:raise ValueError('Accepted original world changed')
    rows=load(prepared/'reports.json');row=next(r for r in rows if r['prototype_id']==prototype_id)
    geometry=prepared/prototype_id/'geometry.npz'
    if sha(geometry)!=row['geometry_sha256']:raise ValueError('Prepared collar hash mismatch')
    a=np.load(geometry);v,t=a['vertices'],a['triangles']
    with zipfile.ZipFile(BASE)as archive:
        consumer=next(r for r in source_obstacles(archive)if r['id']==source_consumer_id)
        record=consumer['record'];raw=archive.read(record['shapeName'].lstrip('/'));local,meta=payload_triangles(raw)
        source=actual_points(local.reshape(-1,3),record).reshape(-1,3,3)
    index=TerrainIndex(v,t);before=index.compare_triangles(source,burial_screen=False,include_all_pairs=True)
    classified=[dict(source_facet=si,generated_facet=gi,**classify_contact(source[si],v[t[gi]]))for si,gi in before['all_contact_pairs']]
    actual=[r for r in classified if r['classification'] in ('transverse interior/interior crossing','coplanar positive-area overlap')]
    if not actual:raise ValueError('No actual source penetration qualifies this conservative trim')
    footprint=shapely.union_all(shapely.polygons(source[:,:,:2]))
    nv,nt,report=trim_generated_projection(v,t,footprint)
    after=TerrainIndex(nv,nt).compare_triangles(source,burial_screen=False,include_all_pairs=True)
    after_classified=[dict(source_facet=si,generated_facet=gi,**classify_contact(source[si],nv[nt[gi]]))for si,gi in after['all_contact_pairs']]
    output.mkdir(parents=True);new=output/prototype_id;new.mkdir()
    np.savez_compressed(new/'geometry.npz',vertices=nv,triangles=nt,road_anchors=a['road_anchors'],source_targets=a['source_targets'])
    origin=nv.mean(0);(new/'shape.dae').write_bytes(textured_dae(nv-origin,nt,nv[:,:2]/8.,row['material_slot'],prototype_id))
    report.update({'source_consumer':consumer,'source_dae_sha256':hashlib.sha256(raw).hexdigest(),'source_geometry_metadata':meta,
        'actual_penetrations_before':actual,'contacts_after':after_classified,'prepared_geometry_sha256':sha(geometry),
        'source_footprint_area_m2':float(footprint.area),'source_footprint_policy':'Actual all-instantiated source surface triangles, conservative XY exclusion only after proven 3D penetration; not a claim source is a solid',
        'native_ready':False,'remaining_gates':['Trimmed boundary source-height closure','Complete regional/endcap integration','Full original scenery/Forest clearance','Native observation']})
    row=dict(row,geometry_sha256=sha(new/'geometry.npz'),dae_sha256=sha(new/'shape.dae'),dae_origin=origin.tolist(),generated_trim=report)
    save(output/'reports.json',[row]);save(output/'trim_report.json',report)
    save(output/'manifest.json',{'schema':'nsjt-p40r-qualified-collar-trim/1','prepared':str(prepared),'prototype_id':prototype_id,'source_consumer':source_consumer_id,
        'triangles':len(nt),'removed_projected_area_m2':report['removed_projected_area_m2'],'actual_penetrations_before':len(actual),
        'actual_penetrations_after':sum(r['classification'] in ('transverse interior/interior crossing','coplanar positive-area overlap')for r in after_classified),
        'native_ready':False,'original_source_changed':False,'physical_road_changed':False,
        'input_hashes':{str(p):sha(p)for p in(BASE,geometry,prepared/'reports.json',Path(__file__))}})
    return report

def boundary_before_after_ledger(terrain,output,prepared=None):
    """Revisit the exact frozen 21 samples against actual successor triangles.

    All equidistant generated facets and all distinct heights are recorded.
    A convenient nearest Z never replaces an incompatible original branch.
    This bounded ledger is not complete world boundary or collision acceptance.
    """
    from p40r_clearance import TerrainIndex
    prepared=Path(prepared or DATA/'p40r/boundaries07');terrain=Path(terrain);output=Path(output)
    if output.exists():raise ValueError('Fresh before/after ledger output required')
    records=load(prepared/'conflict_regions.json');index=TerrainIndex.from_npz(terrain);actual_tree=shapely.STRtree(index.polys);segments=np.load(prepared/'upper_exterior_constraints.npz')['segments']
    projection=first_hit_projection([r['point_world_xyz_m'][:2]for r in records['samples']],segments);out=[]
    for k,row in enumerate(records['samples']):
        xy=np.array(row['point_world_xyz_m'][:2]);p=Point(xy);ids=actual_tree.query_nearest(p,all_matches=True);candidates=[]
        for i in np.atleast_1d(ids):
            tri=index.tri[i];polygon=shapely.Polygon(tri[:,:2])
            line=shapely.shortest_line(p,polygon);point=xy if line.is_empty else np.asarray(line.coords[-1])
            bc=np.linalg.solve((tri[1:,:2]-tri[0,:2]).T,point-tri[0,:2]);z=float(tri[0,2]+bc@(tri[1:,2]-tri[0,2]));gap=float(np.linalg.norm(point-xy))
            candidates.append({'triangle_index':int(i),'nearest_world_xyz':[*point.tolist(),z],'xy_gap_m':gap,
                'residual_to_original_facet_z_m':z-row['source_surface_z_m'],
                'residual_to_qualified_upper_contour_z_m':z-float(projection['foot'][k,2])})
        heights=np.array([r['nearest_world_xyz'][2]for r in candidates]);residual=np.array([r['residual_to_original_facet_z_m']for r in candidates]);gap=min(r['xy_gap_m']for r in candidates)
        distinct=bool(np.ptp(heights)>.1);within=bool(gap<=.1 and np.all(abs(residual)<=.1)and not distinct)
        status='BoundedOriginalSampleWithinScreen' if within else'OutsideGeneratedFootprint' if gap>.1 else'MultivaluedGeneratedHeights' if distinct else'ResidualExceedsScreen'
        out.append(dict(row,successor={'status':status,'actual_triangle_candidates':candidates,'maximum_absolute_original_height_residual_m':float(max(abs(residual))),
            'minimum_xy_gap_m':gap,'distinct_generated_heights_over_0_1m':distinct,
            'qualified_upper_contour_foot_world_xyz':projection['foot'][k].tolist(),
            'qualified_upper_minus_original_facet_z_m':float(projection['foot'][k,2]-row['source_surface_z_m']),
            'effective_native_surface':'Unknown','original_branch_preserved':True}))
    groups=[]
    for group in records['groups']:
        rows=[r for r in out if r['sample_id']in group['sample_ids']];groups.append(dict(group,
            successor_sample_status_counts={s:sum(r['successor']['status']==s for r in rows)for s in sorted({r['successor']['status']for r in rows})},
            maximum_successor_absolute_original_facet_residual_m=max(r['successor']['maximum_absolute_original_height_residual_m']for r in rows)))
    output.mkdir(parents=True);save(output/'before_after.json',{'schema':'nsjt-p40r-exact-original-sample-ledger/1','groups':groups,'samples':out,
        'sample_count':len(out),'region_count':len(groups),'status_counts':{s:sum(r['successor']['status']==s for r in out)for s in sorted({r['successor']['status']for r in out})},
        'screen_m':.1,'terrain':str(terrain),'terrain_sha256':sha(terrain),'source_provenance_sha256':sha(prepared/'conflict_regions.json'),
        'old_foundation_evidence_retained':True,'old_foundation_constraints_adopted':False,'original_source_changed':False,
        'limits':['Exact 21 historical sample revisit only, not complete boundary closure','Nearest XY triangle heights are geometric evidence, not native LOD/material ownership','Road collar prototypes and endcaps are separate unresolved geometry layers','No native visual/contact verification']})
    return load(output/'before_after.json')

if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--output',type=Path,required=True);p.add_argument('--context',type=Path,default=DEFAULT_CONTEXT);a=p.parse_args();print(json.dumps(build(a.output,a.context)))
