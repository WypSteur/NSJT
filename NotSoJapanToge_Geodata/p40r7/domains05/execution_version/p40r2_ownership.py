"""Unified generated-surface ownership; source stages and physical deck read-only.

Existing collar footprints replace regional facets. Both sides use one exact
piecewise-linear edge authority and shared vertices. This is a geometry
compiler, not a native contact verifier or a source-geometry Boolean editor.
"""
from __future__ import annotations
import argparse,json,time
from pathlib import Path
import numpy as np
import shapely
from shapely.geometry import Point,LineString,Polygon,mapping
from p40_context import DATA,BASE,BASE_SHA,load,save,sha
from p40_terrain import boundary_edges

DEFAULT={'schema':'nsjt-generated-ownership-policy/1','coordinate_tolerance_m':1e-7,
         'height_ambiguity_m':1e-5,'minimum_projected_facet_area_m2':1e-12,
         'role_names':{'0':'regional','1':'qualified_3d_collar','2':'generated_transition'},
         'collision_policy':'Preserve regional chunk collision setting; qualified collars remain explicit generated ownership, never a hidden support floor'}

class VertexPool:
    def __init__(self,tolerance):self.tolerance=tolerance;self.vertices=[];self.lookup={};self.maximum_snap_m=0.;self.snap_count=0
    def add(self,point):
        p=np.asarray(point,float)
        if not np.isfinite(p).all():raise ValueError('Nonfinite generated point')
        key=tuple(np.floor(p/self.tolerance+.5).astype(np.int64));choices=[]
        for dx in(-1,0,1):
            for dy in(-1,0,1):
                for dz in(-1,0,1):
                    for j in self.lookup.get((key[0]+dx,key[1]+dy,key[2]+dz),[]):
                        gap=np.linalg.norm(self.vertices[j]-p)
                        if gap<=self.tolerance:choices.append((float(gap),j))
        if choices:
            gap,j=min(choices);self.maximum_snap_m=max(self.maximum_snap_m,gap);self.snap_count+=int(gap>0);return j
        j=len(self.vertices);self.vertices.append(p.copy());self.lookup.setdefault(key,[]).append(j);return j

class EdgeAuthority:
    def __init__(self,vertices,triangles,config):
        self.config=config;v=np.asarray(vertices,float);t=np.asarray(triangles,int);e=boundary_edges(v,t)
        self.edges=v[e];good=np.linalg.norm(self.edges[:,1,:2]-self.edges[:,0,:2],axis=1)>1e-10;self.edges=self.edges[good]
        self.tree=shapely.STRtree(shapely.linestrings(self.edges[:,:,:2]));self.queries=0;self.maximum_xy_correction_m=0.
    def point(self,xy):
        p=np.asarray(xy,float);tol=self.config['coordinate_tolerance_m'];candidate=[]
        for i in self.tree.query(Point(p),predicate='dwithin',distance=tol):
            a,b=self.edges[i];d=b-a;u=np.clip((p-a[:2])@d[:2]/(d[:2]@d[:2]),0,1);foot=a+u*d
            if u<tol/max(np.linalg.norm(d[:2]),tol):foot=a.copy()
            elif 1-u<tol/max(np.linalg.norm(d[:2]),tol):foot=b.copy()
            if np.linalg.norm(foot[:2]-p)<=tol:candidate.append((float(np.linalg.norm(foot[:2]-p)),int(i),foot))
        if not candidate:return None
        if np.ptp([r[2][2]for r in candidate])>self.config['height_ambiguity_m']:raise ValueError('Distinct qualified collar heights at one integration edge; explicit multilayer ownership required')
        gap,_,foot=min(candidate,key=lambda r:(r[0],r[1]));self.maximum_xy_correction_m=max(self.maximum_xy_correction_m,gap);self.queries+=1
        return foot

def _parts(g):
    if g.is_empty:return []
    if g.geom_type=='Polygon':return [g]
    return [p for child in getattr(g,'geoms',[])for p in _parts(child)]

def _barycentric(xy,triangle):
    t=np.asarray(triangle,float);p=np.asarray(xy,float)
    bc=np.linalg.solve((t[1:,:2]-t[0,:2]).T,(p-t[0,:2]).T).T
    return t[0,2]+bc@(t[1:,2]-t[0,2])

def densify_ring(coords,points,tree,tolerance):
    """Insert all already established vertices on a polygon ring edge."""
    ring=np.asarray(coords,float);out=[]
    for a,b in zip(ring[:-1],ring[1:]):
        d=b-a;den=d@d
        if den<tolerance*tolerance:continue
        cuts=[(0.,a)]
        for i in tree.query(LineString([a,b]),predicate='dwithin',distance=tolerance):
            p=points[i];u=float((p-a)@d/den)
            if u<=tolerance/np.sqrt(den)or u>=1-tolerance/np.sqrt(den):continue
            foot=a+u*d
            if np.linalg.norm(p-foot)<=tolerance:cuts.append((u,foot))
        cuts.sort(key=lambda r:r[0])
        for _,p in cuts:
            if not out or np.linalg.norm(p-out[-1])>tolerance:out.append(p)
    if out:out.append(out[0])
    return np.asarray(out)

def _densify_polygon(p,points,tree,tolerance):
    return Polygon(densify_ring(p.exterior.coords,points,tree,tolerance),
        [densify_ring(r.coords,points,tree,tolerance)for r in p.interiors])

def compile_mesh(regional_vertices,regional_triangles,collar_vertices,collar_triangles,regional_owners=None,config=None):
    c=dict(DEFAULT,**(config or {}));tol=c['coordinate_tolerance_m'];rv=np.asarray(regional_vertices,float);rt=np.asarray(regional_triangles,int);cv=np.asarray(collar_vertices,float);ct=np.asarray(collar_triangles,int)
    if not len(ct)or not len(rt):raise ValueError('Both active regional and qualified collar geometry required')
    if np.any(np.linalg.norm(np.cross(cv[ct[:,1]]-cv[ct[:,0]],cv[ct[:,2]]-cv[ct[:,0]]),axis=1)<1e-12):raise ValueError('Degenerate collar geometry')
    owners=np.zeros(len(rt),int)if regional_owners is None else np.asarray(regional_owners,int)
    if len(owners)!=len(rt):raise ValueError('Regional owner count mismatch')
    rpolys=shapely.polygons(rv[rt,:2]);cpolys=shapely.polygons(cv[ct,:2]);footprint=shapely.union_all(cpolys)
    if not footprint.is_valid:raise ValueError('Invalid collar footprint')
    # Actual source and road layers are never included in this generated-only
    # carve. Their XY projection is not treated as solid occupancy.
    tree=shapely.STRtree(rpolys);candidate=np.unique(tree.query(footprint,predicate='intersects'));changed=set();pieces={};cutpoints=[];removed=0.;cut_old_area=0.
    for i in candidate:
        p=rpolys[i];g=p.difference(footprint);delta=p.area-g.area
        if delta>c['minimum_projected_facet_area_m2']:
            changed.add(int(i));removed+=delta;cut_old_area+=p.area
            pieces[int(i)]=_parts(g)
            for part in pieces[int(i)]:cutpoints.extend(shapely.get_coordinates(part))
    authority=EdgeAuthority(cv,ct,c)
    # Every old collar edge vertex and every regional clipping vertex is one
    # topological authority. Densification propagates T-contact cuts to both
    # incident triangles rather than merely welding nearby triangle vertices.
    cutpoints.extend(authority.edges[:,:,:2].reshape(-1,2));cutpoints=np.asarray(cutpoints,float)
    cutpoints=np.unique(cutpoints,axis=0);point_tree=shapely.STRtree(shapely.points(cutpoints))
    touched=set(map(int,candidate))
    if len(cutpoints):touched.update(map(int,tree.query(shapely.points(cutpoints),predicate='dwithin',distance=tol)[1]))
    # Full-precision collar coordinates are registered first. No rounding of a
    # protected road edge is allowed to create the previous numerical slivers.
    pool=VertexPool(tol)
    for p in cv:pool.add(p)
    faces=[];out_owners=[];roles=[];parents=[];regheightchanges=[];regional_map={};numeric_collapses=[];transition_controls=[]
    def emit(poly,tri,owner,role,parent,use_authority):
        if poly.minimum_clearance<=2*tol and poly.area<=tol*poly.length:
            numeric_collapses.append({'parent':int(parent),'role':int(role),'projected_area_m2':float(poly.area),'minimum_clearance_m':float(poly.minimum_clearance),'policy':'Sub-coordinate-tolerance generated clipping sliver; bounded by tolerance times perimeter, never a protected source facet'})
            return
        dense=_densify_polygon(poly,cutpoints,point_tree,tol)
        if dense.is_empty or dense.area<=c['minimum_projected_facet_area_m2']:return
        if not dense.is_valid:raise ValueError('Integration polygon invalid after shared-edge densification: parent '+str(parent)+' role '+str(role)+' '+shapely.is_valid_reason(dense))
        for part in shapely.get_parts(shapely.constrained_delaunay_triangles(dense)):
            xy=np.asarray(part.exterior.coords)[:-1]
            if len(xy)!=3 or part.area<=c['minimum_projected_facet_area_m2']:continue
            zz=_barycentric(xy,tri);ids=[];changed_control=False
            for p,z in zip(xy,zz):
                auth=authority.point(p)if use_authority else None
                if auth is None:point=np.r_[p,z]
                else:
                    point=auth
                    if abs(point[2]-z)>1e-8:
                        changed_control=True;regheightchanges.append({'regional_parent':int(parent),'world_xy':p.tolist(),'old_generated_z':float(z),'owned_collar_z':float(point[2]),'change_m':float(point[2]-z)})
                ids.append(pool.add(point))
            xyz=np.asarray([pool.vertices[j]for j in ids])
            if len(set(ids))<3 or np.linalg.norm(np.cross(xyz[1]-xyz[0],xyz[2]-xyz[0]))<1e-12:continue
            if np.cross(xyz[1]-xyz[0],xyz[2]-xyz[0])[2]<0:ids.reverse()
            actual_role=2 if role==0 and changed_control else role
            if actual_role==2:transition_controls.append({'output_triangle':len(faces),'regional_parent':int(parent),'owner':int(owner),'base_generated_triangle_world_xyz':np.asarray(tri).tolist(),'owned_control_triangle_world_xyz':xyz.tolist(),'policy':'Actual generated-only seam construction control; one-ring transition width/slope UNQUALIFIED, must be redesigned/checked before readiness'})
            faces.append(ids);out_owners.append(int(owner));roles.append(int(actual_role));parents.append(int(parent))
    for i,f in enumerate(rt):
        if i not in touched:
            ids=[]
            for j in f:
                j=int(j)
                if j not in regional_map:regional_map[j]=pool.add(rv[j])
                ids.append(regional_map[j])
            faces.append(ids);out_owners.append(int(owners[i]));roles.append(0);parents.append(i)
        else:
            for p in pieces.get(i,[rpolys[i]]):emit(p,rv[f],owners[i],0,i,True)
    regional_count=len(faces);collar_owner=int(owners.max(initial=-1))+1
    for i,f in enumerate(ct):emit(cpolys[i],cv[f],collar_owner,1,i,False)
    v=np.asarray(pool.vertices);t=np.asarray(faces,int);out_owners=np.asarray(out_owners,int);roles=np.asarray(roles,np.uint8);parents=np.asarray(parents,int)
    # Compact unused pre-registered vertices; exact retained point values and
    # per-facet provenance survive the stable index migration.
    used=np.unique(t);remap=np.full(len(v),-1,int);remap[used]=np.arange(len(used));v=v[used];t=remap[t]
    report={'schema':'nsjt-p40r2-generated-ownership/1','original_regional_triangles':len(rt),'original_collar_triangles':len(ct),'generated_footprint_m2':float(footprint.area),
        'regional_candidate_triangles':len(candidate),'regional_cut_parent_triangles':len(changed),'regional_conformance_parent_triangles':len(touched),
        'regional_removed_projected_area_m2':float(removed),'regional_cut_parent_original_area_m2':float(cut_old_area),'unaffected_regional_parent_triangles':len(rt)-len(touched),
        'regional_output_triangles':regional_count,'collar_output_triangles':len(t)-regional_count,'vertices':len(v),'triangles':len(t),
        'maximum_generated_coordinate_weld_m':float(pool.maximum_snap_m),'generated_coordinate_welds':pool.snap_count,
        'maximum_regional_edge_height_change_m':max([abs(r['change_m'])for r in regheightchanges],default=0.),'regional_height_change_queries':len(regheightchanges),
        'unqualified_transition_control_triangles':len(transition_controls),'role_counts':{str(int(k)):int(sum(roles==k))for k in np.unique(roles)},
        'numerically_collapsed_generated_fragments':len(numeric_collapses),'numerically_collapsed_projected_area_m2':sum(r['projected_area_m2']for r in numeric_collapses),
        'protected_source_changed':False,'protected_road_changed':False,'native_ready':False,
        'remaining_gates':['Actual boundary classification and source-qualified closure','Full source/road/Forest clearance','Surface-role interpolation accuracy','Native visual/contact behavior'],
        'config':c}
    return {'vertices':v,'triangles':t,'owners':out_owners,'roles':roles,'parent_triangle':parents,'report':report,'height_changes':regheightchanges,'numeric_collapses':numeric_collapses,'transition_controls':transition_controls,'collar_footprint':footprint}

def compile_ownership(regional_dir,collar_dir,output,config=None):
    started=time.perf_counter();regional_dir=Path(regional_dir);collar_dir=Path(collar_dir);output=Path(output)
    if output.exists():raise ValueError('Fresh unified terrain output required')
    if sha(BASE)!=BASE_SHA:raise ValueError('Frozen functional world changed')
    rp=regional_dir/'regional_geometry.npz';cp=collar_dir/'overlay/collar_geometry.npz';rm=load(regional_dir/'manifest.json');r=np.load(rp);col=np.load(cp)
    rtri=r['triangles'];owners=r['owners']if'owners'in r.files else np.zeros(len(rtri),int)
    if 'owners'not in r.files:
        for i,chunk in enumerate(rm['chunks']):a,b=chunk['triangle_range'];owners[a:b]=i
    result=compile_mesh(r['vertices'],rtri,col['vertices'],col['triangles'],owners,config)
    output.mkdir(parents=True);np.savez_compressed(output/'unified_geometry.npz',**{k:result[k]for k in('vertices','triangles','owners','roles','parent_triangle')})
    e=boundary_edges(result['vertices'],result['triangles']);np.savez_compressed(output/'boundary_edges.npz',indices=e,segments=result['vertices'][e])
    domain=shapely.union_all([shapely.geometry.shape(load(regional_dir/'domain.geojson')),result['collar_footprint']]);save(output/'domain.geojson',mapping(domain));save(output/'collar_ownership.geojson',mapping(result['collar_footprint']));save(output/'regional_edge_height_changes.json',result['height_changes']);save(output/'numeric_generated_fragments.json',result['numeric_collapses']);save(output/'transition_controls.json',result['transition_controls'])
    chunks=[]
    for i,chunk in enumerate(rm['chunks']):
        ids=np.flatnonzero(result['owners']==i);chunks.append(dict(chunk,owner=i,source_triangle_range=chunk['triangle_range'],triangle_range=[int(ids[0]),int(ids[-1]+1)]if len(ids)else[0,0]))
    collar_owner=int(owners.max(initial=-1))+1;ids=np.flatnonzero(result['owners']==collar_owner);chunks.append({'id':'p40r2_qualified_3d_collars','owner':collar_owner,'triangle_range':[int(ids[0]),int(ids[-1]+1)],'collisionType':'Visible Mesh Final','provenance':'Eleven immutable qualified local prototypes conformed into generated-only regional ownership; native collision Unknown'})
    report=dict(result['report'],boundary_edges=len(e),chunks=chunks,regional_dir=str(regional_dir),collar_dir=str(collar_dir),
        input_hashes={str(p):sha(p)for p in(BASE,rp,cp,regional_dir/'manifest.json',collar_dir/'manifest.json',Path(__file__))},
        artifact_hashes={p.name:sha(p)for p in output.iterdir()if p.is_file()})
    save(output/'ownership_manifest.json',report);save(output/'build_metrics.json',{'elapsed_seconds':time.perf_counter()-started})
    return report

def finite_transition_candidate(ownership_dir,regional_dir,collar_dir,output,widths=(80.,160.,320.),maximum_slope_degrees=45.):
    """Try finite generated-only influence bands; keep immutable seam controls.

    The compact quintic displacement becomes zero at its declared outer edge.
    Original source-rim controls and all qualified collar vertices stay fixed.
    An impossible narrow source/road interface is retained as a quantified
    rejection, never filled with an unqualified vertical wall.
    """
    from p40r_clearance import TerrainIndex
    from p40r_terrain import SegmentConstraints
    ownership_dir=Path(ownership_dir);regional_dir=Path(regional_dir);collar_dir=Path(collar_dir);output=Path(output)
    if output.exists():raise ValueError('Fresh finite-transition output required')
    if sha(BASE)!=BASE_SHA:raise ValueError('Frozen functional world changed')
    a=np.load(ownership_dir/'unified_geometry.npz');v=a['vertices'].copy();t=a['triangles'];roles=a['roles'].copy();own=a['owners'];parents=a['parent_triangle'];col=np.load(collar_dir/'overlay/collar_geometry.npz');authority=EdgeAuthority(col['vertices'],col['triangles'],DEFAULT)
    reg_used=np.zeros(len(v),bool);reg_used[np.unique(t[roles!=1])]=True;fixed_collar=np.zeros(len(v),bool);fixed_collar[np.unique(t[roles==1])]=True
    candidates=np.flatnonzero(reg_used);xy=v[candidates,:2];near=authority.tree.query_nearest(shapely.points(xy),all_matches=False);rows,edge_ids=near;ordered=np.empty(len(xy),int);ordered[rows]=edge_ids
    edges=authority.edges[ordered];d=edges[:,1]-edges[:,0];u=np.clip(np.sum((xy-edges[:,0,:2])*d[:,:2],axis=1)/np.sum(d[:,:2]**2,axis=1),0,1);foot=edges[:,0]+u[:,None]*d;distance=np.linalg.norm(foot[:,:2]-xy,axis=1)
    active=distance<max(widths);ids=candidates[active];distance=distance[active];foot=foot[active];xy=v[ids,:2]
    regional=TerrainIndex.from_npz(regional_dir/'regional_geometry.npz');heights=regional.sample(xy);old_z=[];missing=[];multiple=[]
    for j,(p,values)in enumerate(zip(xy,heights)):
        if not values:
            # GEOS/full-precision collar canonicalization can place a shared
            # seam a few nanometres beyond a seven-decimal old regional edge.
            nearest=regional.tree.query_nearest(Point(p),all_matches=True);poss=[]
            for ti in np.atleast_1d(nearest):
                tri=regional.tri[ti];poly=shapely.Polygon(tri[:,:2]);line=shapely.shortest_line(Point(p),poly)
                q=p if line.is_empty else np.asarray(line.coords[-1])
                if np.linalg.norm(q-p)<=1e-6:poss.append((int(ti),float(_barycentric(q[None],tri)[0])))
            values=poss
        if not values:missing.append(int(ids[j]));old_z.append(float(v[ids[j],2]));continue
        z=np.array([r[1]for r in values])
        if np.ptp(z)>.1:multiple.append({'vertex':int(ids[j]),'heights':z.tolist()})
        old_z.append(float(z[0]))
    old_z=np.asarray(old_z);source=np.load(DATA/'p40r/boundaries07/upper_exterior_constraints.npz')['segments'];source_d,source_z,_=SegmentConstraints(source,upper_exterior_ownership=True).nearest(xy)
    source_fixed=(source_d<1e-5)&(abs(old_z-source_z)<.1);conflicting_shared=source_fixed&fixed_collar[ids]&(abs(v[ids,2]-old_z)>.1)
    attempts=[];best=None
    for width in widths:
        q=v.copy();x=np.clip(1-distance/width,0,1);weight=x*x*x*(10-15*x+6*x*x);z=old_z+weight*(foot[:,2]-old_z)
        z[source_fixed]=old_z[source_fixed];z[fixed_collar[ids]]=v[ids[fixed_collar[ids]],2]
        q[ids,2]=z;changed=np.zeros(len(v),bool);changed[ids]=abs(z-v[ids,2])>1e-7;affected=np.any(changed[t],axis=1)&(roles!=1)
        tri=q[t[affected]];normal=np.cross(tri[:,1]-tri[:,0],tri[:,2]-tri[:,0]);length=np.linalg.norm(normal,axis=1);slope=np.degrees(np.arccos(np.clip(abs(normal[:,2])/np.maximum(length,1e-30),0,1)))
        worst=np.argsort(-slope)[:20];ti=np.flatnonzero(affected);evidence=[{'triangle':int(ti[j]),'slope_degrees':float(slope[j]),'world_triangle':tri[j].tolist(),'source_boundary_distance_m':[float(x)for x in SegmentConstraints(source,upper_exterior_ownership=True).nearest(tri[j,:,:2])[0]]}for j in worst]
        record={'width_m':float(width),'affected_vertices':int(changed.sum()),'affected_triangles':int(affected.sum()),'maximum_affected_triangle_slope_degrees':float(slope.max(initial=0)),'triangles_above_declared_landscape_slope':int((slope>maximum_slope_degrees).sum()),'fixed_original_source_rim_vertices':int(source_fixed.sum()),'conflicting_shared_source_collar_vertices':int(conflicting_shared.sum()),'missing_regional_reference_vertices':len(missing),'multivalued_regional_reference_vertices':len(multiple),'worst_slope_witnesses':evidence}
        record['status']='BoundedGeometryProfilePassedPendingClearance'if not(record['triangles_above_declared_landscape_slope']or conflicting_shared.any()or missing or multiple)else'RejectedFiniteBand'
        attempts.append(record);score=(record['conflicting_shared_source_collar_vertices'],record['missing_regional_reference_vertices'],record['triangles_above_declared_landscape_slope'],record['maximum_affected_triangle_slope_degrees'])
        if best is None or score<best[0]:best=(score,q,affected,record)
    _,q,affected,chosen=best;new_roles=roles.copy();new_roles[affected]=2
    output.mkdir(parents=True);np.savez_compressed(output/'unified_geometry.npz',vertices=q,triangles=t,owners=own,roles=new_roles,parent_triangle=parents)
    band=shapely.geometry.shape(load(collar_dir/'overlay/collar_union.geojson')).buffer(chosen['width_m']).intersection(shapely.geometry.shape(load(ownership_dir/'domain.geojson')))
    save(output/'finite_transition_domain.geojson',mapping(band));save(output/'attempts.json',attempts)
    conflicts=[{'vertex':int(i),'world_xyz':v[i].tolist(),'old_regional_z_m':float(z),'qualified_upper_source_z_m':float(s),'height_difference_m':float(v[i,2]-z),'source_distance_m':float(sd)}for i,z,s,sd in zip(ids[conflicting_shared],old_z[conflicting_shared],source_z[conflicting_shared],source_d[conflicting_shared])]
    save(output/'shared_source_collar_conflicts.json',conflicts);save(output/'missing_reference_vertices.json',missing);save(output/'multivalued_reference_vertices.json',multiple)
    manifest={'schema':'nsjt-p40r2-finite-transition/1','selected_attempt':chosen,'attempts':len(attempts),'native_ready':False,'original_source_changed':False,'physical_road_changed':False,
        'geometry_status':'Rejected engineering witness; do not activate'if chosen['status'].startswith('Rejected')else'Geometric slope profile only; complete physical QA required',
        'design_profile':{'maximum_generated_landscape_slope_degrees':maximum_slope_degrees,'width_search_m':list(widths),'blend':'Quintic compact support (1-d/width)^3*(10-15*(1-d/width)+6*(1-d/width)^2), finiteband only; zero displacement/derivatives atouterwidth; fixed source rim and exact collar authority'},
        'input_hashes':{str(p):sha(p)for p in(BASE,ownership_dir/'unified_geometry.npz',regional_dir/'regional_geometry.npz',collar_dir/'overlay/collar_geometry.npz',Path(__file__))},'geometry_sha256':sha(output/'unified_geometry.npz')}
    save(output/'transition_manifest.json',manifest);return manifest

def _half_polygon(xy,values,negative=True):
    out=[];xy=np.asarray(xy);values=np.asarray(values)
    for i in range(len(xy)):
        a,b=xy[i],xy[(i+1)%len(xy)];za,zb=values[i],values[(i+1)%len(xy)];ina=za<=0 if negative else za>=0;inb=zb<=0 if negative else zb>=0
        if ina:out.append(a)
        if ina!=inb:out.append(a+(b-a)*za/(za-zb))
    return Polygon(out)if len(out)>=3 else Polygon()

def reconstruct_historical_source_patch(geometry_path,output,radii=(.5,1.,2.,4.,8.)):
    """Bounded source-plane transition search for exact historical sample1822.

    Heights beyond the source facet are explicitly generated design values.
    The source is not edited, and qualified collar vertices stay fixed. A
    successful sample alone cannot pass slope/clearance or world acceptance.
    """
    from p40r_clearance import TerrainIndex
    geometry_path=Path(geometry_path);output=Path(output)
    if output.exists():raise ValueError('Fresh source patch attempt output required')
    a=np.load(geometry_path);v=a['vertices'];t=a['triangles'];roles=a['roles'];source=next(r for r in load(DATA/'p40r/boundaries07/conflict_regions.json')['samples']if r['sample_id']=='p40r_boundary_sample_1822');center=np.asarray(source['point_world_xyz_m'][:2]);facet=np.asarray(source['source_triangle_world_xyz_m']);plane=_barycentric(v[:,:2],facet);distance=np.linalg.norm(v[:,:2]-center,axis=1);fixed=np.zeros(len(v),bool);fixed[np.unique(t[roles==1])]=True;attempts=[];best=None
    for radius in radii:
        weight=np.clip(1-distance/radius,0,1);weight=weight**3*(10-15*weight+6*weight**2);wanted=v[:,2]+weight*(plane-v[:,2]);conflicts=fixed&(abs(wanted-v[:,2])>.1);z=wanted.copy();z[fixed]=v[fixed,2];q=v.copy();q[:,2]=z;changed=abs(z-v[:,2])>1e-8;affected=np.any(changed[t],axis=1)&(roles!=1);tri=q[t[affected]];normal=np.cross(tri[:,1]-tri[:,0],tri[:,2]-tri[:,0]);slope=np.degrees(np.arccos(np.clip(abs(normal[:,2])/np.maximum(np.linalg.norm(normal,axis=1),1e-30),0,1)));values=TerrainIndex(q,t).sample(center[None])[0];residual=[h-source['source_surface_z_m']for _,h in values];record={'radius_m':radius,'affected_vertices':int(changed.sum()),'affected_triangles':int(affected.sum()),'fixed_collar_constraints_over_0_1m':int(conflicts.sum()),'maximum_affected_slope_degrees':float(slope.max(initial=0)),'affected_triangles_over_45_degrees':int((slope>45).sum()),'actual_sample_source_height_residuals_m':list(map(float,residual)),'source_plane_z_at_sample':float(_barycentric(center[None],facet)[0])};record['status']='BoundedGeometryProfilePassedPendingClearance'if residual and max(abs(x)for x in residual)<=.1 and not conflicts.any()and not np.any(slope>45)else'RejectedSourcePatch'
        attempts.append(record);score=(record['fixed_collar_constraints_over_0_1m'],record['affected_triangles_over_45_degrees'],max([abs(x)for x in residual],default=1e9));
        if best is None or score<best[0]:best=(score,q,affected,record)
    _,q,affected,selected=best;new_roles=roles.copy();new_roles[affected]=2;output.mkdir(parents=True);np.savez_compressed(output/'unified_geometry.npz',vertices=q,triangles=t,owners=a['owners'],roles=new_roles,parent_triangle=a['parent_triangle']);save(output/'attempts.json',attempts);save(output/'source_control.json',source)
    manifest={'schema':'nsjt-p40r2-historical-source-patch/1','selected_attempt':selected,'source_facet_world_xyz':facet.tolist(),'center_world_xy':center.tolist(),'design':'Compact quintic generated transition toward explicitly extrapolated original facet plane; zero influence outside selected radius; original source and qualifiedcollars unchanged','source_original_changed':False,'native_ready':False,'remaining_gates':['Full source/road/Forest clearance','Actual generated interval/boundary continuity','Native observation'],'input_geometry':str(geometry_path),'input_geometry_sha256':sha(geometry_path),'geometry_sha256':sha(output/'unified_geometry.npz')};save(output/'patch_manifest.json',manifest);return manifest

def bounded_crossing02_search(output):
    """One declared smaller local interval, not an unrestricted route search."""
    from p40r_boundaries import build_road_collar_prototypes
    output=Path(output)
    profile={'target_probe_mode':'first_outward_3d_contact','along_road_half_length_m':2.,'along_step_m':1.,
        'outward_bearings_degrees':[-75.,-60.,-45.,-30.,-15.,0.,15.,30.,45.,60.,75.],
        'outward_probe_grades':[-.75,-.5,-.25,0.,.25,.5,.75],
        'maximum_landscape_slope_degrees':45.,'outward_distances_m':[16.,32.,64.,96.,128.,192.,256.,384.],
        'target_policy':'First actual outward3Dcontact from each frozenroad anchor; smaller4m local interval, immutable source/road, no skipped occluder or arbitrary wall'}
    result=build_road_collar_prototypes(output,profile,[2]);rows=load(output/'reports.json');reasons={}
    for r in rows:
        for a in r.get('attempts',[]):
            key=a.get('rejected','Unknown');reasons[key]=reasons.get(key,0)+1
    save(output/'bounded_search_disposition.json',{'schema':'nsjt-p40r2-bounded-source-road-crossing/1','crossing_index':2,'new_scope':'4m local longitudinal interval,11bearings×7probegrades,384m reachcap,45degree actual triangle slope','generated':result['generated_prototypes'],'rejection_counts':reasons,'source_qualified_crossing':rows[0]['crossing'],'status':'Local candidate requires integration/independentQA'if result['generated_prototypes']else'No qualified local generated strip in declared bounded search; not proof all multi-surface landscapes impossible','original_source_changed':False,'physical_road_changed':False,'native_ready':False})
    return load(output/'bounded_search_disposition.json')

def compile_layered_ownership(regional_dir,collar_dir,output,maximum_local_pieces=256):
    """Retain truly separated sheets; cut actual PL crossings without a wall.

    In a crossing's projected overlap the collar owns the generated lower
    branch. The regional upper branch is retained. Open edges between distinct
    layers remain separately attributed gates; a projected union is not a
    claim that those 3D boundaries are closed.
    """
    from shapely.ops import split
    started=time.perf_counter();regional_dir=Path(regional_dir);collar_dir=Path(collar_dir);output=Path(output)
    if output.exists():raise ValueError('Fresh layered ownership output required')
    if sha(BASE)!=BASE_SHA:raise ValueError('Frozen world changed')
    ra=np.load(regional_dir/'regional_geometry.npz');ca=np.load(collar_dir/'overlay/collar_geometry.npz');rv,rt=ra['vertices'],ra['triangles'];cv,ct=ca['vertices'],ca['triangles'];rp=shapely.polygons(rv[rt,:2]);cp=shapely.polygons(cv[ct,:2]);tree=shapely.STRtree(rp);pairs=tree.query(cp,predicate='intersects');carves={};contact_lines={};reports=[];separated_above=separated_below=0;coincident=0;minimum_separation=float('inf')
    for ci,ri in pairs.T:
        region=rp[ri].intersection(cp[ci])
        for polygon in _parts(region):
            if polygon.area<1e-12:continue
            xy=np.asarray(polygon.exterior.coords)[:-1];delta=_barycentric(xy,rv[rt[ri]])-_barycentric(xy,cv[ct[ci]])
            lo,hi=float(delta.min()),float(delta.max())
            if lo>1e-7:separated_above+=1;minimum_separation=min(minimum_separation,lo);continue
            if hi<-1e-7:separated_below+=1;minimum_separation=min(minimum_separation,-hi);continue
            if max(abs(lo),abs(hi))<=1e-7:carves.setdefault(int(ri),[]).append(polygon);coincident+=1;continue
            if not(lo<-1e-7 and hi>1e-7):continue # actual boundary-only contact
            lower=_half_polygon(xy,delta,True)
            if lower.area<1e-12:continue
            carves.setdefault(int(ri),[]).append(lower)
            linepoints=[]
            for j in range(len(xy)):
                k=(j+1)%len(xy)
                if abs(delta[j])<1e-9:linepoints.append(xy[j])
                if delta[j]*delta[k]<0:linepoints.append(xy[j]+(xy[k]-xy[j])*delta[j]/(delta[j]-delta[k]))
            if len(linepoints)<2:raise ValueError('Actual crossing without stable contact line')
            points=np.unique(np.round(linepoints,10),axis=0);ia,ib=np.unravel_index(np.argmax(np.linalg.norm(points[:,None]-points[None,:],axis=2)),(len(points),len(points)));line=np.array([points[ia],points[ib]])
            contact_lines.setdefault(int(ci),[]).append(line);reports.append({'regional_parent':int(ri),'collar_parent':int(ci),'minimum_regional_minus_collar_z_m':lo,'maximum_regional_minus_collar_z_m':hi,'contact_line_world_xyz':np.c_[line,_barycentric(line,cv[ct[ci]])].tolist(),'removed_projected_area_m2':float(lower.area)})
    rpieces={};cutpoints=[];removed=0.
    for i,parts in carves.items():
        g=rp[i].difference(shapely.union_all(parts));rpieces[i]=_parts(g);removed+=rp[i].area-g.area
        for part in rpieces[i]:cutpoints.extend(shapely.get_coordinates(part))
    cpieces={};subdivision_counts=[]
    for i,lines in contact_lines.items():
        pieces=[cp[i]];span=np.linalg.norm(np.ptp(cv[ct[i],:2],axis=0))*4+1
        # Extending contact support lines is a topology-only subdivision of an
        # unchanged flat collar facet, not a new geometric wall/normal change.
        for line in lines:
            direction=line[1]-line[0];direction/=np.linalg.norm(direction);mid=line.mean(0);support=LineString([mid-direction*span,mid+direction*span]);updated=[]
            for p in pieces:updated.extend(_parts(split(p,support)))
            pieces=updated
            if len(pieces)>maximum_local_pieces:raise ValueError('Layered intersection topology exceeds bounded local piece budget')
        cpieces[i]=pieces;subdivision_counts.append(len(pieces))
        for part in pieces:cutpoints.extend(shapely.get_coordinates(part))
    cutpoints.extend(cv[:,:2]);cutpoints=np.unique(np.asarray(cutpoints),axis=0);pointtree=shapely.STRtree(shapely.points(cutpoints));touched=set(carves)
    touched.update(map(int,tree.query(shapely.points(cutpoints),predicate='dwithin',distance=1e-7)[1]));pool=VertexPool(1e-8)
    for p in cv:pool.add(p)
    rm=load(regional_dir/'manifest.json');owners=np.zeros(len(rt),int)
    for i,chunk in enumerate(rm['chunks']):start,end=chunk['triangle_range'];owners[start:end]=i
    faces=[];outroles=[];outowners=[];parents=[];numeric=[];numeric_repairs=[]
    def emit(p,triangle,owner,role,parent):
        if p.area<=1e-12:return
        if p.minimum_clearance<=2e-8 and p.area<=p.length*1e-8:numeric.append(float(p.area));return
        dense=_densify_polygon(p,cutpoints,pointtree,1e-8)
        if not dense.is_valid:
            fixed=shapely.make_valid(dense);parts=_parts(fixed);union=shapely.union_all(parts);difference=float(p.symmetric_difference(union).area)
            if difference>p.length*1e-8:raise ValueError('Invalid layered polygon exceeds explicit numerical repair area bound: '+str(difference))
            numeric_repairs.append({'parent':int(parent),'role':int(role),'reason':shapely.is_valid_reason(dense),'symmetric_difference_area_m2':difference,'perimeter_times_1e_8m_bound_m2':float(p.length*1e-8),'retained_polygon_parts':len(parts),'nonpolygon_construction_parts':[g.geom_type for g in shapely.get_parts(fixed)if g.geom_type!='Polygon']})
            dense=union
        for part in shapely.get_parts(shapely.constrained_delaunay_triangles(dense)):
            xy=np.asarray(part.exterior.coords)[:-1]
            if part.area<=1e-12:continue
            z=_barycentric(xy,triangle);ids=[pool.add(np.r_[p,h])for p,h in zip(xy,z)]
            if len(set(ids))<3:continue
            q=np.asarray([pool.vertices[j]for j in ids])
            if np.cross(q[1]-q[0],q[2]-q[0])[2]<0:ids.reverse()
            faces.append(ids);outroles.append(role);outowners.append(owner);parents.append(parent)
    for i,f in enumerate(rt):
        if i not in touched:
            faces.append([pool.add(p)for p in rv[f]]);outroles.append(0);outowners.append(int(owners[i]));parents.append(i)
        else:
            for piece in rpieces.get(i,[rp[i]]):emit(piece,rv[f],int(owners[i]),0,i)
    collar_owner=int(owners.max())+1
    for i,f in enumerate(ct):
        for piece in cpieces.get(i,[cp[i]]):emit(piece,cv[f],collar_owner,1,i)
    v=np.asarray(pool.vertices);t=np.asarray(faces,int);used=np.unique(t);remap=np.full(len(v),-1,int);remap[used]=np.arange(len(used));v=v[used];t=remap[t];outowners=np.asarray(outowners,int);outroles=np.asarray(outroles,np.uint8);parents=np.asarray(parents,int)
    output.mkdir(parents=True);np.savez_compressed(output/'unified_geometry.npz',vertices=v,triangles=t,owners=outowners,roles=outroles,parent_triangle=parents);save(output/'crossing_ownership.json',reports)
    raw_edges=np.sort(np.concatenate([t[:,[0,1]],t[:,[1,2]],t[:,[2,0]]]),axis=1);edge_keys,inverse,incidence=np.unique(raw_edges,axis=0,return_inverse=True,return_counts=True);e=edge_keys[incidence==1];which=np.tile(np.arange(len(t)),3);junctions=[]
    for i in np.flatnonzero(incidence>2):
        facets=which[inverse==i];junctions.append({'edge':edge_keys[i].tolist(),'world_xyz':v[edge_keys[i]].tolist(),'facets':facets.tolist(),'roles':outroles[facets].tolist(),'parent_facets':parents[facets].tolist(),'incidence':int(incidence[i]),'status':'Unqualified explicit layer junction; independent actual-plane/contact review required'})
    save(output/'layer_junctions.json',junctions);np.savez_compressed(output/'boundary_edges.npz',indices=e,segments=v[e]);chunks=[]
    for i,c in enumerate(rm['chunks']):
        ids=np.flatnonzero(outowners==i);chunks.append(dict(c,owner=i,source_triangle_range=c['triangle_range'],triangle_range=[int(ids[0]),int(ids[-1]+1)]if len(ids)else[0,0]))
    ids=np.flatnonzero(outowners==collar_owner);chunks.append({'id':'p40r2_qualified_3d_collars','owner':collar_owner,'triangle_range':[int(ids[0]),int(ids[-1]+1)],'collisionType':'Visible Mesh Final'})
    save(output/'domain.geojson',mapping(shapely.geometry.shape(load(regional_dir/'domain.geojson')).union(shapely.union_all(cp))))
    save(output/'numerical_ring_repairs.json',numeric_repairs)
    report={'schema':'nsjt-p40r2-layered-ownership/1','vertices':len(v),'triangles':len(t),'role_counts':{str(int(k)):int(sum(outroles==k))for k in np.unique(outroles)},'original_regional_triangles':len(rt),'original_collar_triangles':len(ct),'actual_crossing_polygon_regions':len(reports),'coincident_polygon_regions':coincident,'retained_separated_regional_above_pairs':separated_above,'retained_separated_regional_below_pairs':separated_below,'minimum_retained_pair_vertical_separation_m':None if not np.isfinite(minimum_separation)else minimum_separation,'regional_removed_projected_area_m2':float(removed),'regional_cut_parent_triangles':len(carves),'regional_touched_parent_triangles':len(touched),'maximum_collar_subdivision_pieces':max(subdivision_counts,default=1),'numerical_fragment_count':len(numeric),'numerical_fragment_total_area_m2':sum(numeric),'numerical_ring_repairs':len(numeric_repairs),'maximum_ring_repair_symmetric_difference_m2':max([x['symmetric_difference_area_m2']for x in numeric_repairs],default=0.),'maximum_generated_coordinate_weld_m':pool.maximum_snap_m,'regional_height_changed':False,'collar_surface_height_changed':False,'boundary_edges':len(e),'unqualified_layer_junctions':len(junctions),'junction_incidence_histogram':{str(k):sum(r['incidence']==k for r in junctions)for k in sorted({r['incidence']for r in junctions})},'native_ready':False,'remaining_gates':['Independent actual3Dpenetration check','New free-edge source/layer ownership','Explicit 3/4facet layer junction disposition','Road/vehicle/source clearance','Interpolation on correctly typed sheets'],'chunks':chunks,'input_hashes':{str(p):sha(p)for p in(BASE,regional_dir/'regional_geometry.npz',collar_dir/'overlay/collar_geometry.npz',Path(__file__))},'geometry_sha256':sha(output/'unified_geometry.npz')}
    save(output/'ownership_manifest.json',report);save(output/'build_metrics.json',{'elapsed_seconds':time.perf_counter()-started});return report

if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--regional',type=Path,required=True);p.add_argument('--collars',type=Path,required=True);p.add_argument('--output',type=Path,required=True);a=p.parse_args();print(json.dumps(compile_ownership(a.regional,a.collars,a.output)))
