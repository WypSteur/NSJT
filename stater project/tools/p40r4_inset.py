"""Finite frozen-facet inset with a newly triangulated local transition ring.

No source/road edits, XY-only deletion or height blending on the old skinny
graph. The lower inset inherits actual P33 facets; the surrounding ring is a
declared generated 3D construction with exact retained outer/road controls.
Construction failures remain explicit and never authorize packaging.
"""
from pathlib import Path
import argparse, json, time
import numpy as np
import shapely
from shapely.geometry import Polygon, LineString, Point, box, mapping
from scipy.sparse import coo_matrix
from scipy.sparse.linalg import spsolve
from scipy.spatial import cKDTree
from p40_context import DATA, load, save, sha
from p40r2_ownership import _parts, _barycentric, densify_ring

DEFAULT = {'center_xy':[-7132.802402087,2164.852092472],
           'outer_uv':[-70.,-2.,45.,35.], 'inner_uv':[-35.,-.1,15.,6.],
           'grid_m':4., 'coordinate_tolerance_m':1e-8,
           'maximum_triangles':600000, 'maximum_slope_degrees':45.}


def finite_heights(points, triangles, tolerance=1e-7):
    """Finite 2D triangle support; never extrapolate a P33 reference."""
    points=np.asarray(points,float);q=np.asarray(triangles,float)
    if not np.isfinite(tolerance) or tolerance<=0 or not np.isfinite(points).all() or not np.isfinite(q).all():
        raise ValueError('Finite positive support-query tolerance and finite geometry required')
    poly=shapely.polygons(q[:,:,:2]);tree=shapely.STRtree(poly)
    result=np.full(len(points),np.nan);ambiguous=[]
    for i,p in enumerate(points):
        z=[]
        for j in tree.query(Point(p),predicate='dwithin',distance=tolerance):
            if poly[j].distance(Point(p))<=tolerance:
                z.append(float(_barycentric(p[None],q[j])[0]))
        if z and max(z)-min(z)<=1e-5:result[i]=z[0]
        elif z:ambiguous.append(i)
    return result,ambiguous


def solve_ring(xy,faces,fixed):
    """Positive-weight graph construction on the NEW ring topology."""
    xy=np.asarray(xy,float);faces=np.asarray(faces,int)
    if not np.isfinite(xy).all() or np.any(faces<0) or np.any(faces>=len(xy)):
        raise ValueError('Finite ring and valid vertex references required')
    edges=np.unique(np.sort(np.r_[faces[:,[0,1]],faces[:,[1,2]],faces[:,[2,0]]],axis=1),axis=0)
    length=np.linalg.norm(xy[edges[:,1]]-xy[edges[:,0]],axis=1)
    if np.any(length<=1e-12):raise ValueError('Degenerate ring edge')
    z=np.full(len(xy),np.nan)
    for i,value in fixed.items():
        if not np.isfinite(value) or int(i)!=i or i<0 or i>=len(z):raise ValueError('Invalid/nonfinite ring control')
        z[int(i)]=value
    free=np.flatnonzero(~np.isfinite(z));index=np.full(len(z),-1,int);index[free]=np.arange(len(free))
    degree=np.zeros(len(z));weight=1/length
    np.add.at(degree,edges[:,0],weight);np.add.at(degree,edges[:,1],weight)
    ii=[];jj=[];values=[];rhs=np.zeros(len(free))
    for a,b in ((edges[:,0],edges[:,1]),(edges[:,1],edges[:,0])):
        take=index[a]>=0;aa=a[take];bb=b[take];ww=weight[take];internal=index[bb]>=0
        ii.extend(index[aa[internal]]);jj.extend(index[bb[internal]]);values.extend(-ww[internal])
        np.add.at(rhs,index[aa[~internal]],ww[~internal]*z[bb[~internal]])
    ii.extend(np.arange(len(free)));jj.extend(np.arange(len(free)));values.extend(degree[free])
    matrix=coo_matrix((values,(ii,jj)),shape=(len(free),len(free))).tocsr()
    if len(free):z[free]=spsolve(matrix,rhs)
    if not np.isfinite(z).all():raise ValueError('Unanchored or nonfinite ring component')
    sums=np.zeros(len(z));np.add.at(sums,edges[:,0],weight*z[edges[:,1]]);np.add.at(sums,edges[:,1],weight*z[edges[:,0]])
    residual=abs(z[free]-sums[free]/degree[free])
    return z,{'free_vertices':len(free),'fixed_vertices':len(fixed),'maximum_weighted_mean_residual_m':float(residual.max(initial=0))}


def construct(prior, frozen_triangles, source_facet, road_segments, config=None):
    c=dict(DEFAULT,**(config or {}))
    if not np.isfinite(c['grid_m']) or c['grid_m']<=0 or not np.isfinite(c['coordinate_tolerance_m']) or c['coordinate_tolerance_m']<=0:
        raise ValueError('Finite positive local grid and identity tolerance required')
    if not np.isfinite(c['maximum_slope_degrees']) or not 0<c['maximum_slope_degrees']<90:
        raise ValueError('Finite ordinary-soil slope bound strictly between zero and 90 degrees required')
    budget=c['maximum_triangles']
    if not np.isfinite(budget) or budget<=0 or int(budget)!=budget:
        raise ValueError('Finite positive integral triangle budget required')
    center=np.asarray(c['center_xy']);axis=source_facet[2,:2]-source_facet[0,:2]
    if not np.isfinite(np.r_[center,axis,c['outer_uv'],c['inner_uv']]).all() or np.linalg.norm(axis)<=1e-12:
        raise ValueError('Finite local frame and nonvertical source-edge direction required')
    axis/=np.linalg.norm(axis)
    basis=np.column_stack((axis,[-axis[1],axis[0]]))
    v=np.asarray(prior['vertices'],float);t=np.asarray(prior['triangles'],int)
    uv=(v[:,:2]-center)@basis;local=np.c_[uv,v[:,2]]
    frozen=np.asarray(frozen_triangles,float).copy();frozen[:,:,:2]=(frozen[:,:,:2]-center)@basis
    domain=box(*c['outer_uv']);inner_box=box(*c['inner_uv']);polys=shapely.polygons(uv[t])
    eligible=np.isin(prior['roles'],(0,1));candidates=np.unique(shapely.STRtree(polys).query(domain,predicate='intersects'))
    candidates=candidates[eligible[candidates]]
    pieces={};cutparts=[];outer_segments=[]
    for i in candidates:
        inside=polys[i].intersection(domain)
        if inside.area<=1e-14:continue
        pieces[int(i)]=_parts(polys[i].difference(domain));cutparts.extend(_parts(inside))
        intersection=polys[i].intersection(domain.boundary)
        for line in shapely.get_parts(intersection):
            if line.geom_type=='LineString' and line.length>1e-12:
                xy=np.asarray(line.coords)
                outer_segments.extend(np.c_[xy,_barycentric(xy,local[t[i]])][j:j+2] for j in range(len(xy)-1))
    if not cutparts:raise ValueError('Inset does not intersect declared generated roles')
    cutdomain=shapely.union_all(cutparts)
    frozen_polys=shapely.polygons(frozen[:,:,:2]);frozen_tree=shapely.STRtree(frozen_polys)
    inset_parts=[];inset_refs=[]
    for i in frozen_tree.query(inner_box,predicate='intersects'):
        for p in _parts(frozen_polys[i].intersection(inner_box).intersection(cutdomain)):
            if p.area>1e-14:inset_parts.append(p);inset_refs.append(int(i))
    if not inset_parts:raise ValueError('No finite P33 facet supports the declared lower inset')
    inset_domain=shapely.union_all(inset_parts);ring_domain=cutdomain.difference(inset_domain)
    points=[];lookup={};ringfaces=[];insetfaces=[];insetparents=[]
    def point(p):
        p=np.asarray(p,float);key=tuple(p)
        if key not in lookup:lookup[key]=len(points);points.append(p.copy())
        return lookup[key]
    ringpolys=[];grid=c['grid_m'];low=np.floor(np.array(ring_domain.bounds[:2])/grid).astype(int);high=np.ceil(np.array(ring_domain.bounds[2:])/grid).astype(int)
    for x in range(low[0],high[0]):
        for y in range(low[1],high[1]):
            ringpolys.extend(p for p in _parts(ring_domain.intersection(box(x*grid,y*grid,(x+1)*grid,(y+1)*grid))) if p.area>1e-14)
    # All real boundary vertices, including finite P33 facet boundaries and
    # old cut edges, are propagated to both sides before triangulation.
    authority=np.unique(np.concatenate([shapely.get_coordinates(p)for p in ringpolys+inset_parts]),axis=0)
    tree=shapely.STRtree(shapely.points(authority))
    def triangulate(p):
        exterior=densify_ring(p.exterior.coords,authority,tree,1e-9)
        holes=[densify_ring(r.coords,authority,tree,1e-9)for r in p.interiors]
        dense=Polygon(exterior,holes)
        if not dense.is_valid:raise ValueError('Invalid finite construction polygon')
        return [np.asarray(q.exterior.coords)[:3]for q in shapely.get_parts(shapely.constrained_delaunay_triangles(dense)) if q.area>1e-14]
    for p in ringpolys:
        for q in triangulate(p):ringfaces.append([point(x)for x in q])
    for p,parent in zip(inset_parts,inset_refs):
        for q in triangulate(p):insetfaces.append([point(x)for x in q]);insetparents.append(parent)
    xy=np.asarray(points);ringfaces=np.asarray(ringfaces,int);insetfaces=np.asarray(insetfaces,int)
    fixed={};conflicts=[]
    for f,parent in zip(insetfaces,insetparents):
        z=_barycentric(xy[f],frozen[parent])
        for i,value in zip(f,z):
            if int(i)in fixed and abs(fixed[int(i)]-value)>1e-5:conflicts.append({'point':int(i),'values':[fixed[int(i)],float(value)],'kind':'Finite P33 branch conflict'})
            fixed[int(i)]=float(value)
    outer_segments=np.asarray(outer_segments);outer_tree=shapely.STRtree(shapely.linestrings(outer_segments[:,:,:2]))
    road=np.asarray(road_segments,float).copy();road[:,:,:2]=(road[:,:,:2]-center)@basis
    road_tree=shapely.STRtree(shapely.linestrings(road[:,:,:2]));outer_ids=[];road_ids=[]
    for i,p in enumerate(xy):
        values=[]
        for j in outer_tree.query(Point(p),predicate='dwithin',distance=1e-8):
            a,b=outer_segments[j];d=b-a;u=np.clip((p-a[:2])@d[:2]/(d[:2]@d[:2]),0,1);foot=a+u*d
            if np.linalg.norm(foot[:2]-p)<=1e-8:values.append(float(foot[2]))
        if values:
            if max(values)-min(values)>1e-5:conflicts.append({'point':i,'values':values,'kind':'Retained outer sheets conflict'})
            if i in fixed and abs(fixed[i]-values[0])>1e-5:conflicts.append({'point':i,'values':[fixed[i],values[0]],'kind':'Finite P33/outer boundary mismatch'})
            fixed[i]=values[0];outer_ids.append(i)
        values=[]
        for j in road_tree.query(Point(p),predicate='dwithin',distance=1e-7):
            a,b=road[j];d=b-a;u=np.clip((p-a[:2])@d[:2]/(d[:2]@d[:2]),0,1);foot=a+u*d
            if np.linalg.norm(foot[:2]-p)<=1e-7:values.append(float(foot[2]))
        if values:
            if max(values)-min(values)>1e-5:conflicts.append({'point':i,'values':values,'kind':'Distinct road controls at one point'})
            if i in fixed and abs(fixed[i]-values[0])>1e-5:conflicts.append({'point':i,'values':[fixed[i],values[0]],'kind':'Road/frozen inset mismatch'})
            fixed[i]=values[0];road_ids.append(i)
    if conflicts:
        return None,{'status':'Blocked','reason':'Incompatible immutable finite boundary controls','conflicts':conflicts,'config':c}
    # Include inset triangles in the solve graph only as fixed constraints;
    # they are never faired or substituted by a scalar sampled surface.
    allfaces=np.r_[ringfaces,insetfaces]
    z,solve=solve_ring(xy,allfaces,fixed)
    newlocal=np.c_[xy,z];newworld=np.c_[xy@basis.T+center,z]
    # No inherited vertex is welded to a different old vertex. New points only
    # attach to actual old XYZ within the declared numerical identity band.
    vertices=list(v.copy());near=cKDTree(v);newmap=[];newlookup={}
    for p in newworld:
        gap,i=near.query(p)
        if gap<=c['coordinate_tolerance_m']:newmap.append(int(i));continue
        key=tuple(p)
        if key not in newlookup:newlookup[key]=len(vertices);vertices.append(p.copy())
        newmap.append(newlookup[key])
    newmap=np.asarray(newmap,int);faces=[];parents=[];can_rewind=[]
    # Cut the old mesh and conform only its finite ROI boundary. Unaffected
    # source-qualified tiny facets retain their original indices and geometry.
    boundarypoints=xy[np.asarray(outer_ids,int)];boundarytree=shapely.STRtree(shapely.points(boundarypoints))
    for i,f in enumerate(t):
        if i not in pieces:faces.append(f.tolist());parents.append(i);can_rewind.append(False);continue
        for p in pieces[i]:
            ring=densify_ring(p.exterior.coords,boundarypoints,boundarytree,1e-8)
            dense=Polygon(ring,[densify_ring(h.coords,boundarypoints,boundarytree,1e-8)for h in p.interiors])
            for q in shapely.get_parts(shapely.constrained_delaunay_triangles(dense)):
                if q.area<=1e-14:continue
                loc=np.asarray(q.exterior.coords)[:3];height=_barycentric(loc,local[f]);ids=[]
                for pos,h in zip(loc,height):
                    world=np.r_[pos@basis.T+center,h];gap,j=near.query(world)
                    if gap<=c['coordinate_tolerance_m']:ids.append(int(j));continue
                    key=tuple(world)
                    if key not in newlookup:newlookup[key]=len(vertices);vertices.append(world)
                    ids.append(newlookup[key])
                faces.append(ids);parents.append(i);can_rewind.append(True)
    parents=np.asarray(parents,int);newowner=int(np.max(prior['owners']))+1
    result={'vertices':np.asarray(vertices),'triangles':np.r_[np.asarray(faces,int),newmap[allfaces]],
            'owners':np.r_[np.asarray(prior['owners'])[parents],np.full(len(allfaces),newowner)],
            'roles':np.r_[np.asarray(prior['roles'])[parents],np.full(len(ringfaces),5),np.full(len(insetfaces),6)],
            'parent_triangle':np.r_[np.asarray(prior['parent_triangle'])[parents],np.full(len(ringfaces),-1),insetparents],
            'input_triangle':np.r_[parents,np.full(len(allfaces),-1)]}
    q=result['vertices'][result['triangles']];normal=np.cross(q[:,1]-q[:,0],q[:,2]-q[:,0]);reversed_ids=(normal[:,2]<0)&np.r_[can_rewind,np.ones(len(allfaces),bool)]
    result['triangles'][reversed_ids]=result['triangles'][reversed_ids,::-1]
    newtri=newworld[allfaces];n=np.cross(newtri[:,1]-newtri[:,0],newtri[:,2]-newtri[:,0]);length=np.linalg.norm(n,axis=1)
    slope=np.degrees(np.arctan2(np.linalg.norm(n[:,:2],axis=1),abs(n[:,2])))
    order=np.argsort(result['owners'],kind='stable')
    for key in ('triangles','owners','roles','parent_triangle','input_triangle'):result[key]=result[key][order]
    report={'schema':'nsjt-p40r4-finite-inset/1','config':c,'basis_columns':basis.tolist(),'old_generated_parents_replaced':len(pieces),
            'finite_inset_triangles':len(insetfaces),'ring_triangles':len(ringfaces),'ring_solve':solve,
            'outer_control_vertices':len(outer_ids),'road_control_vertices':len(road_ids),'unconstrained_source_boundary_policy':'Separate original upper sheet; no forced heightfield weld',
            'cut_area_m2':float(cutdomain.area),'finite_inset_area_m2':float(inset_domain.area),'ring_area_m2':float(ring_domain.area),
            'maximum_generated_slope_degrees':float(slope.max(initial=0)),'new_faces_over_45_degrees':int((slope>c['maximum_slope_degrees']).sum()),
            'degenerate_faces':int((length<=1e-12).sum()),'triangles':len(result['triangles']),'original_vertices_unchanged':True,
            'mandatory_remaining':['Finite interface conformance','Whole actual source/vehicle clearance','Physical ownership','Driver view coverage'],
            'construction_gate':'Passed bounded construction' if not np.any(slope>c['maximum_slope_degrees'])and not np.any(length<=1e-12)and len(result['triangles'])<=c['maximum_triangles']else'Blocked',
            'native_ready':False}
    auxiliary={'new_local_vertices':newlocal,'new_faces':allfaces,'new_world_vertices':newworld,'outer_control_indices':np.asarray(outer_ids,int),
               'road_control_indices':np.asarray(road_ids,int),'ring_face_count':np.asarray(len(ringfaces))}
    return (result,auxiliary),report


def fixed_edge_obstructions(auxiliary, maximum_grade=1.):
    """Necessary slope lower bounds from actual fixed finite ring edges."""
    if not np.isfinite(maximum_grade) or maximum_grade<=0:raise ValueError('Finite positive grade bound required')
    v=auxiliary['new_world_vertices'];t=auxiliary['new_faces'];n=int(auxiliary['ring_face_count'])
    outer=set(auxiliary['outer_control_indices']);road=set(auxiliary['road_control_indices']);inset=set(t[n:].flatten())
    fixed=outer|road|inset;edges=np.unique(np.sort(np.r_[t[:n,[0,1]],t[:n,[1,2]],t[:n,[2,0]]],axis=1),axis=0);rows=[]
    for i,j in edges:
        if i not in fixed or j not in fixed:continue
        ds=float(np.linalg.norm(v[i,:2]-v[j,:2]));dz=float(abs(v[i,2]-v[j,2]))
        if dz>maximum_grade*ds+1e-8:
            rows.append({'indices':[int(i),int(j)],'world_xyz':v[[i,j]].tolist(),
                'plan_length_m':ds,'absolute_height_difference_m':dz,
                'required_edge_grade':dz/ds if ds else None,
                'required_horizontal_run_m':dz/maximum_grade,
                'control_types':[['retained_generated_outer'if k in outer else '', 'protected_road'if k in road else '', 'finite_P33_inset'if k in inset else '']for k in(i,j)]})
    return sorted(rows,key=lambda r:r['required_edge_grade']or float('inf'),reverse=True)


def run(output):
    output=Path(output)
    if output.exists():raise ValueError('Fresh finite-inset directory required')
    prior_path=DATA/'p40r3/coverage_composition03/geometry.npz';frozen_path=DATA/'p33/landscape03/terrain_geometry.npz'
    source_path=DATA/'p40/context01/boundaries.npz';road_path=DATA/'p40r/terrain_seed05/active_constraints.npz'
    prior=np.load(prior_path);frozen=np.load(frozen_path);source=np.load(source_path)['source_triangles'][32893]
    started=time.perf_counter();answer,report=construct(prior,frozen['vertices'][frozen['triangles']],source,np.load(road_path)['road_edges'])
    output.mkdir(parents=True)
    if answer is not None:
        result,auxiliary=answer;np.savez_compressed(output/'geometry.npz',**result);np.savez_compressed(output/'local_construction.npz',**auxiliary)
        report['geometry_sha256']=sha(output/'geometry.npz')
        obstructions=fixed_edge_obstructions(auxiliary);save(output/'fixed_edge_obstructions.json',obstructions)
        report['fixed_edge_grade_obstructions']=len(obstructions)
    report['input_hashes']={str(p):sha(p)for p in(prior_path,frozen_path,source_path,road_path,Path(__file__))}
    report['elapsed_seconds']=time.perf_counter()-started;save(output/'report.json',report);return report


if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--output',required=True);a=p.parse_args();print(json.dumps(run(a.output)))
