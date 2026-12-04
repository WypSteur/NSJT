"""Shared finite 3D joint arrangement and topology-preserving strip remeshing.

R6 fitting is immutable input. Parent diagonals are disposable generated
construction edges; finite source intersections and the external boundary are
constraints. Small cells are retriangulated across those disposable diagonals,
never deleted or accepted by weakening the installed mesh serializer.
"""
from __future__ import annotations
import argparse, collections, json, shutil, xml.etree.ElementTree as ET
from pathlib import Path
import numpy as np
import shapely
from scipy.spatial import cKDTree,Delaunay
from p40_context import DATA, load, save, sha
from p40r_clearance import contact_points
from p40r2_scenery import SourceCache
from p40r5_interfaces import query_patch
from p40r5_interfaces import closest_on_triangles
from p40r4_infrastructure import retained_road_index
from p40r6_joint import joined_root_function
from p40r3_contacts import collision_facet_ids
from p40_build import terrain_dae
from p30_backend import NS

BACKEND_MINIMUM_TWICE_AREA = 1e-10


def edge_incidence(faces):
    out = collections.defaultdict(list)
    for i, face in enumerate(np.asarray(faces, int)):
        for a,b in zip(face,np.roll(face,-1)):
            out[tuple(sorted((int(a),int(b))))].append(i)
    return out


def _area(v,t):
    q=v[np.asarray(t,int)]
    return np.linalg.norm(np.cross(q[:,1]-q[:,0],q[:,2]-q[:,0]),axis=1)


class RoundoffPool:
    """Complete-link numerical identity, bounded by floating arithmetic scale.

    Anchors never move. Every cluster retains its first authoritative point;
    membership must fit the ENTIRE cluster, so A--B--C chaining is impossible.
    This is numerical identity only (128 ulps at world-coordinate scale), not
    a geometric short-edge simplifier. Larger finite features remain distinct.
    """
    def __init__(self,vertices):
        self.points=np.asarray(vertices,float).tolist()
        self.fixed=len(vertices); self.tree=cKDTree(vertices)
        self.radius=128*np.finfo(float).eps*max(1.,float(np.max(abs(vertices))))
        self.extra={}; self.clusters={}; self.maximum_identified_distance=0.
    def point(self,p):
        p=np.asarray(p,float);d,i=self.tree.query(p)
        if d<=self.radius:
            candidates=self.tree.query_ball_point(p,self.radius)
            exact=[j for j in candidates if np.array_equal(self.points[j],p)]
            if exact:i=min(exact)
            elif len({tuple(self.points[j])for j in candidates})>1:
                raise ValueError('Ambiguous numerical identity between distinct protected anchors')
            group=self.clusters.setdefault(int(i),[np.asarray(self.points[i])])
            if all(np.linalg.norm(p-q)<=self.radius for q in group):
                self.maximum_identified_distance=max(self.maximum_identified_distance,max(float(np.linalg.norm(p-q))for q in group))
                group.append(p.copy());return int(i)
        key=tuple(np.floor(p/self.radius).astype(np.int64))
        for offset in np.ndindex(3,3,3):
            near=tuple(key[j]+offset[j]-1 for j in range(3))
            for i in self.extra.get(near,[]):
                group=self.clusters[i]
                if all(np.linalg.norm(p-q)<=self.radius for q in group):
                    self.maximum_identified_distance=max(self.maximum_identified_distance,max(float(np.linalg.norm(p-q))for q in group))
                    group.append(p.copy());return i
        i=len(self.points);self.points.append(p.tolist());self.clusters[i]=[p.copy()]
        self.extra.setdefault(key,[]).append(i);return i


def _plane_key(q):
    if np.all(q[:,2]==q[0,2]):return ('horizontal',float(q[0,2]))
    n=np.cross(q[1]-q[0],q[2]-q[0]); n/=np.linalg.norm(n)
    if n[np.argmax(abs(n))]<0:n=-n
    return tuple(n.tolist()+[float(n@q[0])])


def finite_intersection(first,second):
    """Finite triangle/triangle segment with endpoint edge provenance.

    Centered plane intersection and finite half-plane clipping are used instead
    of proximity-selecting an edge of a microscopic parent. The endpoint's
    active clipping edge is retained for the common 3D edge registry.
    """
    a=np.asarray(first,float);b=np.asarray(second,float);origin=a[0]
    n=np.cross(a[1]-a[0],a[2]-a[0]);n/=np.linalg.norm(n)
    m=np.cross(b[1]-b[0],b[2]-b[0]);m/=np.linalg.norm(m)
    direction=np.cross(n,m);length=np.linalg.norm(direction)
    if length<=1e-12:return None
    direction/=length
    point=np.linalg.solve(np.array([n,m,direction]),np.array([0.,(b[0]-origin)@m,0.]))
    low,high=-np.inf,np.inf;lowedge=highedge=None
    for kind,(q,normal)in enumerate(((a-origin,n),(b-origin,m))):
        for i,(start,end)in enumerate(zip(q,np.roll(q,-1,axis=0))):
            edge=end-start;constant=float(np.cross(edge,point-start)@normal);slope=float(np.cross(edge,direction)@normal)
            if abs(slope)<=32*np.finfo(float).eps*np.linalg.norm(edge):
                if constant< -64*np.finfo(float).eps*max(1.,np.linalg.norm(edge)*np.linalg.norm(point-start)):return None
                continue
            parameter=-constant/slope
            if slope>0 and parameter>low:low=parameter;lowedge=(kind,i)
            if slope<0 and parameter<high:high=parameter;highedge=(kind,i)
    if not np.isfinite(low+high)or high<=low:return None
    return np.array([origin+point+low*direction,origin+point+high*direction]),[lowedge,highedge]


def simplify_native_fans(data,rim,source):
    """Collapse disposable projected targets onto their explicit source corner.

    Source-corner coordinates stay exact. Each collapsed edge is on the actual
    native finite source facet and must pass the simplicial link condition.
    This releases generated projection controls, rather than preserving the
    R6 independently projected end slivers as immutable physical boundaries.
    """
    v=np.asarray(data['vertices']);t=np.asarray(data['triangles']).copy();lineage=np.arange(len(t));records=[]
    for fan in rim['finite_source_crease_fans']:
        corner=np.asarray(fan['source_corner']);matches=np.flatnonzero(np.all(v==corner,axis=1))
        if len(matches)!=1:raise ValueError('One exact original finite source corner anchor required')
        target=int(matches[0]);rawfaces=data['triangles'][fan['new_faces']]
        removable=sorted(set(map(int,rawfaces.ravel()))-{int(fan['old_vertex']),target})
        for old in removable:
            if not np.any(t==old):continue
            incident=t[np.any(np.isin(t,[old,target]),axis=1)]
            edges=edge_incidence(incident);edge=tuple(sorted((old,target)))
            if edge not in edges:raise ValueError('Native fan collapse requires an actual indexed edge')
            def neighbors(vertex):return set(map(int,t[np.any(t==vertex,axis=1)].ravel()))-{vertex}
            common=neighbors(old)&neighbors(target)
            opposite=set(map(int,incident[edges[edge]].ravel()))-{old,target}
            if common!=opposite or len(edges[edge])not in(1,2):raise ValueError('Native fan edge violates simplicial link condition')
            # The entire target movement is source-supported, by convex finite
            # facets, not by an extended plane or a vertex-distance exemption.
            from p40r4_junction import segment_triangle_interval,interval_union
            supported=interval_union([iv for q in source[fan['source_facets']]if(iv:=segment_triangle_interval(v[[old,target]],q,1e-7))])
            if supported!=[[0.,1.]]:raise ValueError('Projected native target collapse leaves actual finite source')
            before=t.copy();t[t==old]=target;keep=np.array([len(set(face))==3 for face in t]);removed=lineage[~keep]
            t=t[keep];lineage=lineage[keep]
            affected=t[np.any(t==target,axis=1)]
            if len(np.unique(np.sort(affected,axis=1),axis=0))!=len(affected):raise ValueError('Fan collapse duplicates a retained facet')
            if any(len(x)>2 for x in edge_incidence(affected).values()):raise ValueError('Fan collapse introduces a nonmanifold edge')
            records.append({'released_generated_target':old,'protected_native_corner':target,'maximum_vertex_reassignment_m':float(np.linalg.norm(v[old]-v[target])),
                'source_facets':fan['source_facets'],'removed_incident_degenerate_faces':removed.tolist(),'link_condition_passed':True,'finite_movement_source_support':supported})
    out={k:(value[lineage]if k!='vertices'and len(value)==len(data['triangles'])else value.copy())for k,value in data.items()}
    out['triangles']=t;return out,lineage,records


def close_generated_ends(data,rim,original,source,active_support):
    """Continue the generated end disk to an actual zero-displacement neighbor.

    Source attachment is selected from ORIGINAL soil, rather than independently
    projecting the lowered endpoint. The remaining outside edge is explicitly
    inherited generated exterior geometry, not an invented source-owned edge.
    """
    from p40r4_junction import segment_triangle_interval,interval_union
    v=np.asarray(data['vertices']).copy();t=np.asarray(data['triangles']);base_t=original['triangles'];base_v=original['vertices']
    edges=np.sort(np.r_[base_t[:,[0,1]],base_t[:,[1,2]],base_t[:,[2,0]]],axis=1);ee,cc=np.unique(edges,axis=0,return_counts=True)
    free={tuple(e)for e in ee[cc==1]};selected={tuple(sorted(r['old_edge']))for r in rim['edges']};counts=collections.Counter(i for r in rim['edges']for i in r['old_edge'])
    faces=[];records=[]
    for endpoint in sorted(i for i,degree in counts.items()if degree==1):
        row=next(r for r in rim['edges']if endpoint in r['old_edge']);target=int(row['target_edge'][row['old_edge'].index(endpoint)])
        seg=v[[endpoint,target]];coverage=interval_union([iv for q in active_support if(iv:=segment_triangle_interval(seg,q,1e-7))])
        if coverage==[[0.,1.]]:continue
        neighbors=[e for e in free if endpoint in e and e not in selected]
        if len(neighbors)!=1:raise ValueError('One actual retained generated end boundary required')
        edge=neighbors[0];other=next(int(i)for i in edge if i!=endpoint)
        if not np.array_equal(v[other],base_v[other]):raise ValueError('Complete end strip must continue to its actual zero-displacement neighbor')
        anchor,source_id,error=closest_on_triangles(base_v[endpoint],source)
        if error>1e-7:raise ValueError('Original generated end has no finite native attachment')
        movement=interval_union([iv for q in source if(iv:=segment_triangle_interval(np.array([v[target],anchor]),q,1e-7))])
        if movement!=[[0.,1.]]:raise ValueError('End target slide leaves actual finite native source')
        previous=v[target].copy();original_anchor=base_v[endpoint].copy()
        # Preserve the actual old finite 3D exterior boundary EXACTLY. A
        # source-projected replacement would create another changed boundary.
        upper=np.array([v[endpoint],v[target],original_anchor])
        upper_area=float(np.linalg.norm(np.cross(upper[1]-upper[0],upper[2]-upper[0])))
        if upper_area<BACKEND_MINIMUM_TWICE_AREA:
            # Legal generated attachment contraction onto the existing old
            # boundary anchor. Its entire finite source-supported slide was
            # established above; no protected source/road coordinate moves.
            v[target]=original_anchor;upper_id=target;upper_face=None
        else:
            upper_id=len(v);v=np.r_[v,original_anchor[None]]
            upper_face=[upper_id,endpoint,target]
        parent=np.flatnonzero(np.any(base_t==endpoint,axis=1)&np.any(base_t==other,axis=1))
        if len(parent)!=1:raise ValueError('Retained exterior edge must have one actual parent')
        face=[other,endpoint,upper_id]
        if not any(a==endpoint and b==other for a,b in zip(base_t[parent[0]],np.roll(base_t[parent[0]],-1))):
            face=face[::-1]
            if upper_face is not None:upper_face=upper_face[::-1]
        faces.append(face)
        if upper_face is not None:faces.append(upper_face)
        records.append({'endpoint':endpoint,'zero_displacement_neighbor':other,'source_attachment_vertex':upper_id,
            'released_generated_attachment_displacement_m':float(np.linalg.norm(previous-v[target])),
            'original_generated_anchor_distance_to_actual_source_m':float(error),'actual_source_facet':int(source_id),
            'old_generated_exterior_coordinates_exact':True,'protected_source_or_road_coordinate_moved':False,
            'attachment_contraction_for_backend_guard':upper_face is None,
            'finite_attachment_slide_coverage':movement,'original_generated_exterior_edge':list(map(int,edge)),
            'original_generated_exterior_segment':base_v[list(edge)].tolist(),'original_generated_parent':int(parent[0]),
            'new_exterior_segment':v[[upper_id,other]].tolist(),
            'boundary_role':'Reconstructed inherited generated exterior; not asserted source-owned or globally qualified by this local joint'})
    out={k:value.copy()for k,value in data.items()};out['vertices']=v;out['triangles']=np.r_[t,np.array(faces,int).reshape(-1,3)]
    for k in ('owners','roles','parent_triangle','input_triangle','collision_enabled'):
        sample=data[k][rim['new_face_indices'][0]]
        if k in ('parent_triangle','input_triangle'):sample=-1
        out[k]=np.r_[data[k],np.full(len(faces),sample,dtype=data[k].dtype)]
    return out,np.arange(len(t),len(t)+len(faces)),records


def constrained_triangles(xy,constraints,initial_faces=None,point_error=None):
    """Finite planar complex, including dangling INTERIOR source segments.

    Delaunay supplies the initial disk. Constraint recovery flips only crossing
    unlocked diagonals of convex quadrilaterals; all noded finite endpoints
    remain indexed vertices. Missing/recoverability failures reject explicitly.
    """
    xy=np.asarray(xy,float);constraints={tuple(sorted(map(int,e)))for e in constraints if e[0]!=e[1]}
    if initial_faces is not None:faces=np.asarray(initial_faces,int).copy()
    elif len(xy)==3:faces=np.array([[0,1,2]],int)
    else:faces=Delaunay(xy).simplices.copy()
    def orient(face):
        q=xy[face];return float(np.linalg.det(np.array([q[1]-q[0],q[2]-q[0]])))
    for i,face in enumerate(faces):
        if orient(face)<0:faces[i]=face[::-1]
    # A polygon CDT is a better initial disk than unconstrained Qhull for very
    # thin ribbons with exactly collinear boundary controls. Insert dangling
    # finite source endpoints into that disk explicitly, never as sliver hulls.
    inserted=[];point_error=float(point_error or 128*np.finfo(float).eps*max(1.,np.max(abs(xy))))
    for ident in sorted(set(range(len(xy)))-set(map(int,faces.ravel()))):
        p=xy[ident];incidence=edge_incidence(faces);onedge=None
        for edge,adj in incidence.items():
            a,b=xy[list(edge)];d=b-a;u=float((p-a)@d/(d@d))
            if 0<u<1 and np.linalg.norm(p-a-u*d)<=point_error:
                onedge=(edge,adj);break
        if onedge:
            edge,adj=onedge;replace=[]
            for fi in adj:
                other=next(j for j in faces[fi]if j not in edge)
                replace.extend([[edge[0],ident,other],[ident,edge[1],other]])
            keep=np.ones(len(faces),bool);keep[adj]=False;faces=np.r_[faces[keep],replace]
        else:
            owner=None
            for fi,face in enumerate(faces):
                q=xy[face];uv=np.linalg.solve((q[1:]-q[0]).T,p-q[0]);weights=np.r_[1-uv.sum(),uv]
                if weights.min()>=0:owner=fi;break
            if owner is None:raise ValueError('Finite interior constraint endpoint is outside its actual common disk')
            a,b,c=faces[owner];faces=np.r_[np.delete(faces,owner,axis=0),[[a,b,ident],[b,c,ident],[c,a,ident]]]
        for i,face in enumerate(faces):
            if orient(face)<0:faces[i]=face[::-1]
        inserted.append(int(ident))
    locked=set();events=[]
    for wanted in sorted(constraints):
        attempted=set()
        for iteration in range(4*len(faces)**2+1):
            incidence=edge_incidence(faces)
            if wanted in incidence:locked.add(wanted);break
            a,b=xy[list(wanted)];direction=b-a;candidates=[]
            def side(p):return float(np.linalg.det(np.array([direction,p-a])))
            for edge,adj in incidence.items():
                if edge in locked or len(adj)!=2 or set(edge)&set(wanted):continue
                c,d=xy[list(edge)]
                if side(c)*side(d)>=0:continue
                other=d-c
                if np.linalg.det(np.array([other,a-c]))*np.linalg.det(np.array([other,b-c]))>=0:continue
                left,right=adj;cc=next(x for x in faces[left]if x not in edge);dd=next(x for x in faces[right]if x not in edge)
                proposed=tuple(sorted((int(cc),int(dd))))
                if proposed in incidence or (edge,proposed)in attempted:continue
                new=np.array([[cc,dd,edge[0]],[dd,cc,edge[1]]],int)
                for k,face in enumerate(new):
                    if orient(face)<0:new[k]=face[::-1]
                oldarea=sum(orient(faces[j])for j in adj);newarea=sum(orient(face)for face in new)
                if min(orient(face)for face in new)<=0 or abs(newarea-oldarea)>128*np.finfo(float).eps*max(1.,oldarea):continue
                # Prefer eliminating a crossing; otherwise perform the legal
                # flip and advance the finite constraint's recovery front.
                crosses=side(xy[cc])*side(xy[dd])<0
                candidates.append((crosses,edge,proposed,left,right,new))
            if not candidates:raise ValueError('Finite interior constraint cannot be recovered without changing protected linework: '+str(wanted))
            _,edge,proposed,left,right,new=min(candidates,key=lambda x:(x[0],x[1]));faces[[left,right]]=new
            attempted.add((edge,proposed));events.append((edge,proposed))
        else:raise ValueError('Finite constrained triangulation did not terminate')
    final=edge_incidence(faces)
    missing=constraints-set(final)
    if missing:raise ValueError('Actual triangulation omits finite contact constraints: '+str(sorted(missing)))
    if set(np.unique(faces))!=set(range(len(xy))):raise ValueError('Finite constrained triangulation discarded an actual required node')
    return faces,{'constraint_edges':len(constraints),'recovery_flips':len(events),'inserted_finite_endpoints':inserted,'all_constraints_indexed':True}


def shared_arrangement(data,selected,source):
    """Node finite contact curves on common indexed edges BEFORE triangulation.

    Neighboring parents query one edge/plane intersection registry. No parent
    boundary is independently rounded. Per-plane polygonization is only an
    embedding of this common 3D complex; original parent diagonals are marked
    disposable for subsequent cross-parent remeshing.
    """
    v=np.asarray(data['vertices']);t=np.asarray(data['triangles']);selected=np.asarray(selected,int)
    pool=RoundoffPool(v);src=np.unique(np.asarray(source,float),axis=0)
    edge_nodes=collections.defaultdict(set);edge_intersections={};segments={};bases={}
    for gi in selected:
        face=t[gi];tri=v[face];u=tri[1]-tri[0];u/=np.linalg.norm(u)
        normal=np.cross(tri[1]-tri[0],tri[2]-tri[0]);normal/=np.linalg.norm(normal)
        basis=np.array([u,np.cross(normal,u)]);bases[int(gi)]=(tri[0],basis,normal)
        rows=[]
        for q in src:
            if np.any(q.max(0)<tri.min(0)-1e-7)or np.any(q.min(0)>tri.max(0)+1e-7):continue
            n=np.cross(q[1]-q[0],q[2]-q[0]);n/=np.linalg.norm(n)
            if np.linalg.norm(np.cross(n,normal))<=1e-12:continue
            found=finite_intersection(tri,q)
            if found is None:continue
            points,provenance=found
            mapped=[]
            for p,owner in zip(points,provenance):
                best=None
                for ei,(a,b)in enumerate(zip(face,np.roll(face,-1))):
                    if owner!=(0,ei):continue
                    aa,bb=v[[a,b]];delta=bb-aa;parameter=float((p-aa)@delta/(delta@delta))
                    distance=float(np.linalg.norm(p-aa-np.clip(parameter,0,1)*delta))
                    den=float(delta@n)
                    if distance<=1e-7 and abs(den)>1e-14*np.linalg.norm(delta):
                        exact=float((q[0]-aa)@n/den)
                        if -1e-10<=exact<=1+1e-10:
                            key=(tuple(sorted((int(a),int(b)))),_plane_key(q))
                            if key not in edge_intersections:
                                point=aa+np.clip(exact,0,1)*delta
                                if key[1][0]=='horizontal':point[2]=q[0,2]
                                edge_intersections[key]=pool.point(point)
                            ident=edge_intersections[key];edge_nodes[key[0]].add(ident)
                            if best is None or distance<best[0]:best=(distance,ident)
                if best is None:
                    # Intersections ending in the interior retain the actual
                    # finite source endpoint, projected only for roundoff.
                    p=p-normal*((p-tri[0])@normal);ident=pool.point(p)
                else:ident=best[1]
                mapped.append(ident)
            mapped=list(dict.fromkeys(mapped))
            if len(mapped)>=2:
                pts=np.array([pool.points[i]for i in mapped]);dd=np.linalg.norm(pts[:,None]-pts[None,:],axis=2)
                a,b=np.unravel_index(np.argmax(dd),dd.shape)
                if dd[a,b]>pool.radius:rows.append((mapped[a],mapped[b]))
        segments[int(gi)]=rows
    faces=[];parents=[];protected=set();reports=[]
    for gi in selected:
        face=t[gi];origin,basis,normal=bases[int(gi)];boundary=[]
        for a,b in zip(face,np.roll(face,-1)):
            edge=tuple(sorted((int(a),int(b))));delta=v[b]-v[a]
            entries=[(0.,int(a))]
            for ident in edge_nodes[edge]:
                p=np.asarray(pool.points[ident]);u=float((p-v[a])@delta/(delta@delta))
                if 0<u<1:entries.append((u,ident))
            boundary.extend(ident for _,ident in sorted(entries))
        def xy(i):return (np.asarray(pool.points[i])-origin)@basis.T
        polygon=shapely.Polygon([xy(i)for i in boundary])
        lines=[shapely.LineString([xy(i)for i in boundary+[boundary[0]]])]
        for a,b in segments[int(gi)]:lines.append(shapely.LineString([xy(a),xy(b)]))
        noded=shapely.node(shapely.union_all(lines))
        cells=[p for p in shapely.get_parts(shapely.polygonize(shapely.get_parts(noded)))
               if polygon.covers(p.representative_point())]
        if not cells:raise ValueError('Common contact complex has no finite cells')
        union=shapely.union_all(cells)
        difference=float(polygon.symmetric_difference(union).area)
        if difference>pool.radius*max(1.,polygon.length):raise ValueError('Shared arrangement loses parent coverage')
        start=len(faces);all_ids=[];all_lines=[];initial=[]
        for line in shapely.get_parts(noded):
            coordinates=np.asarray(line.coords);ids=[pool.point(origin+x@basis)for x in coordinates]
            all_ids.extend(ids);all_lines.extend(zip(ids,ids[1:]))
        for cell in cells:
            for piece in shapely.get_parts(shapely.constrained_delaunay_triangles(cell)):
                ids=[pool.point(origin+x@basis)for x in np.asarray(piece.exterior.coords)[:3]]
                initial.append(ids);all_ids.extend(ids)
        all_ids=sorted(set(all_ids));local_index={j:i for i,j in enumerate(all_ids)}
        intrinsic=np.array([xy(i)for i in all_ids]);intrinsic-=intrinsic.mean(0)
        local_tri,triangulation=constrained_triangles(intrinsic,[(local_index[a],local_index[b])for a,b in all_lines],
            [[local_index[j]for j in face]for face in initial],pool.radius)
        for ids in np.asarray(all_ids)[local_tri]:
            q=np.array([pool.points[i]for i in ids])
            if np.cross(q[1]-q[0],q[2]-q[0])@normal<0:ids=ids[::-1]
            faces.append(ids.tolist());parents.append(int(gi))
        local=np.asarray(faces[start:],int);points=pool.points
        # Every finite source segment is a constrained polyline, including
        # noded subsegments rather than only its original endpoint pair.
        for a,b in segments[int(gi)]:
            aa,bb=np.array([points[a],points[b]]);d=bb-aa;den=d@d
            members=[]
            for ident in np.unique(local):
                p=np.asarray(points[ident]);u=float((p-aa)@d/den)
                if -1e-10<=u<=1+1e-10 and np.linalg.norm(p-aa-u*d)<=4*pool.radius:members.append((u,int(ident)))
            for (_,a),(_,b)in zip(sorted(members),sorted(members)[1:]):
                if a!=b:protected.add(tuple(sorted((a,b))))
        reports.append({'parent':int(gi),'cells':len(cells),'facets':len(faces)-start,'coverage_difference_m2':difference,'triangulation':triangulation})
    q=np.asarray(pool.points);f=np.asarray(faces,int)
    incidence=edge_incidence(f)
    # Boundary nodes must be common across the entire complex. A finite node
    # within an indexed edge is not allowed to remain a T joint.
    return q,f,np.asarray(parents),protected,{'numeric_identity_bound_m':pool.radius,
        'maximum_identified_distance_m':pool.maximum_identified_distance,'shared_edge_plane_nodes':len(edge_intersections),
        'parents':reports,'source_intersection_constraints':len(protected),'boundary_edges':sum(len(x)==1 for x in incidence.values())}


def remesh_small_cells(vertices,faces,protected_edges=(),minimum=BACKEND_MINIMUM_TWICE_AREA):
    """Legal 2--2 flips across disposable diagonals, without moving any node.

    The quadrilateral link, projected coverage, winding and preserved contact
    edges are checked before each flip. No face or finite endpoint is removed.
    A failed legal construction is reported instead of deleting a small cell.
    """
    v=np.asarray(vertices,float);t=np.asarray(faces,int).copy();locked=set(map(tuple,protected_edges));changes=[]
    for iteration in range(4*len(t)+1):
        areas=_area(v,t);bad=np.flatnonzero(areas<minimum)
        if not len(bad):return t,{'qualified':True,'flips':changes,'minimum_twice_area_m2':float(areas.min()),'faces_removed':0,'vertices_moved':0}
        edges=edge_incidence(t);best=None
        for fi in bad:
            for a,b in zip(t[fi],np.roll(t[fi],-1)):
                edge=tuple(sorted((int(a),int(b))));adj=edges[edge]
                if edge in locked or len(adj)!=2:continue
                left,right=adj;c=next(x for x in t[left]if x not in edge);d=next(x for x in t[right]if x not in edge)
                if c==d or tuple(sorted((int(c),int(d))))in edges:continue
                old=t[[left,right]];q=v[old];norm=np.cross(q[:,1]-q[:,0],q[:,2]-q[:,0]);reference=norm.sum(0)
                if np.linalg.norm(reference)<=0:continue
                reference/=np.linalg.norm(reference)
                new=np.array([[c,d,a],[d,c,b]],int)
                for k,face in enumerate(new):
                    qq=v[face]
                    if np.cross(qq[1]-qq[0],qq[2]-qq[0])@reference<0:new[k]=face[::-1]
                qq=v[new];nn=np.cross(qq[:,1]-qq[:,0],qq[:,2]-qq[:,0]);newareas=np.linalg.norm(nn,axis=1)
                if np.min(nn@reference)<=0 or newareas.min()<=areas[adj].min()*(1+1e-8):continue
                # The replacement is the same embedded disk with the same
                # four-edge boundary; convex projected coverage excludes a
                # folded or concave diagonal switch.
                axis=int(np.argmax(abs(reference)));keep=[i for i in range(3)if i!=axis]
                before=shapely.union_all(shapely.polygons(v[old][:,:,keep]));after=shapely.union_all(shapely.polygons(v[new][:,:,keep]))
                error=float(before.symmetric_difference(after).area)
                roundoff=256*np.finfo(float).eps*max(1.,before.length)**2
                if error>roundoff:continue
                score=float(newareas.min())
                if best is None or score>best[0]:best=(score,left,right,new,edge,error)
        if best is None:
            return t,{'qualified':False,'flips':changes,'remaining_small_faces':[{'face':int(i),'twice_area_m2':float(areas[i]),'vertex_ids':t[i].tolist(),'actual_points':v[t[i]].tolist()}for i in bad],
                'reason':'No coverage/orientation-preserving unlocked strip diagonal improves remaining cells','faces_removed':0,'vertices_moved':0}
        _,a,b,new,edge,error=best;t[[a,b]]=new
        changes.append({'old_diagonal':list(edge),'new_diagonal':list(map(int,sorted(set(new[0])&set(new[1])))),'faces':[int(a),int(b)],'minimum_new_twice_area_m2':best[0],'projected_coverage_difference_m2':error})
    raise ValueError('Strip remeshing failed to terminate')


def simplify_contact_nodes(vertices,faces,protected_edges,source,anchor_count):
    """Legal contraction of an incidental degree-two finite contact node.

    Both the contracted segment and its replacement must remain on actual
    finite original source facets at arithmetic-error precision. Original
    anchors, all disk boundary coordinates and contact graph junctions remain
    exact. The generated disk is reconstructed, not silently punctured.
    """
    from p40r4_junction import segment_triangle_interval,interval_union
    v=np.asarray(vertices,float);t=np.asarray(faces,int).copy();locked=set(map(tuple,protected_edges));lineage=np.arange(len(t));records=[]
    numeric=128*np.finfo(float).eps*max(1.,float(np.max(abs(v))))
    def support(segment):
        parts=[];owners=[]
        for i,q in enumerate(source):
            iv=segment_triangle_interval(segment,q,numeric)
            if iv:parts.append(iv);owners.append(int(i))
        return interval_union(parts),owners
    for iteration in range(len(t)):
        bad=np.flatnonzero(_area(v,t)<BACKEND_MINIMUM_TWICE_AREA)
        if not len(bad):break
        incidence=edge_incidence(t);boundary={i for edge,adj in incidence.items()if len(adj)==1 for i in edge}
        graph=collections.defaultdict(set)
        for a,b in locked:graph[a].add(b);graph[b].add(a)
        accepted=None
        for fi in bad:
            for node in sorted(map(int,t[fi])):
                if node<anchor_count or node in boundary or len(graph[node])!=2:continue
                for target in sorted(graph[node]):
                    edge=tuple(sorted((node,target)))
                    if len(incidence.get(edge,[]))!=2:continue
                    other=next(j for j in graph[node]if j!=target)
                    old_support,oldowners=support(v[[node,target]]);new_support,newowners=support(v[[other,target]])
                    if old_support!=[[0.,1.]]or new_support!=[[0.,1.]]:continue
                    neighbors=lambda j:set(map(int,t[np.any(t==j,axis=1)].ravel()))-{j}
                    opposite=set(map(int,t[incidence[edge]].ravel()))-{node,target}
                    if neighbors(node)&neighbors(target)!=opposite:continue
                    proposed=t.copy();proposed[proposed==node]=target;keep=np.array([len(set(face))==3 for face in proposed]);proposed=proposed[keep]
                    if len(np.unique(np.sort(proposed,axis=1),axis=0))!=len(proposed):continue
                    after=edge_incidence(proposed)
                    if any(len(x)>2 for x in after.values()):continue
                    oldboundary={e for e,adj in incidence.items()if len(adj)==1};newboundary={e for e,adj in after.items()if len(adj)==1}
                    if oldboundary!=newboundary:continue
                    affected=np.any(t==node,axis=1);survive=affected&keep;oldq=v[t[survive]];newq=v[np.where(t[survive]==node,target,t[survive])]
                    n=np.cross(oldq[:,1]-oldq[:,0],oldq[:,2]-oldq[:,0]);nn=np.cross(newq[:,1]-newq[:,0],newq[:,2]-newq[:,0])
                    if np.any(np.einsum('ij,ij->i',n,nn)<=0):continue
                    # Preserve the finite projected disk, rather than only its
                    # triangle count or endpoint set. No unsupported hole may
                    # be hidden by this contact-node contraction.
                    oldpatch=t[affected];newpatch=np.where(oldpatch==node,target,oldpatch);newpatch=newpatch[np.array([len(set(face))==3 for face in newpatch])]
                    normals=np.cross(v[oldpatch[:,1]]-v[oldpatch[:,0]],v[oldpatch[:,2]]-v[oldpatch[:,0]])
                    axis=int(np.argmax(abs(normals.sum(0))));axes=[i for i in range(3)if i!=axis]
                    before=shapely.union_all(shapely.polygons(v[oldpatch][:,:,axes]));afterpoly=shapely.union_all(shapely.polygons(v[newpatch][:,:,axes]))
                    difference=float(before.symmetric_difference(afterpoly).area)
                    if difference>numeric*max(1.,before.length):continue
                    d=v[target]-v[other];u=float(np.clip((v[node]-v[other])@d/(d@d),0,1));deviation=float(np.linalg.norm(v[node]-v[other]-u*d))
                    newlocked={tuple(sorted((target if a==node else a,target if b==node else b)))for a,b in locked if not(a in(node,target)and b in(node,target))}
                    if not newlocked.issubset(after):continue
                    accepted=(proposed,keep,newlocked,{'released_interior_contact_node':node,'retained_contact_node':int(target),'other_contact_endpoint':int(other),
                        'removed_incident_faces':lineage[~keep].tolist(),'finite_contracted_source_facets':oldowners,'finite_replacement_source_facets':newowners,
                        'source_verification_arithmetic_bound_m':numeric,'generated_contact_curve_change_m':deviation,'projected_disk_coverage_difference_m2':difference,
                        'boundary_coordinates_unchanged':True,'protected_anchors_unchanged':True,'simplicial_link_condition_passed':True})
                    break
                if accepted:break
            if accepted:break
        if accepted is None:break
        t,keep,locked,record=accepted;lineage=lineage[keep];records.append(record)
    return t,lineage,locked,{'contact_node_contractions':records,'faces_removed_by_certified_link_contraction':sum(len(r['removed_incident_faces'])for r in records)}


def serializer_check(vertices,faces,label='p40r7_joint'):
    """Use the installed compiler's used-vertex compaction and real DAE path."""
    v=np.asarray(vertices,float);t=np.asarray(faces,int);used,inv=np.unique(t,return_inverse=True);local_t=inv.reshape(-1,3)
    raw,origin=terrain_dae(v[used],local_t,'P40R7_JOINT_TEST',label)
    xml=ET.fromstring(raw);node=xml.find(".//{%s}float_array[@id='%s-positions-array']"%(NS,label))
    if node is None:
        options=[n for n in xml.iter('{'+NS+'}float_array')if 'position' in n.get('id','')];node=options[0]if options else None
    if node is None:raise ValueError('Actual serializer position array not found')
    positions=np.fromstring(node.text,sep=' ').reshape(-1,3)
    restored=positions+origin;floatlocal=positions.astype(np.float32).astype(float);stress=floatlocal+origin
    original=v[used][local_t];stressed=stress[local_t]
    n=np.cross(original[:,1]-original[:,0],original[:,2]-original[:,0]);nn=np.cross(stressed[:,1]-stressed[:,0],stressed[:,2]-stressed[:,0])
    areas=np.linalg.norm(nn,axis=1)
    return {'qualified':bool(np.all(areas>=BACKEND_MINIMUM_TWICE_AREA)and np.all(np.einsum('ij,ij->i',n,nn)>0)),
        'serializer':'p40_build.terrain_dae -> textured_dae -> p30_backend.dae_mesh; compact used vertices, mean origin, .17g',
        'real_backend_minimum_twice_area_m2':BACKEND_MINIMUM_TWICE_AREA,'used_vertices':len(used),'facets':len(t),'origin':origin.tolist(),
        'roundtrip_maximum_world_vertex_error_m':float(np.linalg.norm(restored-v[used],axis=1).max(initial=0)),
        'float32_local_maximum_world_vertex_error_m':float(np.linalg.norm(stress-v[used],axis=1).max(initial=0)),
        'float32_local_minimum_twice_area_m2':float(areas.min()),'float32_local_collapsed_facets':np.flatnonzero(areas<BACKEND_MINIMUM_TWICE_AREA).tolist(),
        'float32_local_reversed_facets':np.flatnonzero(np.einsum('ij,ij->i',n,nn)<=0).tolist(),
        'conditional_float32_origin_displacement_m':float(np.linalg.norm(origin.astype(np.float32).astype(float)-origin)),
        'native_transform_precision':'Unknown; conditional origin stress is not an assertion about installed BeamNG'},raw,stress,used


def build(output,raw_path=DATA/'p40r6/joint12'):
    output=Path(output);raw_path=Path(raw_path)
    if output.exists():raise ValueError('Fresh R7 joint evidence required')
    output.mkdir(parents=True)
    shutil.copyfile(Path(__file__),output/'execution_version.py')
    save(output/'execution_inputs.json',{'inputs':{str(p):sha(p)for p in (Path(__file__),raw_path/'unconformed_geometry.npz',raw_path/'unconformed_rim.json',raw_path/'unconformed_rim_contacts.json')},
        'frozen_tool_sha256':sha(output/'execution_version.py')})
    data=dict(np.load(raw_path/'unconformed_geometry.npz'));rim=load(raw_path/'unconformed_rim.json');old=np.array(rim['new_face_indices'],int)
    base=dict(np.load(DATA/'p40r3/source_collision_owner01/geometry.npz'));n=len(base['triangles'])
    if not np.array_equal(data['triangles'][:n],base['triangles'])or not np.array_equal(data['collision_enabled'][:n],base['collision_enabled']):raise ValueError('Exact retained source-owner prefix required')
    cache=SourceCache()
    try:
        previous=load(raw_path/'unconformed_rim_contacts.json');sources=np.array([cache.get(r['source_consumer'])['triangles'][r['source_face']]for r in previous['critical_contacts']if r['kind']=='active_source'])
        native_source=cache.get(rim['edges'][0]['source_consumer'])['triangles']
        data,ends,endproof=close_generated_ends(data,rim,base,native_source,np.r_[native_source,sources]);old=np.r_[old,ends];save(output/'end_disks.json',endproof)
        data,rawparents,fanproof=simplify_native_fans(data,rim,native_source);save(output/'native_fan_simplification.json',fanproof)
        old=np.flatnonzero(np.isin(rawparents,old))
        v,f,parents,locked,arrangement=shared_arrangement(data,old,sources)
        save(output/'arrangement.json',arrangement)
        np.savez_compressed(output/'shared_complex.npz',vertices=v,triangles=f,raw_parent=parents,protected_edges=np.array(sorted(locked),int))
        remeshed,proof=remesh_small_cells(v,f,locked)
        if not proof['qualified']:
            remeshed,keep,locked,contraction=simplify_contact_nodes(v,remeshed,locked,sources,len(data['vertices']));parents=parents[keep]
            save(output/'contact_node_contraction.json',contraction)
            remeshed,proof=remesh_small_cells(v,remeshed,locked)
        save(output/'simplification.json',proof)
        if not proof['qualified']:return {'qualified':False,'stage':'shared-strip simplification','output':str(output)}
        serial,dae,stress,used=serializer_check(v,remeshed);save(output/'serialization.json',serial);(output/'joint_serializer_probe.dae').write_bytes(dae)
        take=np.ones(len(data['triangles']),bool);take[old]=False
        out={k:(value[take].copy()if k!='vertices'and len(value)==len(take)else value.copy())for k,value in data.items()}
        old_count=len(out['triangles']);out['vertices']=v;out['triangles']=np.r_[out['triangles'],remeshed]
        for k in ('owners','roles','parent_triangle','input_triangle','collision_enabled'):
            out[k]=np.r_[out[k],data[k][parents]]
        new=np.arange(old_count,len(out['triangles']));np.savez_compressed(output/'geometry.npz',**out)
        save(output/'rim.json',{'final_new_face_indices':new.tolist(),'raw_input_rim_faces':old.tolist(),'retained_source_owner_prefix_facets':n,'protected_intersection_edges':sorted(map(list,locked))})
        road,_=retained_road_index(cache);relevant=sorted({r['source_consumer']for r in previous['critical_contacts']if r['kind']=='active_source'})
        contacts=query_patch(out,new,cache,road,relevant_source_consumers=relevant);save(output/'rim_contacts.json',contacts)
        root=next(r for r in load(DATA/'p40r4/roots07/root_catalog.json')['regions']if r['consumer'].endswith(':141'));obj=cache.get(root['consumer']);node=obj['triangles'][collision_facet_ids(obj)]
        native=np.load(DATA/'p40/context01/boundaries.npz')['source_triangles'][root['source_soil_facet_ids']]
        q=v[out['triangles']];domain=shapely.union_all(shapely.polygons(node[:,:,:2]));ids=np.flatnonzero(shapely.intersects(shapely.polygons(q[:,:,:2]),domain)&out['collision_enabled'])
        access=shapely.union_all(shapely.polygons(road.tri[:,:,:2]));function=joined_root_function(node,native,q[np.setdiff1d(ids,new)],q[new],branch=root['source_branch'],access=access);save(output/'root_function.json',function)
        report={'schema':'nsjt-p40r7-shared-joint/1','qualified':bool(serial['qualified']and contacts['qualified_contacts']and function['status'].startswith('Passed')),
            'input_geometry_sha256':sha(raw_path/'unconformed_geometry.npz'),'output_geometry_sha256':sha(output/'geometry.npz'),'root_function':function['status'],
            'rim_facets':len(new),'actual_serializer_and_float32_local_passed':serial['qualified'],'finite_rim_contacts_passed':contacts['qualified_contacts'],
            'exact_saved_fit_vertex_prefix_preserved':bool(np.array_equal(v[:len(base['vertices'])],data['vertices'][:len(base['vertices'])])),
            'source_and_frozen_road_changed':False,'source_owner_prefix_facets_preserved':n,'native_ready':False,'tool_sha256':sha(Path(__file__)),
            'source_cap_facets':load(DATA/'p40r6/joint05/report.json')['source_cap_facets'],
            'whole_closure_qualified':False,
            'qualification_scope':'Local root function, finite contacts and actual backend/local-float32 only; whole required boundary/environment/native gates remain separate',
            'reconstructed_inherited_exterior_edges':endproof}
        save(output/'report.json',report);return report
    finally:cache.close()


if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--output',type=Path,required=True);p.add_argument('--raw',type=Path,default=DATA/'p40r6/joint12');a=p.parse_args();print(json.dumps(build(a.output,a.raw)))
