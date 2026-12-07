"""Finite incident-facet expansion, preflight, and constrained terrain rebuild.

Expansion follows measured bad fixed boundary edges and actual indexed facet
neighbors. Budgets bound a single adaptive construction, not radius searches.
Only generated terrain is changed; finite R4 P33 inset facets are hard controls.
"""
from pathlib import Path
import argparse,json,time
import numpy as np
import shapely
from shapely.geometry import Polygon,Point,box
from scipy.spatial import cKDTree
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import dijkstra
from p40_context import DATA,load,save,sha
from p40r2_ownership import _parts,_barycentric,densify_ring
from p40r4_inset import finite_heights
from p40r5_constraints import solve_facets

DEFAULT={'grid_m':4.,'maximum_fronts':128,'maximum_selected_faces':16000,
         'maximum_area_m2':14000.,'maximum_lp_calls':4,'lp_seconds':30.,
         'maximum_gradient':1.,'identity_tolerance_m':1e-8}


def conform_ring(coords,authority,tree,tolerance=1e-8):
    """Project near-line numerical authority onto each finite generated edge.

    Unlike inserting slightly off-edge coordinates, this cannot create a
    retraced microscopic spike. Endpoints remain exact; joins are subsequently
    welded within the declared generated-coordinate identity tolerance.
    """
    coords=np.asarray(coords);answer=[]
    for a,b in zip(coords[:-1],coords[1:]):
        d=b-a;den=d@d
        if den<=tolerance*tolerance:continue
        inserts=[(0.,a)]
        for j in tree.query(shapely.LineString([a,b]),predicate='dwithin',distance=tolerance):
            u=float((authority[j]-a)@d/den);foot=a+u*d
            if 0<u<1 and np.linalg.norm(foot-authority[j])<=tolerance and np.linalg.norm(foot-b)>tolerance:inserts.append((u,foot))
        for _,p in sorted(inserts,key=lambda row:row[0]):
            if not answer or np.linalg.norm(answer[-1]-p)>tolerance:answer.append(p)
    if answer:answer.append(answer[0])
    return answer


def edge_index(t):
    raw=np.sort(np.r_[t[:,[0,1]],t[:,[1,2]],t[:,[2,0]]],axis=1)
    unique,inverse,counts=np.unique(raw,axis=0,return_inverse=True,return_counts=True)
    faces=np.tile(np.arange(len(t)),3);order=np.argsort(inverse,kind='stable');starts=np.r_[0,np.cumsum(counts)]
    return unique,inverse,faces,order,starts


def shared_arrangement(parts,insetparts,partrefs,partparents,precision=1e-7):
    """One noded generated arrangement, rather than independent Boolean rims.

    All cells use exactly the same finite linework and coordinate precision.
    Source triangles are not normalized or serialized here. Their finite plane
    references remain the authority for the generated inset cells.
    """
    original=list(parts)+list(insetparts)
    # V2 preserves protected coordinates exactly; old snapshots explicitly use
    # their original quantized generated-only construction mode.
    normalized=list(original) if precision is None else [shapely.set_precision(p,precision)for p in original]
    linework=shapely.union_all([p.boundary for p in normalized],grid_size=precision)
    cells=list(shapely.get_parts(shapely.polygonize(shapely.get_parts(linework))))
    domain=shapely.union_all(normalized)
    ins=normalized[len(parts):];tree=shapely.STRtree(ins)
    ring=[];inset=[];refs=[];parents=[]
    for cell in cells:
        witness=cell.representative_point()
        if not domain.covers(witness):continue
        choices=[int(i)for i in tree.query(witness,predicate='covered_by')]
        if choices:
            i=min(choices,key=lambda j:(partparents[j],j))
            inset.append(cell);refs.append(partrefs[i]);parents.append(partparents[i])
        else:ring.append(cell)
    result=shapely.union_all(ring+inset)
    delta=float(result.symmetric_difference(domain).area)
    budget=(64*np.finfo(float).eps*max(1.,max(map(abs,domain.bounds)))*max(1.,domain.length)) if precision is None else precision*domain.length+precision**2
    if delta>budget:
        raise ValueError('Common generated arrangement loses finite construction coverage')
    return ring,inset,refs,parents,{'cells':len(ring)+len(inset),'coverage_difference_m2':delta,
        'normalization_area_change_m2':float(domain.symmetric_difference(shapely.union_all(original)).area)}


def topology_report(xy,faces,domain,tolerance=2e-7):
    edges,count=np.unique(np.sort(np.r_[faces[:,[0,1]],faces[:,[1,2]],faces[:,[2,0]]],axis=1),axis=0,return_counts=True)
    free=edges[count==1];mid=xy[free].mean(axis=1)
    interior=free[shapely.distance(shapely.points(mid),domain.boundary)>tolerance]
    return {'internal_free_edges':interior.tolist(),'overincident_edges':edges[count>2].tolist(),
        'passed':not len(interior)and not np.any(count>2)}


def frontier(v,t,selected,index,eligible,maximum_grade=1.):
    edges,inverse,faces,order,starts=index
    take=np.zeros(len(t),bool);take[list(selected)]=True
    counts=np.bincount(inverse,weights=take[faces],minlength=len(edges));active=np.flatnonzero(counts==1)
    rows=[];bad=[];expand=set()
    for j in active:
        linked=faces[order[starts[j]:starts[j+1]]];outside=linked[~take[linked]]
        # A true free source-exclusion edge is not an immutable old-height
        # authority. Road controls are separately read from actual road edges.
        if not len(outside):continue
        p=v[edges[j]];run=float(np.linalg.norm(p[1,:2]-p[0,:2]));rise=float(abs(p[1,2]-p[0,2]))
        row={'edge_id':int(j),'vertex_ids':edges[j].tolist(),'world_xyz':p.tolist(),
             'outside_faces':outside.tolist(),'plan_run_m':run,'height_change_m':rise}
        rows.append(row)
        if rise>maximum_grade*run+1e-7:
            bad.append(row);expand.update(int(i)for i in outside if eligible[i])
    return rows,bad,expand


def fixed_path_obstructions(xy,faces,fixed,types,maximum_grade=1.):
    """Necessary Lipschitz bounds along actual connected finite mesh paths.

    A path is an explicit curve on this sheet, not a straight XY shortcut
    through exclusions. Passing this screen still does not prove facet fit.
    """
    edges=np.unique(np.sort(np.r_[faces[:,[0,1]],faces[:,[1,2]],faces[:,[2,0]]],axis=1),axis=0)
    lengths=np.linalg.norm(xy[edges[:,1]]-xy[edges[:,0]],axis=1)
    if np.any(lengths<=0):raise ValueError('Degenerate path edge requires retriangulation')
    graph=coo_matrix((np.r_[lengths,lengths],(np.r_[edges[:,0],edges[:,1]],np.r_[edges[:,1],edges[:,0]])),shape=(len(xy),len(xy))).tocsr()
    ids=np.array(sorted(fixed),int);height=np.array([fixed[int(i)]for i in ids])
    distance,previous=dijkstra(graph,directed=False,indices=ids,return_predecessors=True)
    delta=abs(height[:,None]-height[None,:]);run=distance[:,ids]
    bad=np.argwhere(np.triu(np.isfinite(run)&(delta>maximum_grade*run+1e-6),1))
    movable=set();immutable=[];rows=[]
    for a,b in bad:
        endpoints=ids[[a,b]];free=[int(i)for i in endpoints if types[int(i)]=='retained_generated_boundary']
        movable.update(free)
        if not free:immutable.append(endpoints.tolist())
        rows.append((float(delta[a,b]/run[a,b]),int(a),int(b)))
    witnesses=[]
    for grade,a,b in sorted(rows,reverse=True)[:12]:
        end=int(ids[b]);path=[end]
        while end!=ids[a]:
            end=int(previous[a,end])
            if end<0:raise ValueError('Path certificate predecessor inconsistent')
            path.append(end)
        witnesses.append({'endpoints':ids[[a,b]].tolist(),'plan_path_length_m':float(run[a,b]),'height_change_m':float(delta[a,b]),
            'necessary_path_grade':grade,'path_indices':path[::-1],
            'control_types':[types[int(i)]for i in ids[[a,b]]]})
    return {'violating_pairs':len(bad),'generated_controls_to_release':sorted(movable),'immutable_conflicts':immutable,'witnesses':witnesses,
            'scope':'Necessary actual connected-sheet path bound; not a global feasibility proof'}


def triangulate_patch(prior,selected,inset,outer,road,grid=4.,inset_reference=None,inset_parent_ids=None):
    v=prior['vertices'];t=prior['triangles'];selected=np.asarray(sorted(selected),int)
    # Explicit generated-only numerical topology normalization (0.1 micrometre).
    # Original P33 resources remain byte-identical; each derivative inset piece
    # is still evaluated on its actual finite P33 parent, never a sampled field.
    precision=1e-7
    polys=shapely.polygons(v[t[selected],:2]);rawdomain=shapely.union_all(polys);domain=shapely.set_precision(rawdomain,precision)
    insetpolys=shapely.polygons(inset[:,:,:2]);rawinset=shapely.union_all(insetpolys);insetdomain=shapely.set_precision(rawinset,precision)
    if insetdomain.difference(domain).area>1e-6:raise ValueError('Selected finite sheet does not cover the protected P33 inset')
    if inset_reference is None:inset_reference=inset
    if inset_parent_ids is None:inset_parent_ids=np.arange(len(inset))
    insetparts=[];partrefs=[];partparents=[]
    for parent in np.unique(inset_parent_ids):
        ids=np.flatnonzero(inset_parent_ids==parent)
        union=shapely.set_precision(shapely.union_all(insetpolys[ids]),precision)
        for p in _parts(union):insetparts.append(p);partrefs.append(inset_reference[ids[0]]);partparents.append(int(parent))
    ring=domain.difference(insetdomain);parts=[];debris=[]
    lo=np.floor(np.array(ring.bounds[:2])/grid).astype(int);hi=np.ceil(np.array(ring.bounds[2:])/grid).astype(int)
    for x in range(lo[0],hi[0]):
        for y in range(lo[1],hi[1]):
            for p in _parts(ring.intersection(box(x*grid,y*grid,(x+1)*grid,(y+1)*grid))):
                coords=shapely.get_coordinates(p);dist=np.linalg.norm(coords[:,None]-coords[None,:],axis=2)
                a,b=np.unravel_index(np.argmax(dist),dist.shape);direction=coords[b]-coords[a];length=np.linalg.norm(direction)
                width=float(np.max(abs((coords-coords[a])@np.array([-direction[1],direction[0]]))/length))if length else 0.
                if p.area<=1e-12 and width<=1e-8:
                    debris.append({'cell':[x,y],'area_m2':float(p.area),'maximum_line_width_m':width,'coordinates':coords.tolist()})
                else:parts.append(p)
    # A thin ring polygon can straddle a genuine P33 crease. Its boundary
    # heights are piecewise-linear, not one plane: conform that reference
    # breakline before testing fixed facets, rather than inventing a steep
    # linear triangle across the kink.
    unique_parent=np.unique(inset_parent_ids);refs=[inset_reference[np.flatnonzero(inset_parent_ids==i)[0]]for i in unique_parent]
    refpolys=shapely.polygons(np.asarray(refs)[:,:,:2]);reftree=shapely.STRtree(refpolys);partitioned=[]
    for p in parts:
        covered=[]
        for j in reftree.query(p,predicate='intersects'):
            intersection=p.intersection(shapely.set_precision(refpolys[j],precision))
            if intersection.area>1e-12:partitioned.extend(_parts(intersection));covered.append(intersection)
        rest=p.difference(shapely.union_all(covered))if covered else p
        partitioned.extend(q for q in _parts(rest)if q.area>1e-12)
    parts,insetparts,partrefs,partparents,arrangement=shared_arrangement(partitioned,insetparts,partrefs,partparents,precision)
    # Boolean normalization must not leave the new surface merely close to
    # its retained generated neighbors. Reattach finite outer points to the
    # exact old edge geometry BEFORE optimization and conform both sides.
    segments=np.array([r['world_xyz']for r in outer]);outertree=shapely.STRtree(shapely.linestrings(segments[:,:,:2]))
    endpoint=np.unique(segments[:,:,:2].reshape(-1,2),axis=0);endpointtree=cKDTree(endpoint);projection={};projected_debris=[]
    def attach(p):
        key=tuple(p)
        if key in projection:return projection[key]
        distance,index=endpointtree.query(p)
        if distance<=1e-7:answer=endpoint[index].copy()
        else:
            candidates=[]
            for j in outertree.query(Point(p),predicate='dwithin',distance=1e-7):
                a,b=segments[j,:,:2];d=b-a;u=np.clip((p-a)@d/(d@d),0,1);foot=a+u*d
                candidates.append((float(np.linalg.norm(p-foot)),int(j),foot))
            answer=min(candidates,key=lambda x:(x[0],x[1]))[2]if candidates else np.asarray(p)
        projection[key]=answer;return answer
    def attach_parts(original_parts):
        result=[];kept=[]
        for i,p in enumerate(original_parts):
            exterior=[attach(p)for p in np.asarray(p.exterior.coords)];holes=[[attach(p)for p in np.asarray(h.coords)]for h in p.interiors]
            q=Polygon(exterior,holes)
            if q.area<=1e-14:
                if p.area>1e-7*p.length:raise ValueError('Meaningful generated polygon collapsed during interface attachment')
                projected_debris.append({'old_area_m2':float(p.area),'old_perimeter_m':float(p.length),'coordinates':shapely.get_coordinates(p).tolist()});continue
            if not q.is_valid:raise ValueError('Retained-edge attachment requires local polygon retriangulation: '+shapely.is_valid_reason(q))
            result.append(q);kept.append(i)
        return result,kept
    parts,_=attach_parts(parts);insetparts,kept=attach_parts(insetparts)
    partrefs=[partrefs[i]for i in kept];partparents=[partparents[i]for i in kept]
    # Propagate actual inset and retained old boundary points to every cell.
    authority=np.unique(np.concatenate([shapely.get_coordinates(p)for p in parts+insetparts]),axis=0)
    tree=shapely.STRtree(shapely.points(authority));xy=[];lookup={};faces=[]
    def point(p):
        key=tuple(p)
        if key not in lookup:lookup[key]=len(xy);xy.append(np.asarray(p))
        return lookup[key]
    for p in parts:
        p=Polygon(densify_ring(p.exterior.coords,authority,tree,1e-10),[densify_ring(h.coords,authority,tree,1e-10)for h in p.interiors])
        if not p.is_valid:raise ValueError('Invalid constrained construction polygon: '+shapely.is_valid_reason(p)+' '+p.wkt)
        for tri in shapely.get_parts(shapely.constrained_delaunay_triangles(p)):
            if tri.area>0:faces.append([point(p)for p in np.asarray(tri.exterior.coords)[:3]])
    ring_count=len(faces);inset_refs=[];inset_parent_faces=[]
    # Retriangulate only generated clipped pieces within their P33 parent; no
    # change to that immutable reference's coordinates or facet planes.
    for p,ref,parent in zip(insetparts,partrefs,partparents):
        p=Polygon(densify_ring(p.exterior.coords,authority,tree,1e-10),[densify_ring(h.coords,authority,tree,1e-10)for h in p.interiors])
        if not p.is_valid:raise ValueError('Invalid generated finite-parent inset polygon')
        for tri in shapely.get_parts(shapely.constrained_delaunay_triangles(p)):
            if tri.area>0:faces.append([point(p)for p in np.asarray(tri.exterior.coords)[:3]]);inset_refs.append(ref);inset_parent_faces.append(parent)
    xy=np.asarray(xy);faces=np.asarray(faces,int);fixed={};types={};conflicts=[]
    topology=topology_report(xy,faces,domain)
    if not topology['passed']:raise ValueError('Common finite arrangement has internal open/nonmanifold edges: '+str(topology))
    def control(i,z,kind):
        if i in fixed and abs(fixed[i]-z)>1e-6:conflicts.append({'point':int(i),'values':[fixed[i],float(z)],'types':[types[i],kind]})
        else:fixed[i]=float(z);types[i]=kind
    for face,tri in zip(faces[ring_count:],inset_refs):
        for i,z in zip(face,_barycentric(xy[face],tri)):control(int(i),z,'finite_P33')
    outer_segments=np.asarray([r['world_xyz']for r in outer])
    outer_tree=shapely.STRtree(shapely.linestrings(outer_segments[:,:,:2]))
    road_tree=shapely.STRtree(shapely.linestrings(road[:,:,:2]))
    for i,p in enumerate(xy):
        for segments,tree,kind in [(outer_segments,outer_tree,'retained_generated_boundary'),(road,road_tree,'protected_road')]:
            for j in tree.query(Point(p),predicate='dwithin',distance=1e-7):
                a,b=segments[j];d=b-a;den=d[:2]@d[:2]
                if den<=1e-18:continue
                u=np.clip((p-a[:2])@d[:2]/den,0,1);foot=a+u*d
                if np.linalg.norm(foot[:2]-p)<=1e-7:control(i,foot[2],kind)
    # Historical generated geometry is a fitting objective, not fixed authority.
    target,ambiguous=finite_heights(xy,v[t[selected]])
    if ambiguous:
        # Separate generated references can overlap in projection. Only their
        # objective is averaged; fixed controls still reject branch ambiguity.
        old=v[t[selected]];polys=shapely.polygons(old[:,:,:2]);tr=shapely.STRtree(polys)
        for i in ambiguous:
            z=[float(_barycentric(xy[i:i+1],old[j])[0])for j in tr.query(Point(xy[i]),predicate='dwithin',distance=1e-7)]
            target[i]=float(np.mean(z))
    if not np.isfinite(target).all():raise ValueError('Finite old-soil objective support missing; no height extrapolation')
    return {'xy':xy,'faces':faces,'fixed':fixed,'types':types,'target':target,'ring_count':ring_count,
            'domain':domain,'conflicts':conflicts,'ambiguous_objective_points':len(ambiguous),'boolean_line_debris':debris,
            'inset_parent_faces':np.array(inset_parent_faces,int),'normalization_grid_m':precision,
            'shared_arrangement':arrangement,'local_topology':topology,
            'generated_domain_area_change_m2':float(domain.symmetric_difference(rawdomain).area),
            'generated_inset_area_change_m2':float(insetdomain.symmetric_difference(rawinset).area),
            'maximum_outer_reattachment_xy_m':max((float(np.linalg.norm(np.asarray(p)-q))for p,q in projection.items()),default=0.),
            'projected_boundary_line_debris':projected_debris}


def compose(prior,selected,patch,z,tolerance=1e-8):
    """Retain old faces outside patch and conform their finite interface edges."""
    oldv=prior['vertices'];oldt=prior['triangles'];vertices=list(oldv.copy());near=cKDTree(oldv);lookup={};maxsnap=0.
    def add(p):
        nonlocal maxsnap
        gap,i=near.query(p)
        if gap<=tolerance:maxsnap=max(maxsnap,float(gap));return int(i)
        key=tuple(np.round(np.asarray(p)/tolerance).astype(np.int64));candidates=[]
        for dx in(-1,0,1):
            for dy in(-1,0,1):
                for dz in(-1,0,1):
                    neighbor=(key[0]+dx,key[1]+dy,key[2]+dz)
                    for j in lookup.get(neighbor,[]):
                        gap=float(np.linalg.norm(vertices[j]-p))
                        if gap<=tolerance:candidates.append((gap,j))
        if candidates:
            gap,j=min(candidates);maxsnap=max(maxsnap,gap);return j
        index=len(vertices);vertices.append(np.asarray(p).copy());lookup.setdefault(key,[]).append(index);return index
    pxyz=np.c_[patch['xy'],z];pmap=np.array([add(p)for p in pxyz]);boundary=patch['domain'].boundary
    authority=patch['xy'][shapely.distance(shapely.points(patch['xy']),boundary)<=1e-7]
    tree=shapely.STRtree(shapely.points(authority));faces=[];lineage=[]
    selected=set(selected)
    for i,f in enumerate(oldt):
        if i in selected:continue
        q=oldv[f];poly=Polygon(q[:,:2])
        if poly.distance(boundary)>1e-7 or poly.area<=1e-14:faces.append(f.tolist());lineage.append(i);continue
        ring=densify_ring(poly.exterior.coords,authority,tree,1e-8)
        if len(ring)==4:faces.append(f.tolist());lineage.append(i);continue
        for tri in shapely.get_parts(shapely.constrained_delaunay_triangles(Polygon(ring))):
            xy=np.asarray(tri.exterior.coords)[:3];height=_barycentric(xy,q)
            xyz=np.c_[xy,height]
            if np.cross(xyz[1]-xyz[0],xyz[2]-xyz[0])@np.cross(q[1]-q[0],q[2]-q[0])<0:xyz=xyz[::-1]
            faces.append([add(p)for p in xyz]);lineage.append(i)
    lineage=np.asarray(lineage,int);newowner=int(prior['owners'].max())+1
    output={'vertices':np.asarray(vertices),'triangles':np.r_[np.asarray(faces,int),pmap[patch['faces']]],
            'owners':np.r_[prior['owners'][lineage],np.full(len(patch['faces']),newowner)],
            'roles':np.r_[prior['roles'][lineage],np.full(patch['ring_count'],5),np.full(len(patch['faces'])-patch['ring_count'],6)],
            'parent_triangle':np.r_[prior['parent_triangle'][lineage],np.full(patch['ring_count'],-1),patch['inset_parent_faces']],
            'input_triangle':np.r_[lineage,np.full(len(patch['faces']),-1)]}
    if 'collision_enabled'in prior:
        output['collision_enabled']=np.r_[prior['collision_enabled'][lineage],np.ones(len(patch['faces']),bool)]
    order=np.argsort(output['owners'],kind='stable')
    for key in ('triangles','owners','roles','parent_triangle','input_triangle','collision_enabled'):
        if key in output:output[key]=output[key][order]
    return output,{'maximum_coordinate_snap_m':maxsnap,'old_vertices_unchanged':bool(np.array_equal(output['vertices'][:len(oldv)],oldv)),
                   'selected_old_faces':len(selected),'new_owner':newowner,'actual_triangles':len(output['triangles'])}


def build(output,config=None):
    c=dict(DEFAULT,**(config or {}));output=Path(output)
    for key in ('maximum_fronts','maximum_selected_faces','maximum_lp_calls'):
        if not np.isfinite(c[key])or int(c[key])!=c[key]or c[key]<1:raise ValueError('Finite positive integral adaptive budgets required')
    for key in ('grid_m','maximum_area_m2','maximum_gradient','identity_tolerance_m','lp_seconds'):
        if not np.isfinite(c[key])or c[key]<=0:raise ValueError('Finite positive geometric/solver limits required')
    if output.exists():raise ValueError('Fresh adaptive output required')
    priorpath=DATA/'p40r3/coverage_composition03/geometry.npz';insetpath=DATA/'p40r4/inset03/geometry.npz';localpath=DATA/'p40r4/inset03/local_construction.npz'
    prior=dict(np.load(priorpath));r4=np.load(insetpath);local=np.load(localpath);v,t=prior['vertices'],prior['triangles']
    manifest=load(DATA/'p40r3/coverage_composition03/manifest.json');flags={int(c['owner']):c['collisionType']!='None'for c in manifest['chunks']}
    prior['collision_enabled']=np.array([flags[int(i)]for i in prior['owners']],bool)
    mapped=r4['input_triangle']>=0;oldids=r4['input_triangle'][mapped]
    exact=np.all(r4['triangles'][mapped]==t[oldids],axis=1)
    selected=set(map(int,np.setdiff1d(np.arange(len(t)),oldids[exact])))
    inset=local['new_world_vertices'][local['new_faces'][int(local['ring_face_count']):]]
    insetparents=r4['parent_triangle'][r4['roles']==6]
    frozenpath=DATA/'p33/landscape03/terrain_geometry.npz';frozen=np.load(frozenpath)
    insetrefs=frozen['vertices'][frozen['triangles'][insetparents]]
    roadpath=DATA/'p40r/terrain_seed05/active_constraints.npz';road=np.load(roadpath)['road_edges']
    index=edge_index(t);eligible=np.isin(prior['roles'],(0,1));history=[];lp_calls=0;answer=None;patch=None
    started=time.perf_counter();status='Blocked';reason='Adaptive budget exhausted'
    output.mkdir(parents=True)
    for iteration in range(c['maximum_fronts']+1):
        poly=shapely.union_all(shapely.polygons(v[t[sorted(selected)],:2]));area=float(poly.area)
        if len(selected)>c['maximum_selected_faces']or area>c['maximum_area_m2']:
            reason='Bounded generated domain budget reached before feasible boundary';break
        outer,bad,neighbors=frontier(v,t,selected,index,eligible,c['maximum_gradient'])
        row={'front':iteration,'selected_faces':len(selected),'area_m2':area,'fixed_outer_edges':len(outer),'incompatible_edges':bad};history.append(row)
        if bad:
            if not neighbors-selected:reason='Fixed boundary obstructed by ineligible/unavailable neighbor';break
            # A microscopic chain should not consume one entire adaptive step
            # per sliver: release the actual finite vertex stars of violated
            # edges as well as their immediate opposite facets.
            bad_vertices=np.unique(np.array([r['vertex_ids']for r in bad]))
            star=np.flatnonzero(np.any(np.isin(t,bad_vertices),axis=1)&eligible)
            neighbors.update(map(int,star));row['released_incident_star_faces']=len(neighbors-selected)
            selected.update(neighbors);continue
        try:patch=triangulate_patch(prior,selected,inset,outer,road,c['grid_m'],insetrefs,insetparents)
        except ValueError as ex:reason=str(ex);break
        if patch['conflicts']:reason='Conflicting fixed controls on the constructed sheet';row['control_conflicts']=patch['conflicts'];break
        row['boolean_line_debris']=patch['boolean_line_debris']
        row['numerical_normalization']={k:patch[k]for k in('normalization_grid_m','generated_domain_area_change_m2','generated_inset_area_change_m2','maximum_outer_reattachment_xy_m','projected_boundary_line_debris')}
        # A fixed-facet contradiction can be diagnosed without spending an LP
        # solve. Release only incident generated authority, never road/P33.
        from p40r5_constraints import gradient_matrix
        try:g=gradient_matrix(patch['xy'],patch['faces'])
        except ValueError as ex:reason=str(ex);break
        fixedz=np.zeros(len(patch['xy']));fixedmask=np.zeros(len(fixedz),bool)
        for i,value in patch['fixed'].items():fixedz[i]=value;fixedmask[i]=True
        norm=np.linalg.norm((g@(fixedz-np.median(fixedz[fixedmask]))).reshape(-1,2),axis=1)
        badfixed=np.flatnonzero(np.all(fixedmask[patch['faces']],axis=1)&(norm>c['maximum_gradient']+1e-7))
        if len(badfixed):
            row['incompatible_fixed_facets']=[{'face':int(i),'gradient_norm':float(norm[i]),
                'world_xyz':np.c_[patch['xy'][patch['faces'][i]],fixedz[patch['faces'][i]]].tolist(),
                'control_types':[patch['types'][int(j)]for j in patch['faces'][i]]}for i in badfixed]
            points=np.unique(patch['faces'][badfixed]);movable=[i for i in points if patch['types'][int(i)]=='retained_generated_boundary']
            segments=np.array([r['world_xyz']for r in outer]);tree=shapely.STRtree(shapely.linestrings(segments[:,:,:2]))
            release=set()
            for i in movable:
                for j in tree.query(Point(patch['xy'][i]),predicate='dwithin',distance=1e-7):
                    release.update(outer[j]['outside_faces'])
                    vi=outer[j]['vertex_ids'];release.update(map(int,np.flatnonzero(np.any(np.isin(t,vi),axis=1)&eligible)))
            release={int(i)for i in release if eligible[i]}-selected
            if not release:reason='Actual fixed-facet obstruction without releasable generated authority';break
            selected.update(release);continue
        pathcheck=fixed_path_obstructions(patch['xy'],patch['faces'],patch['fixed'],patch['types'],c['maximum_gradient'])
        row['fixed_path_preflight']=pathcheck
        if pathcheck['immutable_conflicts']:
            reason='Protected controls contradict an actual finite-sheet path; topology/domain adaptation required';break
        if pathcheck['generated_controls_to_release']:
            segments=np.array([r['world_xyz']for r in outer]);tree=shapely.STRtree(shapely.linestrings(segments[:,:,:2]));release=set()
            for i in pathcheck['generated_controls_to_release']:
                for j in tree.query(Point(patch['xy'][i]),predicate='dwithin',distance=1e-7):
                    release.update(int(k)for k in outer[j]['outside_faces']if eligible[k])
                    release.update(map(int,np.flatnonzero(np.any(np.isin(t,outer[j]['vertex_ids']),axis=1)&eligible)))
            if not release-selected:reason='Connected-sheet contradiction reaches unavailable generated neighbor';break
            selected.update(release);continue
        if lp_calls>=c['maximum_lp_calls']:reason='Bounded LP budget reached before another solve';break
        lp_calls+=1
        try:z,fit=solve_facets(patch['xy'],patch['faces'],patch['target'],patch['fixed'],maximum_grade=c['maximum_gradient'],time_limit_seconds=c['lp_seconds'])
        except ValueError as ex:reason=str(ex);break
        row['fit']=fit
        if z is not None:
            result,composition=compose(prior,selected,patch,z,c['identity_tolerance_m']);answer=result
            row['composition']=composition;status='Passed bounded constrained construction';reason='Whole composition physical/structural checks still required';break
        if lp_calls>=c['maximum_lp_calls']:reason='Conservative constrained construction infeasible/unconverged; bounded LP budget reached';break
        # A constrained elastic certificate distinguishes a genuine protected
        # problem from incompatible generated authority. Road/P33 remain hard;
        # only old generated boundary heights become fitting objectives.
        hard={i:value for i,value in patch['fixed'].items()if patch['types'][i]!='retained_generated_boundary'}
        lp_calls+=1
        elastic,certificate=solve_facets(patch['xy'],patch['faces'],patch['target'],hard,
            maximum_grade=c['maximum_gradient'],time_limit_seconds=c['lp_seconds'])
        row['generated_boundary_release_certificate']=certificate
        if elastic is None:
            reason='Protected-only constrained domain infeasible/unconverged; no unsupported boundary waiver';break
        changed=[i for i,value in patch['fixed'].items()if patch['types'][i]=='retained_generated_boundary'and abs(elastic[i]-value)>1e-6]
        row['required_generated_boundary_changes']=[{'point':int(i),'xy':patch['xy'][i].tolist(),
            'old_z':patch['fixed'][i],'feasible_z':float(elastic[i])}for i in changed]
        np.savez_compressed(output/f'boundary_release_certificate_{iteration:03d}.npz',xy=patch['xy'],triangles=patch['faces'],z=elastic)
        segments=np.array([r['world_xyz']for r in outer]);tree=shapely.STRtree(shapely.linestrings(segments[:,:,:2]));expand=set()
        for i in changed:
            for j in tree.query(Point(patch['xy'][i]),predicate='dwithin',distance=1e-7):
                expand.update(int(k)for k in outer[j]['outside_faces']if eligible[k])
                expand.update(map(int,np.flatnonzero(np.any(np.isin(t,outer[j]['vertex_ids']),axis=1)&eligible)))
        if not expand-selected:reason='No eligible finite frontier remains';break
        selected.update(expand)
    np.save(output/'selected_original_faces.npy',np.array(sorted(selected),int))
    if patch is not None:
        np.savez_compressed(output/'local_construction.npz',xy=patch['xy'],triangles=patch['faces'],targets=patch['target'],
                            fixed_indices=np.array(sorted(patch['fixed']),int),fixed_values=np.array([patch['fixed'][i]for i in sorted(patch['fixed'])]),
                            ring_count=patch['ring_count'],inset_parent_faces=patch['inset_parent_faces'],**({'z':z}if 'z'in locals()and z is not None else{}))
    if answer is not None:np.savez_compressed(output/'geometry.npz',**answer)
    report={'schema':'nsjt-p40r5-adaptive-construction/1','status':status,'reason':reason,'config':c,'fronts':history,'lp_calls':lp_calls,
            'source_and_frozen_road_changed':False,'native_ready':False,'whole_composition_qualified':False,
            'inputs':{str(p):sha(p)for p in (priorpath,insetpath,localpath,roadpath,frozenpath,Path(__file__),Path(__file__).with_name('p40r5_constraints.py'))},
            'elapsed_seconds':time.perf_counter()-started,'geometry_sha256':sha(output/'geometry.npz')if answer is not None else None}
    save(output/'report.json',report);return report


if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--output',required=True);a=p.parse_args();r=build(a.output);print(json.dumps({k:r[k]for k in('status','reason','lp_calls','geometry_sha256','elapsed_seconds')}))
