"""Generated-only cavity remeshing with exact shared-boundary identities.

No welding or coordinate mutation is performed. Disposable interior vertices
can be removed only by replacing their entire finite star/cavity. A replacement
must preserve its complete indexed frontier, topology, orientation, grade and
declared generated-design deviation. Protected micro-edges remain explicit
obstructions rather than disappearing behind a tolerance or export waiver.
"""
from __future__ import annotations

from collections import defaultdict
from itertools import product
import math
import numpy as np
import shapely

from p40_export import BACKEND_MINIMUM_TWICE_AREA, _normals


def edge_incidence(triangles):
    result=defaultdict(list)
    for i,face in enumerate(triangles):
        for a,b in ((face[0],face[1]),(face[1],face[2]),(face[2],face[0])):
            result[tuple(sorted((int(a),int(b))))].append(i)
    return dict(result)


def precision_faces(vertices,triangles,origin):
    v=np.asarray(vertices,float);t=np.asarray(triangles,np.int64);o=np.asarray(origin,float)
    local=v-o;quantized=local.astype(np.float32).astype(float)
    ref=_normals(local,t);normals=_normals(quantized,t);areas=np.linalg.norm(normals,axis=1)
    bad=np.flatnonzero((areas<BACKEND_MINIMUM_TWICE_AREA)|(np.einsum('ij,ij->i',ref,normals)<=0))
    return bad,quantized


def choose_common_origin(vertices,triangles,*,required_edges,baseline_origin,maximum_candidates=4096):
    """Deterministic declared frame search, shared by every export partition.

    Critical immutable interface coordinates nominate axis origins; no vertex
    moves. Independent axes can preserve several small edges in different
    directions. Failure to find a frame is bounded evidence, not proof that
    no possible serialization frame exists.
    """
    v=np.asarray(vertices,float);t=np.asarray(triangles,np.int64);base=np.asarray(baseline_origin,float)
    bad,q=precision_faces(v,t,base)
    edges=[tuple(map(int,e))for e in required_edges if np.array_equal(q[e[0]],q[e[1]])]
    axes=[{float(base[i])}for i in range(3)]
    for a,b in edges:
        for i in range(3):axes[i].update((float(v[a,i]),float(v[b,i]),float(v[a,i]+(v[b,i]-v[a,i])/2)))
    # Quantization can also make three distinct points collinear. Preserve
    # those finite boundary anchors with a common frame instead of assuming
    # every collapsed facet contains an identical quantized endpoint pair.
    required_nodes={int(j)for edge in required_edges for j in edge}
    critical_nodes=required_nodes&set(np.unique(t[bad]).tolist())
    for j in critical_nodes:
        for axis in range(3):axes[axis].add(float(v[j,axis]))
    count=math.prod(map(len,axes))
    if count>maximum_candidates:
        return base.copy(),{'status':'Frame search budget exceeded','candidates':count,'searched':0,
                            'initial_precision_failures':len(bad),'remaining_precision_failures':len(bad)}
    best=None
    for origin in product(*(sorted(a)for a in axes)):
        origin=np.asarray(origin);failed,quantized=precision_faces(v,t,origin)
        error=float(np.linalg.norm(quantized+origin-v,axis=1).max(initial=0))
        score=(len(failed),error,tuple(origin))
        if best is None or score<best[0]:best=(score,origin.copy())
    return best[1],{'status':'Bounded deterministic frame search complete','candidates':count,'searched':count,
                    'initial_precision_failures':len(bad),'remaining_precision_failures':best[0][0],
                    'maximum_local_float32_world_error_m':best[0][1],'origin':best[1].tolist(),
                    'policy':'One data-derived frame across all material/collision/chunk partitions; no geometry change',
                    'native_transform_precision':'Unknown; local float32 model only'}


def _boundary_loops(edges):
    neighbors=defaultdict(list)
    for a,b in edges:neighbors[a].append(b);neighbors[b].append(a)
    if any(len(n)!=2 for n in neighbors.values()):raise ValueError('Cavity frontier is not disjoint cycles')
    remaining=set(edges);loops=[]
    while remaining:
        first=min(remaining);start,following=first;loop=[start];previous=start;current=following
        remaining.remove(first)
        while current!=start:
            loop.append(current)
            options=[p for p in neighbors[current]if p!=previous]
            if len(options)!=1:raise ValueError('Ambiguous cavity cycle')
            following=options[0];edge=tuple(sorted((current,following)))
            if edge not in remaining:raise ValueError('Repeated/nonclosing cavity frontier')
            remaining.remove(edge);previous,current=current,following
        loops.append(loop)
    return loops


def _components(face_ids,incidence,barriers):
    selected=set(face_ids);adj=defaultdict(set)
    for edge,faces in incidence.items():
        if edge in barriers:continue
        actual=[i for i in faces if i in selected]
        for i in actual:
            adj[i].update(j for j in actual if i!=j)
    while selected:
        todo=[min(selected)];component=set()
        while todo:
            i=todo.pop()
            if i in component:continue
            component.add(i);selected.remove(i);todo.extend(adj[i]-component)
        yield sorted(component)


def _grade(v,t):
    n=_normals(v,t)
    return np.divide(np.linalg.norm(n[:,:2],axis=1),np.abs(n[:,2]),
                     out=np.full(len(n),np.inf),where=n[:,2]!=0)


def _plane(q):
    n=np.cross(q[1]-q[0],q[2]-q[0])
    if n[2]==0:raise ValueError('Cavity has no injective XY chart')
    return q[0],-n[:2]/n[2]


def finite_surface_deviation(vertices,old,new):
    """Exact PL extrema occur at finite overlay polygon vertices, not centroids."""
    v=np.asarray(vertices,float);old=np.asarray(old,np.int64);new=np.asarray(new,np.int64)
    used=np.unique(np.r_[old.ravel(),new.ravel()]);origin=v[used,:2].min(0)
    polygons_old=[shapely.Polygon(v[f,:2]-origin)for f in old]
    polygons_new=[shapely.Polygon(v[f,:2]-origin)for f in new]
    if any(not p.is_valid or p.area<=0 for p in polygons_old+polygons_new):
        raise ValueError('Finite cavity requires valid nonzero projected facets')
    tree=shapely.STRtree(polygons_old);maximum=0.
    for face,p in zip(new,polygons_new):
        base_new,gradient_new=_plane(v[face])
        for j in tree.query(p,predicate='intersects'):
            intersection=p.intersection(polygons_old[j])
            coords=shapely.get_coordinates(intersection)
            if not len(coords):continue
            world=coords+origin;base_old,gradient_old=_plane(v[old[j]])
            error=np.abs(base_new[2]+(world-base_new[:2])@gradient_new-
                         base_old[2]-(world-base_old[:2])@gradient_old)
            maximum=max(maximum,float(error.max()))
    return maximum


def retriangulate_cavity(vertices,triangles,face_ids,*,required_edges=(),maximum_grade,
                         maximum_design_deviation_m,grade_residual=1e-7):
    """Replace a finite cavity using its exact existing frontier vertices."""
    v=np.asarray(vertices,float);t=np.asarray(triangles,np.int64);old=t[face_ids]
    incidence=edge_incidence(old)
    if any(len(f)>2 for f in incidence.values()):raise ValueError('Nonmanifold input cavity')
    frontier={e for e,f in incidence.items()if len(f)==1};loops=_boundary_loops(frontier)
    origin=v[np.unique(old),:2].min(0)
    areas=[abs(float(shapely.Polygon(v[loop,:2]-origin).area))for loop in loops]
    outer=int(np.argmax(areas));shell=loops[outer];holes=[p for i,p in enumerate(loops)if i!=outer]
    polygon=shapely.Polygon(v[shell,:2]-origin,[v[h,:2]-origin for h in holes])
    if not polygon.is_valid or polygon.area<=0:raise ValueError('Invalid or multivalued cavity chart')
    mapping={tuple(v[i,:2]-origin):i for loop in loops for i in loop}
    if len(mapping)!=sum(map(len,loops)):raise ValueError('Distinct frontier identities share XY; no welding permitted')
    replacement=[]
    for tri in shapely.get_parts(shapely.constrained_delaunay_triangles(polygon)):
        coords=np.asarray(tri.exterior.coords)[:3]
        try:face=[mapping[tuple(p)]for p in coords]
        except KeyError as error:raise ValueError('Triangulator introduced an unauthorized vertex')from error
        if _normals(v,np.asarray([face]))[0,2]<0:face[1],face[2]=face[2],face[1]
        replacement.append(face)
    replacement=np.asarray(sorted(replacement),np.int64)
    if not len(replacement):raise ValueError('Empty replacement cavity')
    after=edge_incidence(replacement)
    if {e for e,f in after.items()if len(f)==1}!=frontier or any(len(f)>2 for f in after.values()):
        raise ValueError('Cavity retriangulation changed a finite frontier or manifold incidence')
    if any(e not in after for e in required_edges if e in incidence):
        raise ValueError('Cavity retriangulation removed a required shared edge')
    old_union=shapely.union_all([shapely.Polygon(v[f,:2]-origin)for f in old])
    if not old_union.equals(polygon):raise ValueError('Cavity frontier does not describe the old finite surface')
    new_union=shapely.union_all([shapely.Polygon(v[f,:2]-origin)for f in replacement])
    if not new_union.equals(old_union):raise ValueError('Cavity retriangulation changed its finite domain')
    old_area=math.fsum(float(shapely.Polygon(v[f,:2]-origin).area)for f in old)
    new_area=math.fsum(float(shapely.Polygon(v[f,:2]-origin).area)for f in replacement)
    # Area is a secondary numeric audit; exact indexed frontier and finite union
    # checks above cannot be replaced with this scale-aware rounding bound.
    rounding=64*np.finfo(float).eps*max(old_area,new_area,1)*max(len(old),len(replacement))
    if abs(old_area-new_area)>rounding:raise ValueError('Replacement facets overlap or leave a hole')
    normal=_normals(v,replacement)
    if np.any(normal[:,2]<=0)or np.any(np.linalg.norm(normal,axis=1)<BACKEND_MINIMUM_TWICE_AREA):
        raise ValueError('Replacement has a reversed or backend-degenerate facet')
    grade=_grade(v,replacement)
    if grade.max()>maximum_grade+grade_residual:raise ValueError('Replacement exceeds declared ordinary-soil grade')
    deviation=finite_surface_deviation(v,old,replacement)
    if deviation>maximum_design_deviation_m:raise ValueError('Replacement exceeds generated-design deviation budget')
    return replacement,{'old_facets':len(old),'new_facets':len(replacement),
                         'frontier_edges':len(frontier),'maximum_grade':float(grade.max()),
                         'maximum_finite_design_deviation_m':deviation,'projected_area_m2':old_area,
                         'area_rounding_bound_m2':rounding,'shared_frontier_exact':True}


def remesh_generated(vertices,triangles,vertex_ids,*,protected_vertex_ids=(),required_edges=(),
                     origin,maximum_grade,maximum_design_deviation_m,maximum_passes=8):
    """Remove disposable quantization-colliding interior stars; retain all anchors.

    Equality in the *declared precision model* nominates disposable vertices;
    no source coordinates are merged and no chain-distance weld is performed.
    Required boundary identities are protected even when not source anchors.
    """
    v=np.asarray(vertices,float).copy();t=np.asarray(triangles,np.int64).copy();ids=list(vertex_ids)
    if len(ids)!=len(v)or len(set(ids))!=len(ids):raise ValueError('Unique stable vertex identities required')
    if not np.isfinite(v).all()or not np.isfinite([maximum_grade,maximum_design_deviation_m]).all()or maximum_grade<=0 or maximum_design_deviation_m<0:
        raise ValueError('Finite coordinates and explicit nonnegative design constraints required')
    by_id={s:i for i,s in enumerate(ids)}
    if not set(protected_vertex_ids)<=set(ids):raise ValueError('Unknown protected vertex identity')
    required={tuple(sorted((by_id[a],by_id[b])))for a,b in required_edges}
    locked={by_id[i]for i in protected_vertex_ids}|{i for e in required for i in e}
    initial=t.copy();original_edges=edge_incidence(t)
    if any(e not in original_edges for e in required):raise ValueError('Required common edge missing before remeshing')
    initial_boundary={e for e,faces in original_edges.items()if len(faces)==1}
    # Any original exterior edge also remains fixed, not only caller-named seams.
    locked|={i for e in initial_boundary for i in e}
    steps=[];rejections=[]
    for iteration in range(maximum_passes):
        bad,q=precision_faces(v,t,origin)
        if not len(bad):break
        used=np.unique(t);groups=defaultdict(list)
        for i in used:groups[tuple(q[i])].append(int(i))
        victims=set()
        affected=set(np.unique(t[bad]).tolist())
        for group in groups.values():
            if len(group)<2 or not affected.intersection(group):continue
            fixed=sorted(set(group)&locked);free=sorted(set(group)-locked,key=lambda i:ids[i])
            survivors=set(fixed or free[:1]);victims.update(set(free)-survivors)
        if not victims:break
        incident=np.flatnonzero(np.isin(t,list(victims)).any(1));incidence=edge_incidence(t)
        proposals=[];accepted_faces=set();accepted_victims=set()
        for component in _components(incident,incidence,required):
            local_victims=set(np.unique(t[component]))&victims
            try:
                replacement,audit=retriangulate_cavity(v,t,component,required_edges=required,
                    maximum_grade=maximum_grade,maximum_design_deviation_m=maximum_design_deviation_m)
                # Coordinate arrays are retained verbatim, but a protected
                # anchor must also remain a USED geometric vertex. A union of
                # neighboring free stars may surround an interior fixed point.
                protected_used=set(np.unique(t[component]))&locked
                if not protected_used<=set(np.unique(replacement)):
                    raise ValueError('Cavity would deactivate a protected/shared anchor')
                removed_used=set(np.unique(t[component]))-set(np.unique(replacement))
                # Do not make a local precision failure worse while explicitly
                # preserving a separate immutable micro-edge obstruction.
                old_bad=len(precision_faces(v,t[component],origin)[0]);new_bad=len(precision_faces(v,replacement,origin)[0])
                if new_bad>=old_bad:raise ValueError('Cavity does not improve the declared precision failure count')
                proposals.extend(replacement.tolist());accepted_faces.update(component);accepted_victims|=local_victims
                steps.append({'iteration':iteration,'removed_vertex_ids':[ids[i]for i in sorted(removed_used)],
                              'nominated_vertex_ids':[ids[i]for i in sorted(local_victims)],
                              'old_precision_failures':old_bad,'new_precision_failures':new_bad,**audit})
            except ValueError as error:
                rejections.append({'iteration':iteration,'generated_vertex_ids':[ids[i]for i in sorted(local_victims)],'reason':str(error)})
        if not accepted_faces:break
        keep=np.ones(len(t),bool);keep[list(accepted_faces)]=False
        t=np.r_[t[keep],np.asarray(proposals,np.int64)]
        after=edge_incidence(t)
        if any(len(f)>2 for f in after.values())or{e for e,faces in after.items()if len(faces)==1}!=initial_boundary:
            raise RuntimeError('Remesher violated exact global topology')
        if any(e not in after for e in required):raise RuntimeError('Remesher lost common interface identity')
    remaining,q=precision_faces(v,t,origin);obstructions=[]
    for edge in sorted(required):
        if np.array_equal(q[edge[0]],q[edge[1]]):
            obstructions.append({'vertex_ids':[ids[i]for i in edge],
                'world_xyz':v[list(edge)].tolist(),'edge_length_m':float(np.linalg.norm(v[edge[0]]-v[edge[1]])),
                'protected_source_anchor_flags':[i in {by_id[s]for s in protected_vertex_ids}for i in edge],
                'failed_invariant':'Required distinct shared-edge endpoints serialize to identical local float32 positions',
                'practical_consequence':'Every triangle incident on this exact edge collapses in this declared frame; interior retriangulation cannot fix it'})
    report={'schema':'nsjt-generated-cavity-remesh/2','input_facets':len(initial),'output_facets':len(t),
            'steps':steps,'rejected_cavities':rejections,'coordinates_unchanged':True,
            'protected_anchors_and_shared_edges_exact':True,'remaining_precision_faces':remaining.tolist(),
            'immutable_precision_obstructions':obstructions,'maximum_grade':float(_grade(v,t).max()),
            'maximum_generated_design_deviation_m':maximum_design_deviation_m,
            'clearance':'Unknown unless separately reverified against finite source/Forest/vehicle geometry',
            'physical_support':'Unknown; exact boundary preservation and design deviation are not native contact acceptance',
            'native_precision':'Unknown; float32 is a declared conditional model',
            'production_ready':False}
    return v,t,report
