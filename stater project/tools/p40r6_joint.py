"""Coupled generated soil and finite native-source rim; no source mutation.

A source-derived finite 3D seam joins lowered generated soil to native soil.
It is not a tolerance exemption or a fixed copy of six historical soil faces.
The planted function is checked on the actual joined 3D contour.
"""
from pathlib import Path
import argparse,json,collections
import numpy as np
import shapely
from p40_context import DATA,load,save,sha
from p40r2_scenery import SourceCache
from p40r3_contacts import collision_facet_ids,inspect_contacts
from p40r4_infrastructure import retained_road_index,road_prism_conflicts
from p40r4_roots import qualify_planted_node,_contour,collision_node_topology
from p40r4_junction import segment_triangle_interval,interval_union
from p40r5_interfaces import append_active_ribbons,active_surface_policy,query_patch
from p40r5_interfaces import closest_on_triangles
from p40r5_infrastructure import reconstruct_support_patch
from scipy.spatial import cKDTree
from shapely.ops import split
from p40r3_branches import plane_section


def conform_rim_to_supports(data,new_faces,planes,tolerance=1e-8,remesh_evidence=None,anchor_count=None):
    """Partition generated rims using FINITE original intersection linework.

    Original source facets and every existing vertex stay exact. No support
    plane is extended beyond its real triangle. Shared contact endpoints node
    the common world pool before polygonization and constrained triangulation.
    """
    from p40r_clearance import contact_points
    v=data['vertices'];t=data['triangles'];newset=set(map(int,new_faces));vertices=v.tolist()
    tree=cKDTree(v);extra={};source=np.unique(np.asarray(planes),axis=0)
    def point(p):
        d,i=tree.query(p)
        if d<=tolerance:return int(i)
        key=tuple(np.round(p/tolerance).astype(np.int64))
        for off in np.ndindex(3,3,3):
            neighbor=tuple(key[j]+off[j]-1 for j in range(3))
            for i in extra.get(neighbor,[]):
                if np.linalg.norm(np.asarray(vertices[i])-p)<=tolerance:return i
        i=len(vertices);vertices.append(p.tolist());extra.setdefault(key,[]).append(i);return i
    faces=[];lineage=[];ids=[];evidence=[]
    for i,f in enumerate(t):
        if i not in newset:faces.append(f.tolist());lineage.append(i);continue
        tri=v[f];u=tri[1]-tri[0];u/=np.linalg.norm(u)
        normal=np.cross(tri[1]-tri[0],tri[2]-tri[0]);normal/=np.linalg.norm(normal);basis=np.array([u,np.cross(normal,u)])
        ring=(tri-tri[0])@basis.T;poly=shapely.Polygon(ring);segments=[];edgepoints=[]
        for q in source:
            if np.any(q.max(0)<tri.min(0)-1e-7)or np.any(q.min(0)>tri.max(0)+1e-7):continue
            n=np.cross(q[1]-q[0],q[2]-q[0]);n/=np.linalg.norm(n)
            if np.linalg.norm(np.cross(n,normal))<=1e-7:continue
            p=contact_points(tri,q,tolerance=1e-7)
            if not len(p):continue
            xy=(p-tri[0])@basis.T;actual=[]
            for x in xy:
                distance=poly.boundary.distance(shapely.Point(x))
                if distance<=1e-7:x=np.asarray(shapely.line_interpolate_point(poly.boundary,shapely.line_locate_point(poly.boundary,shapely.Point(x))).coords)[0]
                j=point(tri[0]+x@basis);x=(np.asarray(vertices[j])-tri[0])@basis.T
                actual.append(x);edgepoints.append(x)
            actual=np.array(actual)
            if len(actual)>=2:
                d=np.linalg.norm(actual[:,None]-actual[None,:],axis=2);aa,bb=np.unravel_index(np.argmax(d),d.shape)
                if d[aa,bb]>tolerance:segments.append(shapely.LineString([actual[aa],actual[bb]]))
        # Insert point-only finite contacts into the actual parent boundary.
        # Otherwise an adjacent rim can retain an indexed T junction.
        boundary=[]
        for aa,bb in zip(ring,np.roll(ring,-1,axis=0)):
            delta=bb-aa;den=delta@delta;entries=[(0.,aa)]
            for x in edgepoints:
                parameter=float((x-aa)@delta/den)
                if 0<parameter<1 and np.linalg.norm(x-aa-parameter*delta)<=1e-7:entries.append((parameter,aa+parameter*delta))
            boundary.extend(x for _,x in sorted(entries,key=lambda r:r[0]))
        linework=[shapely.LineString(boundary+[boundary[0]]),*segments]
        # One numerical noding resolution, bounded below; no triangle is
        # dropped after serialization and no original coordinate is rounded.
        noded=shapely.node(shapely.set_precision(shapely.union_all(linework),tolerance))
        parts=[p for p in shapely.get_parts(shapely.polygonize(shapely.get_parts(noded)))
            if poly.buffer(1e-7).covers(p.representative_point())]
        canonical_parts=[]
        for p in parts:
            mapped=[point(tri[0]+x@basis)for x in np.asarray(p.exterior.coords)[:-1]];ringids=[]
            for j in mapped:
                if not ringids or j!=ringids[-1]:ringids.append(j)
            if len(ringids)>1 and ringids[-1]==ringids[0]:ringids.pop()
            if len(set(ringids))!=len(ringids):raise ValueError('Nonconsecutive duplicate in finite canonical ring')
            if len(ringids)<3:continue
            canonical=shapely.Polygon((np.asarray([vertices[j]for j in ringids])-tri[0])@basis.T)
            if not canonical.is_valid or canonical.area<=0:raise ValueError('Finite canonical ring loses topology')
            canonical_parts.append(canonical)
        parts=canonical_parts
        union=shapely.union_all(parts);distance=float(shapely.hausdorff_distance(poly.boundary,union.boundary))
        area=float(poly.symmetric_difference(union).area)
        if not parts or not np.isfinite(distance)or distance>1e-7 or area>1e-7*poly.length:raise ValueError('Finite rim arrangement loses original parent coverage')
        evidence.append({'input_face':int(i),'actual_finite_segments':len(segments),'maximum_boundary_change_m':distance,'symmetric_difference_area_m2':area})
        for p in parts:
            for piece in shapely.get_parts(shapely.constrained_delaunay_triangles(p)):
                xyz=tri[0]+np.asarray(piece.exterior.coords)[:3]@basis;ff=[point(p)for p in xyz];actual=np.asarray([vertices[j]for j in ff])
                if len(set(ff))!=3 or np.linalg.norm(np.cross(actual[1]-actual[0],actual[2]-actual[0]))<=1e-12:
                    raise ValueError('Finite conformance emits degenerate facet: '+json.dumps({'input_face':int(i),'actual_points':actual.tolist()}))
                if np.cross(actual[1]-actual[0],actual[2]-actual[0])@normal<0:ff=ff[::-1]
                ids.append(len(faces));faces.append(ff);lineage.append(i)
    lineage=np.array(lineage,int);result={k:(np.asarray(value)[lineage]if k!='vertices'and len(value)==len(t)else np.asarray(value).copy())for k,value in data.items()}
    result['vertices']=np.array(vertices);result['triangles']=np.array(faces,int)
    if remesh_evidence is not None:remesh_evidence.update(method='Actual finite source/rim contact linework, no infinite support planes',
        coordinate_resolution_m=tolerance,total_generated_reconstruction_band_m=1e-7,source_geometry_changed=False,
        original_generated_prefix_changed=False,exact_anchor_prefix_count=len(v),maximum_initial_ribbon_vertex_change_m=0.,facets=evidence,
        maximum_boundary_change_m=max((r['maximum_boundary_change_m']for r in evidence),default=0.),
        symmetric_difference_area_m2=sum(r['symmetric_difference_area_m2']for r in evidence))
    return result,np.array(ids,int)


def joined_root_function(node,source,soil,rim,*,branch,access,tolerance=1e-5):
    """Retain root-function tests, extend scalar continuity to a finite3D join.

    Only the scalar interface/contour failures can be superseded, and only by
    an actual closed 3D planted contour plus separately qualified finite seam.
    No original collider, source collar or accessible-space rule is relaxed.
    """
    scalar=qualify_planted_node(node,source,soil,branch_id=branch,protected_access=access)
    combined=_contour(node,np.concatenate([source,soil,rim]),tolerance)
    allowed={'Soil branch has a multivalued or discontinuous interface',
        'Source and generated soil do not form one closed planted contour'}
    residual=[r for r in scalar.get('reasons',[])if r not in allowed]
    # Only the serialized common XY rim may have different branch heights.
    # A true positive-area interior multivalued soil patch is never pardoned
    # by adding an unrelated vertical face or closing a tree contour.
    sd=shapely.union_all(shapely.polygons(source[:,:,:2]));gd=shapely.union_all(shapely.polygons(soil[:,:,:2]));overlap=sd.intersection(gd)
    outside=overlap.difference(sd.boundary.buffer(1e-7)).union(overlap.difference(gd.boundary.buffer(1e-7)))
    if outside.area>1e-15:residual.append('Interior multivalued soil outside actual numerical shared rims')
    # A finite 3D rim must actually intersect this node; a remote dummy join
    # cannot promote an open gap to rooted continuity.
    seamcontour=_contour(node,rim,tolerance)if len(rim)else{'contacts':[]}
    passed=not residual and combined['qualified'] and bool(seamcontour.get('contacts'))
    return {'status':'Passed joined3D root function'if passed else'Blocked','remaining_reasons':residual,
        'scalar_reference':scalar,'actual_joined_contour':combined,'actual_seam_node_contacts':seamcontour,
        'rim_source_and_generated_contact_qualification':'Required separately',
        'native_acceptance':'Unknown; finite3D function only'}


def curtain_section(source,point,direction,tolerance=1e-6):
    """Finite connected source cross-section through one actual soil contact."""
    rows=plane_section(source,np.asarray(point)[:2],direction,half_length_m=50.)
    segments=[np.array(r['station_z_m'])for r in rows if np.linalg.norm(np.diff(r['station_z_m'],axis=0))>1e-10]
    if not segments:return {'qualified':False,'reason':'No finite source section'}
    pts=np.array(segments).reshape(-1,2);parent=np.arange(len(pts))
    def find(i):
        while parent[i]!=i:parent[i]=parent[parent[i]];i=int(parent[i])
        return int(i)
    for i,j in cKDTree(pts).query_pairs(tolerance):
        a,b=find(i),find(j);parent[max(a,b)]=min(a,b)
    edges={tuple(sorted((find(i),find(i+1))))for i in range(0,len(pts),2)if find(i)!=find(i+1)}
    graph=collections.defaultdict(set)
    for i,j in edges:graph[i].add(j);graph[j].add(i)
    target=np.array([0.,point[2]]);seeds=[]
    for k,seg in enumerate(segments):
        d=seg[1]-seg[0];u=np.clip((target-seg[0])@d/(d@d),0,1)
        if np.linalg.norm(target-seg[0]-u*d)<=tolerance:seeds.append(find(k*2))
    if not seeds:return {'qualified':False,'reason':'Contact is not on finite source section'}
    seen=set();todo=[seeds[0]]
    while todo:
        i=todo.pop()
        if i in seen:continue
        seen.add(i);todo.extend(graph[i]-seen)
    branches=[i for i in seen if len(graph[i])>2]
    if any(i not in seen for i in seeds)or any(abs(pts[i,1]-point[2])<=tolerance for i in branches):
        return {'qualified':False,'reason':'Ambiguous/branched finite section at soil contact',
            'branch_height_offsets_m':[float(pts[i,1]-point[2])for i in branches]}
    z=np.array([pts[i,1]for i in seen]);buried=float(point[2]-z.min());exposed=float(z.max()-point[2])
    return {'qualified':buried>tolerance and exposed>tolerance,'buried_extent_m':buried,'exposed_extent_m':exposed,
        'finite_cross_section_z_m':[float(z.min()),float(z.max())],'no_global_solid_inferred':True,
        'remote_source_branch_height_offsets_m':[float(pts[i,1]-point[2])for i in branches]}


def standing_crease(source,point,neighbors,tolerance=1e-6):
    """Finite shared standing edge at a turning contact, never an infinite plane.

    A perpendicular section can stop at an exact source corner. Here the
    original shared edge itself must extend strictly below AND above soil,
    with both outgoing measured contact segments on its incident faces.
    """
    p=np.asarray(point,float);neighbors=np.asarray(neighbors,float)
    if neighbors.shape!=(2,3):return {'qualified':False,'reason':'Exactly two aggregate outgoing contact segments required'}
    vertices,iv=np.unique(np.asarray(source).reshape(-1,3),axis=0,return_inverse=True);faces=iv.reshape(-1,3)
    incident=collections.defaultdict(list)
    for i,f in enumerate(faces):
        for a,b in zip(f,np.roll(f,-1)):incident[tuple(sorted((int(a),int(b))))].append(i)
    for edge,ids in sorted(incident.items()):
        if len(ids)!=2:continue
        a,b=vertices[list(edge)];d=b-a;den=d@d
        if den<=1e-20:continue
        u=float(np.clip((p-a)@d/den,0,1));distance=float(np.linalg.norm(p-a-u*d))
        if distance>tolerance:continue
        tri=np.asarray(source)[ids];n=np.cross(tri[:,1]-tri[:,0],tri[:,2]-tri[:,0]);length=np.linalg.norm(n,axis=1)
        if np.any(length<=1e-12)or np.any(abs(n[:,2])>=.05*length):continue
        n/=length[:,None]
        if np.linalg.norm(np.cross(n[0],n[1]))<=1e-6:continue
        buried=float(p[2]-min(a[2],b[2]));exposed=float(max(a[2],b[2])-p[2])
        if min(buried,exposed)<=tolerance:continue
        support=[]
        for other in neighbors:
            segment=np.array([p,other]);support.append([int(i)for i,q in zip(ids,tri)
                if interval_union([iv]if(iv:=segment_triangle_interval(segment,q,tolerance))else[])==[[0.,1.]]])
        if not all(support)or not any(i!=j for i in support[0]for j in support[1]):continue
        return {'qualified':True,'finite_standing_crease':True,'shared_source_facets':ids,
            'shared_source_edge':np.array([a,b]).tolist(),'edge_distance_m':distance,
            'buried_extent_m':buried,'exposed_extent_m':exposed,'outgoing_contact_facet_support':support,
            'policy':'Original finite standing corner edge remains buried below and exposed above actual two-sided contact'}
    return {'qualified':False,'reason':'No finite shared standing source edge with two-sided contact support'}


def qualify_curtain(source,contacts,soil,road,tolerance=1e-6):
    """Local standing-shell embedding, not a closed-volume exemption."""
    rows=[]
    n=np.cross(source[:,1]-source[:,0],source[:,2]-source[:,0]);length=np.linalg.norm(n,axis=1)
    standing=source[(length>1e-12)&(abs(n[:,2])<.05*length)]
    if not len(standing):return {'qualified':False,'reason':'No actual near-vertical standing source surface','section_checks':[],'road_prism_conflicts':[]}
    # Entry/exit is relative to the standing shell. A horizontal authored cap
    # may close a component without removing the real wall/base crease.
    vertices,iv=np.unique(standing.reshape(-1,3),axis=0,return_inverse=True);faces=iv.reshape(-1,3)
    edges,count=np.unique(np.sort(np.r_[faces[:,[0,1]],faces[:,[1,2]],faces[:,[2,0]]],axis=1),axis=0,return_counts=True)
    boundary=vertices[edges[count==1]]
    # Triangle-pair endpoints can lie inside the full contact curve. Only an
    # endpoint of the aggregate finite embedding is an entry/exit. Weld the
    # measured witnesses, deduplicate identical segments, and count neighbors.
    contact_segments=np.array([[r['contact']['witnesses'][0],r['contact']['witnesses'][-1]]for r in contacts])
    aggregate=contact_segments.reshape(-1,3);parent=np.arange(len(aggregate))
    def find(i):
        while parent[i]!=i:parent[i]=parent[parent[i]];i=int(parent[i])
        return int(i)
    for i,j in cKDTree(aggregate).query_pairs(tolerance):
        a,b=find(i),find(j);parent[max(a,b)]=min(a,b)
    adjacency=collections.defaultdict(set)
    for i in range(0,len(aggregate),2):
        a,b=find(i),find(i+1)
        if a!=b:adjacency[a].add(b);adjacency[b].add(a)
    for record in contacts:
        segment=np.asarray(record['contact']['witnesses']);a,b=segment[0],segment[-1];delta=b[:2]-a[:2];length=np.linalg.norm(delta)
        if length<=tolerance:return {'qualified':False,'reason':'No horizontal finite contact span'}
        tangent=delta/length;stations=(source[:,:,:2].reshape(-1,2)-a[:2])@tangent
        probes=np.unique(np.r_[0.,.5,1.,stations[(stations>0)&(stations<length)]/length])
        direction=np.array([-tangent[1],tangent[0]])
        for u in probes:
            p=a+u*(b-a);q=curtain_section(source,p,direction,tolerance)
            nearest=int(np.argmin(np.linalg.norm(aggregate-p,axis=1)))
            group=find(nearest);degree=len(adjacency[group])if np.linalg.norm(aggregate[nearest]-p)<=tolerance else 0
            if not q['qualified']and degree==2:
                crease=standing_crease(source,p,[aggregate[j]for j in sorted(adjacency[group])],tolerance)
                if crease['qualified']:q={**q,**crease,'section_extraction_limitation':'Perpendicular cut at exact standing corner; finite shared-edge proof used'}
            if not q['qualified']and u in(0.,1.)and 'buried_extent_m'in q and len(boundary):
                d=boundary[:,1]-boundary[:,0];f=np.clip(np.einsum('ij,ij->i',p-boundary[:,0],d)/np.einsum('ij,ij->i',d,d),0,1)
                distance=float(np.linalg.norm(p-boundary[:,0]-f[:,None]*d,axis=1).min())
                # Entering/leaving the actual open source boundary is a joint
                # endpoint, not a requirement to bury or expose beyond an
                # absent surface. Interior probes retain strict inequalities.
                extremum=min(abs(q['buried_extent_m']),abs(q['exposed_extent_m']))<=tolerance
                q.update(aggregate_contact_degree=degree,boundary_distance_m=distance)
                if degree==1 and distance<=tolerance and extremum and q['buried_extent_m']>=-tolerance and q['exposed_extent_m']>=-tolerance and max(q['buried_extent_m'],q['exposed_extent_m'])>tolerance:
                    q.update(qualified=True,finite_section_extremum_endpoint=True,
                        finite_shell_boundary_endpoint=distance<=tolerance,boundary_distance_m=distance,
                        endpoint_policy='Degree1 aggregate finite contact endpoint on actual standing shell boundary; interior/triangle-pair-only endpoints remain strict')
            rows.append({'source_facet':record['source_facet'],'contact_parameter':float(u),'point':p.tolist(),**q})
    prism=road_prism_conflicts(soil,road)
    return {'qualified':bool(rows)and all(r['qualified']for r in rows)and not prism,
        'function':'Finite standing source shell has buried lower portion and exposed upper portion at all contact endpoints and source-section breakpoints',
        'section_checks':rows,'road_prism_conflicts':prism,'source_edited':False,'closed_solid_claim':False,'native_acceptance':'Unknown'}


def build(output,resume_unconformed=None):
    output=Path(output)
    if output.exists():raise ValueError('Fresh joint construction output required')
    base=DATA/'p40r3/source_collision_owner01/geometry.npz';a=dict(np.load(base));v,t=a['vertices'],a['triangles']
    oldcontacts=load(DATA/'p40r3/source_collision_owner01/contacts.json')
    pending=load(DATA/'p40r5/infrastructure04/review.json')['selected_support_components'];components=load(DATA/'p40r4/infrastructure03/components.json')
    capids=collections.defaultdict(set)
    for row in pending:
        c=next(x for x in components if x['id']==row['id']);capids[c['consumer']].update(row['source_facets'])
    extra=load(DATA/'p40r5/infrastructure04/actual_requery_summary.json')['remaining_nonfoundation_nonforest']
    for r in extra:
        if r['source_near_horizontal']:capids[r['consumer']].add(r['source_facet'])
    cache=SourceCache()
    try:
        source=np.concatenate([cache.get(c)['triangles'][sorted(ids)]for c,ids in sorted(capids.items())])
        seeds=sorted({r['generated_face']for r in oldcontacts['pairs']if r['consumer']in capids and r['source_facet']in capids[r['consumer']]})
        protected=np.zeros(len(v),bool);protected[np.unique(t[~a['collision_enabled']])]=True
        road,roads=retained_road_index(cache)
        for i,values in enumerate(road.sample(v)):
            if any(abs(v[i,2]-z)<=1e-5 for _,z in values):protected[i]=True
        if resume_unconformed:
            prior=Path(resume_unconformed);raw=dict(np.load(prior/'unconformed_geometry.npz'));fitreport=load(prior/'fit.json')
            if not np.array_equal(raw['triangles'][:len(t)],t)or not np.array_equal(raw['collision_enabled'][:len(t)],a['collision_enabled']):
                raise ValueError('Saved fit does not preserve exact source-owner scene facets/flags')
            fit={'vertices':raw['vertices'][:len(v)].copy(),'report':fitreport}
            if not np.array_equal(fit['vertices'][:,:2],v[:,:2]):raise ValueError('Saved support fit changes generated XY')
        else:fit=reconstruct_support_patch(v,t,source,seeds,collision_enabled=a['collision_enabled'],protected_vertices=protected)
        output.mkdir(parents=True);save(output/'fit.json',fit['report'])
        if resume_unconformed:save(output/'saved_fit_inputs.json',{'inputs':{str(prior/name):sha(prior/name)for name in('unconformed_geometry.npz','fit.json')},
            'scope':'Reused exact generated fitted prefix only; finite ribbon construction and all actual requery repeat','tool_sha256':sha(Path(__file__))})
        if not fit['report']['candidate_passed']:return {'qualified':False,'stage':'finite support fit','output':str(output)}
        lowered={**a,'vertices':fit['vertices']}
        root=next(r for r in load(DATA/'p40r4/roots07/root_catalog.json')['regions']if r['consumer'].endswith(':141'))
        rootobj=cache.get(root['consumer']);node=rootobj['triangles'][collision_facet_ids(rootobj)]
        sourceground=np.load(DATA/'p40/context01/boundaries.npz')['source_triangles'];native=sourceground[root['source_soil_facet_ids']]
        # Full same-source branch supplies finite seam extent outside the node
        # footprint; qualification below still uses exactly the local root soil.
        support=np.concatenate([cache.get(r['source_consumer'])['triangles']for r in root['source_soil_ownership']])
        edges=np.sort(np.r_[t[:,[0,1]],t[:,[1,2]],t[:,[2,0]]],axis=1);unique,count=np.unique(edges,axis=0,return_counts=True)
        free={tuple(e)for e in unique[count==1]};rootedges={tuple(sorted(e))for f in t[root['generated_soil_facet_ids']]for e in zip(f,np.roll(f,-1))}
        eligible=[]
        changed=np.linalg.norm(lowered['vertices']-v,axis=1)>1e-10
        for e in sorted(free):
            if not changed[list(e)].any():continue
            old=v[list(e)]
            if np.any(old.max(0)<support.min((0,1))-1e-7)or np.any(old.min(0)>support.max((0,1))+1e-7):continue
            covered=interval_union([iv for q in support if(iv:=segment_triangle_interval(v[list(e)],q))])
            if covered==[[0.,1.]]:eligible.append(e)
        # Continue across generated neighbors to the actual zero-displacement
        # ends. Clipping to six historical root faces leaves unsupported tiny
        # end curtains despite a closed contour around the tree itself.
        reached=set(i for e in free&rootedges for i in e);selected=[];pending=eligible
        while pending:
            take=[e for e in pending if reached.intersection(e)]
            if not take:break
            selected.extend(take);reached.update(i for e in take for i in e)
            pending=[e for e in pending if e not in take]
        joined,ribbons=append_active_ribbons(lowered,selected,support,source_consumer='|'.join(r['source_consumer']for r in root['source_soil_ownership']),
            source_policy={'collision_enabled':True,'current_map_activation_reviewed':True},maximum_width_m=.002)
        new=np.array(ribbons['new_face_indices'],int);q=joined['vertices'][joined['triangles']]
        relevant=sorted(set(capids)|set(r['source_consumer']for r in root['source_soil_ownership']))
        first=query_patch(joined,new,cache,road,relevant_source_consumers=relevant);save(output/'unconformed_rim_contacts.json',first)
        np.savez_compressed(output/'unconformed_geometry.npz',**joined);save(output/'unconformed_rim.json',ribbons)
        planes=[cache.get(r['source_consumer'])['triangles'][r['source_face']]for r in first['critical_contacts']if r['kind']=='active_source']
        conformance={}
        if planes:joined,new=conform_rim_to_supports(joined,new,planes,remesh_evidence=conformance,anchor_count=len(a['vertices']))
        save(output/'conformance.json',conformance)
        q=joined['vertices'][joined['triangles']]
        np.savez_compressed(output/'geometry.npz',**joined);ribbons['final_new_face_indices']=new.tolist();save(output/'rim.json',ribbons)
        native_domains=shapely.union_all(shapely.polygons(node[:,:,:2]))
        ids=np.flatnonzero(shapely.intersects(shapely.polygons(q[:,:,:2]),native_domains)&joined['collision_enabled']);ordinary=np.setdiff1d(ids,new)
        access=shapely.union_all(shapely.polygons(road.tri[:,:,:2]))
        function=joined_root_function(node,native,q[ordinary],q[new],branch=root['source_branch'],access=access)
        save(output/'root_function.json',function)
        contacts=query_patch(joined,new,cache,road,relevant_source_consumers=relevant);save(output/'rim_contacts.json',contacts)
        current=inspect_contacts(joined['vertices'],joined['triangles'],[r['consumer']for r in oldcontacts['consumers']],cache,sourceground,collision_enabled=joined['collision_enabled'])
        save(output/'contacts.json',current)
        curtain=[];consumer='p24_akina_63fe8432fdcb646ef991';actual=cache.get(consumer)['triangles'];components=load(DATA/'p40r4/infrastructure03/components.json')
        unresolved=[r for r in current['pairs']if r['consumer']==consumer and r['generated_collision_enabled']and r['attribution']=='Unresolved new contact extent']
        for c in components:
            if c['consumer']!=consumer:continue
            pairs=[r for r in unresolved if r['source_facet']in c['source_facets']]
            if not pairs:continue
            soil=q[sorted({r['generated_face']for r in pairs})]
            proof=qualify_curtain(actual[c['source_facets']],pairs,soil,road);curtain.append({'component':c['id'],'pairs':len(pairs),**proof})
        save(output/'curtain_functions.json',curtain)
        result={'schema':'nsjt-p40r6-joint-construction/1','qualified':function['status'].startswith('Passed')and contacts['qualified_contacts'],
            'root_function':function['status'],'new_rim_faces':len(new),'actual_boundary_edges':[[int(i)for i in e]for e in selected],'source_cap_facets':{c:sorted(i)for c,i in capids.items()},
            'geometry_sha256':sha(output/'geometry.npz'),'input_sha256':sha(base),'source_changed':False,'native_ready':False,
            'curtain_pairs':sum(c['pairs']for c in curtain),'qualified_curtain_pairs':sum(c['pairs']for c in curtain if c['qualified']),
            'remaining_infrastructure_function':'Actual finite components separately recorded; no blanket source consumer exemption','tool_sha256':sha(Path(__file__))}
        save(output/'report.json',result);return result
    finally:cache.close()


if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--output',required=True);p.add_argument('--resume-unconformed');a=p.parse_args();print(json.dumps(build(a.output,a.resume_unconformed)))
