"""V2 regional construction from the frozen source world and geographic design.

Original stage resources never enter the mutable vertex pool. Historical
generated surfaces are reusable components/design guides, not immutable terrain
targets. The default builder creates new domains without inherited P4 facets.
Legacy reconstruction requires an explicit option. Every unresolved regional
interface blocks standalone packaging.
"""
from __future__ import annotations
import argparse,copy,hashlib,json
from pathlib import Path
import numpy as np
import shapely
from shapely.geometry import shape,Polygon
from p40_context import ROOT,DATA,BASE,BASE_SHA,CANDIDATE,load,save,sha
from p40_interfaces import CommonBoundaryGraph
from p40_surfaces import SurfaceRegistry
from p40r2_scenery import SourceCache
from p40r6_composition import compose_generated

FIELDS=('owners','roles','parent_triangle','collision_enabled')


def normalize_descendant(ancestor,current,descendant):
    """Apply an explicit common-ancestor patch, never alias numeric tail IDs.

    Current and descendant may each append unrelated vertices at the same
    integer offsets. Only the proven ancestral prefix is shared. Independent
    current patches survive unless the descendant explicitly replaces their
    ancestral region, which requires separate coupled reconstruction.
    """
    av=np.asarray(ancestor['vertices']);at=np.asarray(ancestor['triangles']);n=len(av)
    cv=np.asarray(current['vertices']);ct=np.asarray(current['triangles'])
    dv=np.asarray(descendant['vertices']);dt=np.asarray(descendant['triangles'])
    if len(cv)<n or len(dv)<n or not np.isfinite(dv).all():raise ValueError('Finite proven common ancestor prefix required')
    original={tuple(map(int,f)):i for i,f in enumerate(at)}
    if len(original)!=len(at):raise ValueError('Ambiguous ancestral face lineage')
    kept={tuple(map(int,f))for f in dt if max(f)<n and tuple(map(int,f))in original}
    removed=set(original)-kept
    added=np.array([i for i,f in enumerate(dt)if tuple(map(int,f))not in kept],int)
    # A descendant cannot silently change inherited facet semantics.
    for i,f in enumerate(dt):
        key=tuple(map(int,f))
        if key in kept:
            for field in FIELDS:
                if field in ancestor and descendant[field][i]!=ancestor[field][original[key]]:
                    raise ValueError('Descendant changes inherited '+field)
    edited=np.any(dv[:n]!=av,axis=1);already=np.any(cv[:n]!=av,axis=1)
    if np.any(edited&already&np.any(cv[:n]!=dv[:n],axis=1)):
        raise ValueError('Conflicting generated common-ancestor controls')
    private_faces=ct[np.array([tuple(map(int,f))not in original for f in ct])]
    shared_private=np.unique(private_faces);shared_private=shared_private[shared_private<n]
    deforms_current=np.any(dv[:n]!=cv[:n],axis=1)&edited
    if len(shared_private)and deforms_current[shared_private].any():
        raise ValueError('Descendant edit deforms a prior private facet; explicit coupled reconstruction required')
    # Reject a second replacement of the same ancestral face identities.
    # Intersections between unrelated new faces still require the separate
    # finite geometry/clearance gate; this lineage check does not prove that.
    current_keys={tuple(map(int,f))for f in ct}
    missing=removed-current_keys
    if missing:raise ValueError('Descendant replaces already-reconstructed ancestral faces; coupled lineage disposition required')
    vertices=cv.copy();vertices[:n][edited]=dv[:n][edited]
    mapping=np.r_[np.arange(n),np.arange(len(cv),len(cv)+len(dv)-n)]
    vertices=np.r_[vertices,dv[n:]]
    keep=np.array([tuple(map(int,f))not in removed for f in ct])
    result={'vertices':vertices,'triangles':np.r_[ct[keep],mapping[dt[added]]]}
    for field in FIELDS:result[field]=np.r_[current[field][keep],descendant[field][added]]
    report={'schema':'nsjt-generated-ancestor-patch/2','ancestral_vertices':n,
        'current_private_vertices':len(cv)-n,'descendant_private_vertices':len(dv)-n,
        'removed_ancestral_faces':len(removed),'added_faces':len(added),
        'numeric_tail_aliases_prevented':min(len(cv),len(dv))-n,
        'source_geometry_edited':False}
    return result,report


class RetainedSources:
    """Reuse hash-pinned finite geometry; old filename roles grant no authority."""
    def __init__(self,cache):
        self.cache=cache;self.archive=cache.archive;self.scene=cache.scene
        context=load(DATA/'p40/context01/context.json')
        path=DATA/'p40/context01/boundaries.npz'
        if sha(path)!=context['artifact_hashes']['boundaries.npz']:raise ValueError('Retained finite source geometry changed')
        ledger_path=DATA/'p40/context01/source_boundary_ledger.json'
        if sha(ledger_path)!=context['artifact_hashes']['source_boundary_ledger.json']:raise ValueError('Retained geometry ledger changed')
        self.q=np.load(path)['source_triangles'];self.ranges={};start=0
        for row in load(ledger_path):
            count=row.get('triangles',0)
            if not count:continue
            consumer=row['id'];record=self.scene[consumer]['record']
            if record['shapeName'].lstrip('/')!=row['canonical_member']:
                raise ValueError('Retained source shape identity differs')
            self.ranges[consumer]=(start,start+count);start+=count
        if start!=len(self.q):raise ValueError('Retained source triangle coverage differs')

    def get(self,consumer):
        if consumer not in self.ranges:return self.cache.get(consumer)
        a,b=self.ranges[consumer];source=self.scene[consumer]
        return {'triangles':self.q[a:b],'record':source['record'],
                'shape':source['record']['shapeName'],'provenance':source.get('provenance')}


def regional_registry():
    from p40_fixture_inputs import source_registry
    config=load(ROOT/'configs/p40_v2_regressions.json')
    # The reviewed role declarations are reused; the complete retained source
    # table extends clearance coverage without reclassifying unknown geometry.
    reviewed,roles,_=source_registry(config)
    cache=SourceCache()
    try:
        saved=RetainedSources(cache)
        consumers=sorted(set(saved.ranges)|{r['consumer']for r in roles})
        registry=SurfaceRegistry.from_source_cache(saved,roles,consumers=consumers)
        for patch in reviewed.surfaces.values():
            if patch.geometry_scope!='frozen_generated_road_top':continue
            row=patch.contract()
            registry.register(patch.consumer,patch.triangles,branch_id=patch.branch_id,role='road',
                facet_ids=patch.facet_ids,record={'collisionType':'Visible Mesh Final','isRenderEnabled':True},
                evidence=row['function_evidence'],provenance=row['provenance'],geometry_scope=patch.geometry_scope)
        return registry
    finally:cache.close()


def graph_from_boundary_rows(rows,domains,registry_hash):
    """Build common XYZ identities from explicitly finite noded interfaces.

    Rows with multiple heights stay unresolved. No nearest/highest source is
    chosen and no inactive reference may supply a physical boundary control.
    """
    graph=CommonBoundaryGraph(registry_hash);unresolved=[];accepted=[]
    for component,poly in enumerate(domains):
        selected=[r for r in rows if r['component']==component];rings=[];bad=[]
        for ring_id in range(1+len(poly.interiors)):
            ring=[r for r in selected if r['ring']==ring_id];ids=[]
            for ordinal,row in enumerate(ring):
                branches=row['branches']
                if len(branches)!=1:
                    bad.append({'component':component,'ring':ring_id,'edge':ordinal,
                        'xy_m':row['xy_m'],'finite_height_branches':len(branches),
                        'consequence':'Missing support'if not branches else'Distinct physical height branches require explicit finite 3D construction'})
                    continue
                control=branches[0];z=control['height_endpoints_m'];xy=row['xy_m']
                points=np.c_[xy,z]
                keys=[]
                for p in points:
                    key='regional/common-xyz/'+'/'.join(float(x).hex()for x in p)
                    keys.append(key)
                ids.append((keys,points,control))
            if bad:continue
            if not ids:bad.append({'component':component,'ring':ring_id,'consequence':'No finite closed interface'});continue
            for i,(keys,points,control)in enumerate(ids):
                following=ids[(i+1)%len(ids)]
                if keys[1]!=following[0][0]:
                    # These are the TWO endpoints of an already declared
                    # topological join, not a proximity-search/welding pool.
                    # Reconcile only floating evaluation roundoff to its next
                    # common authority before either domain is triangulated.
                    error=float(np.linalg.norm(points[1]-following[1][0]))
                    budget=128*np.finfo(float).eps*max(1.,float(np.max(abs(np.r_[points,following[1]]))))
                    if error<=budget:
                        keys[1]=following[0][0];points[1]=following[1][0]
                    else:bad.append({'component':component,'ring':ring_id,'edge':i,
                        'gap_m':error,'roundoff_bound_m':budget,
                        'consequence':'Finite interface endpoints require coupled 3D reconstruction'})
            rings.append(ids)
        if bad:
            unresolved.extend(bad);continue
        branch='regional/soil/'+str(component);references=[]
        for ring_id,ring in enumerate(rings):
            loop=[]
            for ordinal,(keys,points,control)in enumerate(ring):
                for key,p in zip(keys,points):graph.add_vertex(key,p,protected=True,
                    source={'kind':'finite_common_interface','semantic_registry':registry_hash})
                identity='regional/'+str(component)+'/ring/'+str(ring_id)+'/edge/'+str(ordinal)
                graph.add_interface(identity,keys,branches=[branch],source=control)
                loop.append((identity,True))
            references.append(loop)
        graph.add_domain('regional/'+str(component),branch,references)
        accepted.append({'component':component,'branch_id':branch,'area_m2':float(poly.area)})
    return graph,{'accepted_domains':accepted,'unresolved_interfaces':unresolved,
                  'projection_is_ownership':False,'inactive_source_used_as_height_authority':False}


def regional_graph(geometry,registry,demand,scope):
    """Finite-interface production path over the actual assembled geometry.

    Demand polygons are authored construction scopes, not projected ownership
    deductions. Source support is queried only from reviewed active surfaces;
    generated neighbors are finite common boundaries of the inherited mesh.
    """
    from p40r7_domains import boundary_contract,polygonal
    v,t=geometry['vertices'],geometry['triangles'];roles=geometry['roles']
    q=v[t];normal=np.cross(q[:,1]-q[:,0],q[:,2]-q[:,0])
    # Non-soil finite banks/collars are represented separately in the hybrid
    # component graph, not flattened into this ordinary scalar branch.
    ids=np.flatnonzero((roles==0)&(normal[:,2]>0)&geometry['collision_enabled'])
    layers=[('actual_generated_soil_interface',q[ids],[int(i)for i in ids],True)]
    for patch in registry.surfaces.values():
        if patch.physical_support and patch.role in ('ground','road'):
            layers.append(('reviewed_finite_source:'+patch.surface_id,patch.triangles,
                           list(patch.facet_ids),True))
    domains=polygonal(demand)
    rows=boundary_contract(demand,layers,scope)
    graph,report=graph_from_boundary_rows(rows,domains,registry.contract()['contract_sha256'])
    report.update(demand_area_m2=float(demand.area),noded_finite_interfaces=len(rows),
                  authored_domains=len(domains),required_soil_ownership='Not inferred from demand footprint')
    return graph,report,rows


def design_domain_graph(rows,domains,registry_hash):
    """Release legacy exclusion outlines that have NO physical authority.

    A new declared generated branch continues the existing generated soil.
    Different source heights remain obstacle/3D-interface constraints, not
    competing XY owners. Unsupported outline portions use an explicit soft
    boundary guide. Their physical/visual integration is still a mandatory
    downstream gate, never inferred from this graph's closed cycles.
    """
    from scipy.interpolate import LinearNDInterpolator
    from scipy.spatial import cKDTree
    graph=CommonBoundaryGraph(registry_hash);report={'domains':[],'unresolved_interfaces':[],
        'policy':'Only reviewed immutable source interfaces are hard; generated interfaces require coupled replacement',
        'historical_mask_is_physical_authority':False}
    for component,poly in enumerate(domains):
        selected=[copy.deepcopy(r)for r in rows if r['component']==component]
        known=[];hard_known={};conflicts=[]
        for row in selected:
            generated=[b for b in row['branches']if any(s['kind']=='actual_generated_soil_interface'for s in b['supports'])]
            immutable=[b for b in row['branches']if any(s['kind'].startswith('reviewed_finite_source:')and s.get('hard',True)for s in b['supports'])]
            if len(immutable)>1:
                conflicts.append({'component':component,'consequence':'Distinct immutable finite XYZ branches require a finite 3D interface',
                                  'xy_m':row['xy_m'],'branches':immutable})
            chosen=immutable[0]if len(immutable)==1 else None
            row['immutable']=chosen is not None
            if chosen is None and generated:
                # This is an explicitly mutable DESIGN target, not a highest-
                # hit support query or an assertion of physical ownership.
                chosen={'height_endpoints_m':np.mean([b['height_endpoints_m']for b in generated],axis=0).tolist(),
                        'supports':[s for b in generated for s in b['supports']],
                        'use':'Mutable historical design samples; all incident neighbors must be replaced'}
            row['chosen']=chosen
            if chosen:
                points=np.c_[row['xy_m'],chosen['height_endpoints_m']]
                known.extend(points.tolist())
                if row['immutable']:
                    for p in points:hard_known.setdefault(tuple(p[:2]),[]).append(float(p[2]))
        if conflicts:report['unresolved_interfaces'].extend(conflicts);continue
        if len(known)<3:
            report['unresolved_interfaces'].append({'component':component,'consequence':'Insufficient finite neighboring soil to define a generated boundary design guide'})
            continue
        points=np.asarray(known);xy,inverse=np.unique(points[:,:2],axis=0,return_inverse=True)
        heights=[];ambiguous=False
        for i in range(len(xy)):
            z=np.array(hard_known.get(tuple(xy[i]),points[inverse==i,2]))
            if tuple(xy[i])in hard_known and np.ptp(z)>1e-7:ambiguous=True
            heights.append(float(np.mean(z)))
        if ambiguous:
            report['unresolved_interfaces'].append({'component':component,'consequence':'Known common boundary has distinct finite XYZ branches; local 3D interface construction required'})
            continue
        try:interpolate=LinearNDInterpolator(xy,heights)
        except Exception as error:
            report['unresolved_interfaces'].append({'component':component,'consequence':'No finite 2D generated design chart','detail':type(error).__name__});continue
        tree=cKDTree(xy)
        def guide(p):
            z=np.asarray(interpolate(np.asarray(p)))
            missing=~np.isfinite(z)
            if missing.any():z[missing]=np.asarray(heights)[tree.query(np.asarray(p)[missing])[1]]
            return z
        rings=[];bad=[];free_edges=0
        for ring_id in range(1+len(poly.interiors)):
            edge_rows=[r for r in selected if r['ring']==ring_id];edges=[]
            for row in edge_rows:
                hard=row['immutable']
                z=row['chosen']['height_endpoints_m']if row['chosen']is not None else guide(row['xy_m'])
                edges.append({'p':np.c_[row['xy_m'],z],'hard':hard,'source':row['chosen']})
                if not hard:free_edges+=1
            if not edges:bad.append({'component':component,'ring':ring_id,'consequence':'Empty design boundary'});continue
            # Add explicit generated connectors for omitted zero-authority
            # pieces; do not extend a source-support claim across them.
            joined=[]
            for i,edge in enumerate(edges):
                joined.append(edge);following=edges[(i+1)%len(edges)]
                scale=128*np.finfo(float).eps*max(1.,float(np.max(abs(np.r_[edge['p'],following['p']]))))
                xy_gap=float(np.linalg.norm(edge['p'][1,:2]-following['p'][0,:2]))
                if xy_gap>scale:
                    joined.append({'p':np.array([edge['p'][1],following['p'][0]]),'hard':False,'source':None});free_edges+=1
                elif edge['hard']and following['hard']and np.linalg.norm(edge['p'][1]-following['p'][0])>scale:
                    bad.append({'component':component,'ring':ring_id,'consequence':'Two hard interfaces require a finite 3D joining surface',
                                'first_xyz':edge['p'][1].tolist(),'second_xyz':following['p'][0].tolist()})
                else:
                    common=edge['p'][1]if edge['hard']else following['p'][0]
                    edge['p'][1]=common;following['p'][0]=common
            nodes=[]
            for i,edge in enumerate(joined):
                previous=joined[i-1]
                common=edge['p'][0];hard=edge['hard']or previous['hard']
                nodes.append((common.copy(),hard))
            rings.append((joined,nodes))
        if bad:report['unresolved_interfaces'].extend(bad);continue
        branch='regional/design-soil/'+str(component);references=[]
        for ring_id,(edges,nodes)in enumerate(rings):
            keys=[]
            for ordinal,(p,hard)in enumerate(nodes):
                key=f'regional/{component}/ring/{ring_id}/vertex/{ordinal}'
                graph.add_vertex(key,p,protected=hard,fixed_height=hard,
                    source={'kind':'finite_common_interface'if hard else'generated_soft_design_frontier'})
                keys.append(key)
            references.append([])
            for ordinal,edge in enumerate(edges):
                identity=f'regional/{component}/ring/{ring_id}/edge/{ordinal}'
                graph.add_interface(identity,[keys[ordinal],keys[(ordinal+1)%len(keys)]],branches=[branch],source={
                    'physical_interface':edge['hard'],'finite_provenance':edge['source'],
                    'free_generated_design':not edge['hard']})
                references[-1].append((identity,True))
        graph.add_domain('regional/design/'+str(component),branch,references)
        report['domains'].append({'component':component,'branch_id':branch,'area_m2':float(poly.area),
            'free_design_edges':free_edges,'soft_guide':'Interpolated finite neighboring generated controls; nearest design extension outside their hull, NOT soil/support sampling',
            'physical_integration_qualified':False,
            'generated_neighbor_faces_requiring_reconstruction':sorted({int(s['identity'])for r in selected for b in r['branches']for s in b['supports']if s['kind']=='actual_generated_soil_interface'})})
    return graph,report


def bind_component_edges(ordinary,components):
    """Historical evidence matcher; NOT a terrain construction operation.

    Retained for reproducible old receipts only. The production reconstruction
    uses ``reconcile_declared_interfaces`` to build common subdivisions and
    retriangulate both generated sides; it never relies on this matcher.
    """
    graph=ordinary.editable_successor();candidates={};bindings={};matched=[];subdivision=[]
    def key(points):return tuple(sorted(tuple(map(float,p))for p in points))
    for component in components:
        for a,b in component.boundary_edges:
            endpoints=component.vertices[[a,b]]
            row={tuple(map(float,p)):component.vertex_ids[i]for p,i in zip(endpoints,[a,b])}
            candidates.setdefault(key(endpoints),[]).append(row)
    for identity,interface in graph.interfaces.items():
        ids=interface['vertex_ids']
        if len(ids)!=2:continue
        points=np.array([graph.vertices[i]['xyz']for i in ids]);rows=candidates.get(key(points),[])
        choices={tuple(row[tuple(map(float,p))]for p in points)for row in rows}
        if len(choices)>1:raise ValueError('Ambiguous finite component identities at a common edge')
        if not choices:continue
        targets=next(iter(choices))
        if any(0.<station<1. for station in interface['requested_stations']):
            # Endpoint coincidence does not construct the component's missing
            # shared subdivision. Keep this chain unbound until both meshes
            # use the same explicitly noded finite edge.
            subdivision.append(identity)
            continue
        for old,new in zip(ids,targets):
            if old in bindings and bindings[old]!=new:raise ValueError('Inconsistent explicit common edge identity')
            bindings[old]=new
        matched.append(identity)
    vertices={}
    for old,row in graph.vertices.items():
        new=bindings.get(old,old);value=copy.deepcopy(row);value['id']=new
        if old in bindings:value['fixed_height']=True
        if new in vertices:
            prior=vertices[new]
            if prior['xyz']!=value['xyz']:raise ValueError('Common edge identity changes actual XYZ')
            prior['protected']|=value['protected'];prior['fixed_height']|=value['fixed_height']
        else:vertices[new]=value
    graph.vertices=vertices
    for row in graph.interfaces.values():row['vertex_ids']=[bindings.get(i,i)for i in row['vertex_ids']]
    return graph,{'schema':'nsjt-finite-common-edge-binding/2','matched_interfaces':matched,
        'interfaces_requiring_common_subdivision':subdivision,
        'vertex_bindings':bindings,'coordinates_moved':0,'point_only_coincidences_used':False,
        'unmatched_edges_require_explicit_generated_frontier_reconstruction':True}


def boundary_feasibility(graph):
    """Finite chart/fixed-facet feasibility before any numerical optimization."""
    document=graph.seal();nodes={v['id']:v for v in document['vertices']};witnesses=[];expand=set()
    for domain in document['domains']:
        rings=domain['vertex_rings'];lookup={};xy_map={}
        for key in {key for ring in rings for key in ring[:-1]}:
            xy=tuple(nodes[key]['xyz'][:2])
            if xy in xy_map and xy_map[xy]!=key:
                pair=[nodes[key],nodes[xy_map[xy]]]
                neighbors={int(i)for node in pair for i in node['source'].get('remaining_neighbor_faces',[])}
                expand.update(neighbors)
                witnesses.append({'kind':'distinct_boundary_xyz_in_one_scalar_chart','vertex_ids':[n['id']for n in pair],'mutable_neighbor_faces':sorted(neighbors)})
            xy_map[xy]=key;lookup[key]=nodes[key]
        origin=np.min(np.array(list(xy_map)),axis=0)
        polygon=Polygon([np.array(nodes[k]['xyz'][:2])-origin for k in rings[0]],
                        [[np.array(nodes[k]['xyz'][:2])-origin for k in ring]for ring in rings[1:]])
        if not polygon.is_valid or polygon.area<=0:
            witnesses.append({'kind':'noninjective_scalar_boundary','domain':domain['id']});continue
        local={tuple(np.array(xy)-origin):key for xy,key in xy_map.items()}
        for triangle in shapely.get_parts(shapely.constrained_delaunay_triangles(polygon)):
            ids=[local[tuple(p)]for p in np.array(triangle.exterior.coords)[:3]]
            if not all(nodes[key]['fixed_height']for key in ids):continue
            xyz=np.array([nodes[key]['xyz']for key in ids]);n=np.cross(xyz[1]-xyz[0],xyz[2]-xyz[0])
            if abs(n[2])*domain['maximum_grade']+1e-8*np.linalg.norm(n)>=np.linalg.norm(n[:2]):continue
            neighbors={int(i)for key in ids for i in nodes[key]['source'].get('remaining_neighbor_faces',[])}
            expand.update(neighbors)
            witnesses.append({'kind':'fixed_facet_grade','vertex_ids':ids,'xyz_m':xyz.tolist(),
                'maximum_grade':domain['maximum_grade'],'mutable_neighbor_faces':sorted(neighbors),
                'immutable_only':all(nodes[key]['protected']for key in ids),
                'contains_derived_contact_samples':any(nodes[key]['fixed_height']and not nodes[key]['protected']for key in ids)})
    return {'passed':not witnesses,'witnesses':witnesses,'absorb_generated_faces':sorted(expand),'optimizer_started':False}


def common_source_contact(first,second,*,contact_bound_m=1e-7):
    """One derived junction sample, not a weld of original source vertices.

    Adjacent, explicitly declared interfaces must already share exact XY and
    at least one source branch. Their independent finite height evaluations
    may differ within the EXISTING contact qualification bound. Choose one
    reproducible evaluation and record both residuals; source payloads never
    move. Separate sheets and larger discontinuities are not reconciled here.
    """
    if not np.isfinite(contact_bound_m)or contact_bound_m<=0:raise ValueError('Finite positive existing contact bound required')
    a,b=first['points'][1],second['points'][0]
    if not np.array_equal(a[:2],b[:2]):return None
    supports=[row.get('contact_source_supports',[])for row in(first,second)]
    branches=[{s['identity'].get('branch_id')for s in side
        if isinstance(s.get('identity'),dict)and s['identity'].get('branch_id')}for side in supports]
    shared=branches[0]&branches[1]
    if not shared or abs(a[2]-b[2])>contact_bound_m:return None
    original=[]
    for side,endpoint in zip(supports,(1,0)):
        for support in side:
            provenance=support.get('endpoint_provenance',[])
            if len(provenance)==2 and provenance[endpoint].get('kind')=='exact_source_vertex':
                original.append(np.asarray(provenance[endpoint]['source_xyz_m'],float))
    if original and any(not np.array_equal(p,original[0])for p in original[1:]):return None
    # Definition provenance gives a deterministic authority, independently of
    # traversal direction. This selects no highest-hit surface.
    signatures=[min(json.dumps(s['identity'],sort_keys=True)for s in side
        if isinstance(s.get('identity'),dict)and s['identity'].get('branch_id')in shared)for side in supports]
    chosen=a if(signatures[0],float(a[2]).hex())<=(signatures[1],float(b[2]).hex())else b
    common=original[0].copy()if original else chosen.copy()
    if not np.array_equal(common[:2],a[:2])or max(abs(common[2]-a[2]),abs(common[2]-b[2]))>contact_bound_m:return None
    return common,{'kind':'shared_generated_finite_contact_sample','shared_source_branches':sorted(shared),
        'source_payloads_moved':False,'original_vertex_identities_merged':False,'exact_source_vertex_retained':bool(original),
        'contact_bound_m':contact_bound_m,'maximum_contact_residual_m':float(max(abs(common[2]-a[2]),abs(common[2]-b[2]))),
        'evaluated_heights_m':[float(a[2]),float(b[2])]}


def reconcile_generated_domain_rings(prepared):
    """Qualify all rings jointly after generated-only boundary redesign.

    A historical free void entirely outside the NEW generated shell no longer
    describes a hole in this domain. Retire that design record explicitly;
    never retire a source contact, retained-neighbor seam or protected anchor.
    Partial intersections still require a common arrangement, not a hole drop.
    No metric area threshold or source projection ownership is used.
    """
    shells={component:Polygon([row['points'][0,:2]for row in chain])
        for(component,ring),chain in prepared if ring==0}
    kept=[];retired=[];blocked=[]
    for(component,ring),chain in prepared:
        if ring==0:kept.append(((component,ring),chain));continue
        hole=Polygon([row['points'][0,:2]for row in chain]);shell=shells[component]
        if shell.covers(hole):kept.append(((component,ring),chain));continue
        free=all(not row['immutable']and not row['neighbor_faces']and not row.get('protected_interface')and not row.get('retain_sampling')for row in chain)
        for row in chain:
            for support in row.get('contact_source_supports',[]):
                if any(p.get('kind')=='exact_source_vertex'for p in support.get('endpoint_provenance',[])):free=False
        if free and hole.intersection(shell).area==0:
            retired.append({'component':component,'ring':ring,'historical_generated_hole_area_m2':float(hole.area),
                'reason':'Free historical void lies entirely outside redesigned generated shell',
                'source_or_required_interface_removed':False,'original_generated_points_m':[row['points'][0].tolist()for row in chain]})
        else:
            blocked.append({'kind':'generated_rings_require_joint_arrangement','component':component,'ring':ring,
                'free_generated_design':free,'intersection_area_m2':float(hole.intersection(shell).area)})
    return kept,{'retired_free_generated_voids':retired,'unresolved_joint_interfaces':blocked}


def mutable_reconstruction_plan(geometry,demand,registry,*,ordinary_face_ids=None,ordinary_branch_id=None,
                                initial_faces=(),maximum_faces=600000,maximum_passes=64,progress=None,
                                scope_policy='affected_connected',design_reference=None,boundary_evidence=None,interface_evidence=None):
    """Find a complete replacement cavity BEFORE constructing either side.

    All input facets are historical *generated* terrain. XY queries nominate
    affected construction scope, never source-soil ownership. A generated
    exterior seam is retained only while feasible; incompatible neighbors are
    absorbed into the same replacement domain. Only reviewed source/road XYZ
    has immutable authority. No input vertices or retained faces are moved.
    """
    from p40r7_domains import boundary_contract,polygonal,coalesce_generated_boundary
    v=np.asarray(geometry['vertices']);t=np.asarray(geometry['triangles']);q=v[t]
    if ordinary_face_ids is None or not ordinary_branch_id:
        raise ValueError('Explicit branch-qualified ordinary facet dispositions required')
    eligible=np.asarray(ordinary_face_ids)
    if eligible.ndim!=1 or not np.issubdtype(eligible.dtype,np.integer)or len(set(eligible.tolist()))!=len(eligible)or np.any(eligible<0)or np.any(eligible>=len(t)):
        raise ValueError('Unique finite ordinary face identities required')
    eligible_set=set(map(int,eligible))
    if not set(map(int,initial_faces))<=eligible_set:raise ValueError('Seed crosses declared ordinary branch or finite 3D disposition')
    normals=np.cross(q[eligible,1]-q[eligible,0],q[eligible,2]-q[eligible,0])
    if np.any(normals[:,2]<=0):raise ValueError('Finite 3D/downward facets require their separate construction disposition')
    if 'roles'in geometry and np.any(np.asarray(geometry['roles'])[eligible]!=0):
        raise ValueError('Non-ordinary typed faces require a finite 3D reconstruction contract')
    if 'collision_enabled'in geometry and not np.asarray(geometry['collision_enabled'])[eligible].all():
        raise ValueError('Delegated/visual-only faces cannot be reinterpreted as physical ordinary soil')
    if 'branch_ids'in geometry and np.any(np.asarray(geometry['branch_ids'])[eligible]!=ordinary_branch_id):
        raise ValueError('Ordinary facet selection crosses declared physical height branches')
    polygons=shapely.polygons(q[:,:,:2]);tree=shapely.STRtree(polygons[eligible])
    selected=set(map(int,initial_faces))|set(map(int,eligible[tree.query(demand,predicate='intersects')]))
    if not selected or min(selected)<0 or max(selected)>=len(t):raise ValueError('Explicit finite mutable reconstruction scope required')
    connected=[]
    if scope_policy=='affected_connected':
        from p40r3_branches import edge_components
        labels=edge_components(q[eligible]);face_to_local={int(face):i for i,face in enumerate(eligible)}
        required=np.unique(labels[[face_to_local[i]for i in selected]])
        selected=set(map(int,eligible[np.isin(labels,required)]))
        connected=[{'component':int(label),'removed_faces':int(sum(labels==label))}for label in required]
    elif scope_policy!='bounded_cavity':raise ValueError('Explicit connected or bounded-cavity reconstruction policy required')
    source_triangles=[];source_ids=[]
    for patch in registry.surfaces.values():
        if patch.physical_support and patch.role in ('ground','road'):
            source_triangles.append(patch.triangles)
            source_ids.extend({'surface_id':patch.surface_id,'facet_id':int(i),'branch_id':patch.branch_id}for i in patch.facet_ids)
    # One spatial index, with typed identities preserved, avoids querying every
    # source consumer separately for each boundary segment.
    source_layers=[('reviewed_finite_source:registry',np.concatenate(source_triangles),source_ids,True)]if source_triangles else[]
    history=[];accepted=None;graph=None;final_rows=[]
    for iteration in range(maximum_passes):
        if progress:progress({'pass':iteration,'selected_faces':len(selected),'solver_started':False})
        if len(selected)>maximum_faces:
            return None,{'construction_qualified':False,'failed_invariant':'Complete generated cavity exceeds declared bounded solve scope',
                'selected_faces':len(selected),'history':history,'immutable_geometry_changed':False}
        selected_array=np.array(sorted(selected),int)
        # The projection defines an authored NEW generated domain only. The
        # finite remaining branches below must still agree at its XYZ frontier.
        positive=[polygons[i]for i in selected_array if polygons[i].is_valid and polygons[i].area>0]
        region=shapely.union_all([demand,*positive])
        remaining=np.setdiff1d(eligible,selected_array)
        layers=[('mutable_generated_exterior_seam',q[remaining],remaining.tolist(),False),
                ('mutable_generated_replaced_reference',q[selected_array],selected_array.tolist(),False),*source_layers]
        rows=boundary_contract(region,layers,region,topology_complete=True)
        if boundary_evidence:boundary_evidence(rows)
        graph=CommonBoundaryGraph(registry.contract()['contract_sha256']);expansion=set();blocked=[];rings={}
        for row in rows:
            generated=[b for b in row['branches']if any(s['kind']=='mutable_generated_exterior_seam'for s in b['supports'])]
            source_sheets=[b for b in row['branches']if any(s['kind'].startswith('reviewed_finite_source:')for s in b['supports'])]
            old_design=[b for b in row['branches']if any(s['kind']=='mutable_generated_replaced_reference'for s in b['supports'])]
            # Original geometry is immutable, but an XY projection onto it is
            # NOT a required soil contact. Pair only the actual finite XYZ
            # seam already incident to the declared generated height branch.
            original=[b for b in source_sheets if any(np.max(abs(np.array(g['height_endpoints_m'])-b['height_endpoints_m']))<=1e-7 for g in generated+old_design)]
            row['unpaired_source_clearance_sheets']=[b for b in source_sheets if b not in original]
            neighbor_ids={int(s['identity'])for b in generated for s in b['supports']if s['kind']=='mutable_generated_exterior_seam'}
            row['neighbor_faces']=sorted(neighbor_ids)
            if len(generated)>1:
                expansion.update(neighbor_ids);continue
            if len(original)>1:
                blocked.append({'kind':'immutable_multiple_height_branches','xy_m':row['xy_m'],'branches':original});continue
            chosen=original[0]if original else generated[0]if generated else None
            row['contact_source_supports']=[s for s in(chosen or{}).get('supports',[])
                if s['kind'].startswith('reviewed_finite_source:')]
            if chosen is None:
                # This is a free authored perimeter, not physical support.
                # Use finite historical samples only as a soft design guide.
                row['points']=None;row['immutable']=False
            else:
                points=np.c_[row['xy_m'],chosen['height_endpoints_m']]
                row['points']=points;row['immutable']=bool(original)
                horizontal=float(np.linalg.norm(points[1,:2]-points[0,:2]));rise=abs(float(points[1,2]-points[0,2]))
                if rise>horizontal*(1.+1e-7):
                    if neighbor_ids:expansion.update(neighbor_ids)
                    else:blocked.append({'kind':'immutable_interface_requires_finite_3d_bank','xyz_m':points.tolist()})
            rings.setdefault((row['component'],row['ring']),[]).append(row)
        if expansion:
            history.append({'pass':iteration,'selected_faces':len(selected),'absorbed_incompatible_neighbors':sorted(expansion),'solver_started':False})
            selected.update(expansion);continue
        if blocked:
            return None,{'construction_qualified':False,'failed_invariant':'Immutable finite interfaces require explicit 3D construction',
                'witnesses':blocked,'selected_faces':len(selected),'history':history,'immutable_geometry_changed':False}
        if design_reference is None:
            known=np.r_[v[np.unique(t[selected_array])],np.array([p for r in rows if r.get('points')is not None for p in r['points']]).reshape(-1,3)]
            # Explicit generated DESIGN averaging, never physical sampling.
            xy,inverse=np.unique(known[:,:2],axis=0,return_inverse=True)
            known=np.c_[xy,np.bincount(inverse,weights=known[:,2])/np.bincount(inverse)]
            if len(known)<3:raise ValueError('Finite design reference required for a generated perimeter')
            from p40_fixture_inputs import SoftDesignReference
            guide=SoftDesignReference(known,'reconstruction/design')
        else:guide=design_reference
        prepared=[]
        for key,chain in rings.items():
            for row in chain:
                if row['points']is None:
                    xy=np.array(row['xy_m']);row['points']=np.c_[xy,guide('reconstruction/design',np.c_[xy,np.zeros(2)])]
            # Reconcile a declared cyclic join, never an XY search/weld. A
            # retained generated mismatch causes face absorption, not snapping.
            for i,row in enumerate(chain):
                nxt=chain[(i+1)%len(chain)];a,b=row['points'][1],nxt['points'][0]
                roundoff=128*np.finfo(float).eps*max(1.,float(np.max(abs(np.r_[a,b]))))
                if np.linalg.norm(a-b)>roundoff:
                    ids=set(row['neighbor_faces'])|set(nxt['neighbor_faces'])
                    if ids:expansion.update(ids)
                    elif row['immutable']and nxt['immutable']:
                        contact=common_source_contact(row,nxt)
                        if contact is not None:
                            common,proof=contact;row['points'][1]=common;nxt['points'][0]=common
                            nxt['common_contact_proof']=proof
                        else:blocked.append({'kind':'immutable_xyz_join_requires_finite_3d','first':a.tolist(),'second':b.tolist(),
                            'first_source_supports':row['contact_source_supports'],'second_source_supports':nxt['contact_source_supports']})
                    else:
                        # A completely free generated frontier can adapt to its
                        # one adjacent immutable anchor without modifying it.
                        common=a if row['immutable']else b
                        row['points'][1]=common;nxt['points'][0]=common
                else:
                    row['points'][1]=b
            prepared.append((key,chain))
        if expansion:
            history.append({'pass':iteration,'selected_faces':len(selected),'absorbed_incompatible_neighbors':sorted(expansion),'reason':'XYZ frontier join','solver_started':False})
            selected.update(expansion);continue
        if blocked:
            return None,{'construction_qualified':False,'failed_invariant':'Immutable 3D interface join needs finite bank construction','witnesses':blocked,'history':history}
        simplified=[];simplification=[]
        for (component,ring_id),chain in prepared:
            chain,coalescing=coalesce_generated_boundary(chain,source_contact_bound_m=1e-7,
                maximum_generated_boundary_deviation_m=.01)
            simplification.append(dict(component=component,ring=ring_id,**coalescing))
            simplified.append(((component,ring_id),chain))
        simplified,ring_dispositions=reconcile_generated_domain_rings(simplified)
        if ring_dispositions['unresolved_joint_interfaces']:
            return None,{'construction_qualified':False,'failed_invariant':'Generated boundary rings need a common finite arrangement',
                'ring_dispositions':ring_dispositions,'selected_faces':len(selected),'history':history}
        domain_rings={};constructed_rows=[]
        for (component,ring_id),chain in simplified:
            constructed_rows.extend(chain)
            keys=[];branch='reconstruction/soil/'+str(component)
            for ordinal,row in enumerate(chain):
                previous=chain[ordinal-1];point=row['points'][0]
                identity='reconstruction/'+str(component)+'/xyz/'+'/'.join(float(x).hex()for x in point)
                immutable=row['immutable']or previous['immutable']
                seam=bool(row['neighbor_faces']or previous['neighbor_faces'])
                exact=False
                for side,endpoint in((row,0),(previous,1)):
                    for support in side['contact_source_supports']:
                        provenance=support.get('endpoint_provenance',[])
                        if len(provenance)==2 and provenance[endpoint].get('kind')=='exact_source_vertex':
                            exact|=np.array_equal(point,provenance[endpoint]['source_xyz_m'])
                graph.add_vertex(identity,point,protected=exact,fixed_height=immutable or seam,
                    source={'kind':'original_source_vertex'if exact else'derived_finite_source_contact'if immutable else'mutable_reconstruction_exterior_seam'if seam else'free_generated_perimeter',
                            'immutable':exact,'source_contact_constraint':immutable,'remaining_neighbor_faces':sorted(set(row['neighbor_faces'])|set(previous['neighbor_faces'])),
                            'derived_contact_qualification':row.get('common_contact_proof')})
                keys.append(identity)
            references=[]
            for ordinal,row in enumerate(chain):
                identity=f'reconstruction/{component}/ring/{ring_id}/edge/{ordinal}'
                graph.add_interface(identity,[keys[ordinal],keys[(ordinal+1)%len(keys)]],branches=[branch],source={
                    'immutable':row['immutable'],'retained_generated_neighbor_faces':row['neighbor_faces'],
                    'continuity_condition':'Temporary exterior seam, absorb neighbors if infeasible'})
                references.append((identity,True))
            domain_rings.setdefault(component,[]).append(references)
        for component,rings_ in domain_rings.items():graph.add_domain('reconstruction/'+str(component),'reconstruction/soil/'+str(component),rings_)
        if interface_evidence:interface_evidence(graph,selected_array)
        feasibility=boundary_feasibility(graph)
        if feasibility['absorb_generated_faces']:
            growth=set(feasibility['absorb_generated_faces'])-selected
            if not growth:raise ValueError('Preflight requests a neighbor already removed from the cavity')
            history.append({'pass':iteration,'selected_faces':len(selected),'absorbed_incompatible_neighbors':sorted(growth),'reason':'Fixed boundary facet preflight','solver_started':False})
            selected.update(growth);continue
        if not feasibility['passed']:
            return None,{'construction_qualified':False,'failed_invariant':'Common generated/source boundary preflight is unqualified',
                'boundary_preflight':feasibility,'history':history,'selected_faces':len(selected)}
        document=graph.seal();nodes={row['id']:row for row in document['vertices']}
        accepted=shapely.union_all([Polygon([nodes[k]['xyz'][:2]for k in domain['vertex_rings'][0]],
            [[nodes[k]['xyz'][:2]for k in ring]for ring in domain['vertex_rings'][1:]])for domain in document['domains']])
        boundary_design_delta=float(accepted.symmetric_difference(region).area)
        final_rows=constructed_rows;break
    if accepted is None:
        return None,{'construction_qualified':False,'failed_invariant':'Generated reconstruction frontier did not close within bounded passes','history':history}
    return {'graph':graph,'removed_face_ids':np.array(sorted(selected),int),'region':accepted,'rows':final_rows}, {
        'schema':'nsjt-mutable-regional-reconstruction/2','construction_domain_determined_before_triangulation':True,
        'removed_generated_faces':len(selected),'history':history,'new_domain_area_m2':float(accepted.area),
        'generated_domain_boundary_design_delta_m2':boundary_design_delta,
        'ordinary_branch_id':ordinary_branch_id,'eligible_ordinary_faces':len(eligible),
        'scope_policy':scope_policy,'affected_connected_components':connected,
        'common_boundary_sampling_simplification':simplification,
        'generated_ring_dispositions':ring_dispositions,
        'other_branch_faces_removed':False,
        'source_or_retained_mesh_vertices_moved':False,'historical_generated_faces_immutable':False,
        'neighbor_replacement_required_before_promotion':True,'native_ready':False}


def geographic_design_reference(*,require_finite=True):
    """Reuse the retained positive mapping/DEM as generated design data only."""
    from scipy.spatial import Delaunay
    from nsjt_paths import retained_path
    from p32_geo_frame import GeoFrame
    from p40_terrain import SurfaceField
    from p40r_geodata import make_design_dem
    terrain=DATA/'p40r/terrain_seed05';manifest=load(terrain/'manifest.json')
    mapping_path=terrain/'mapping.npz';saved=np.load(mapping_path)
    world,source=saved['world'],saved['source'];tri=Delaunay(world)
    if not np.array_equal(tri.simplices,saved['simplices']):raise ValueError('Retained geographic mapping triangulation changed')
    a,b=world[tri.simplices],source[tri.simplices]
    ma=np.stack((a[:,1]-a[:,0],a[:,2]-a[:,0]),axis=2);mb=np.stack((b[:,1]-b[:,0],b[:,2]-b[:,0]),axis=2)
    determinant=np.linalg.det(mb@np.linalg.inv(ma))
    if np.any(determinant<=0):raise ValueError('Retained geographic mapping folds')
    class Mapping:
        def sample(self,xy):
            xy=np.asarray(xy);cells=tri.find_simplex(xy,tol=1e-10)
            if np.any(cells<0):raise ValueError('Requested generated boundary is outside the retained geographic mapping')
            tr=tri.transform[cells];uv=np.einsum('nij,nj->ni',tr[:,:2],xy-tr[:,2]);weights=np.c_[uv,1-uv.sum(1)]
            return {'source_xy':np.einsum('ni,nij->nj',weights,source[tri.simplices[cells]]),
                'simplex':cells,'jacobian_determinant':determinant[cells],'confidence':np.full(len(xy),.5)}
    config=copy.deepcopy(manifest['config'])
    for key in ('design_dem_path','design_dem_manifest'):config[key]=str(retained_path(config[key]))
    extension=load(config['design_dem_manifest'])
    if sha(config['design_dem_path'])!=extension['new_sha256']or not extension['old_finite_pixels_preserved']:
        raise ValueError('Retained geographic DEM extension changed')
    route_path=ROOT/'reports/p32_routes01/final02/real_routes.json';routes=load(route_path)
    candidate_path=DATA/'p33/engineering03/haruna_akagi_3_7500_3301/candidate.json';candidate=load(candidate_path)
    reference=next(r for r in routes['routes']if r['id']==candidate['reference_route'])['local_xy_m']
    frame=GeoFrame(*routes['frame']['origin_lonlat']);dem=make_design_dem(config,config['design_dem_path'])
    field=SurfaceField(Mapping(),lambda xy:dem.sample(*frame.to_geographic(xy[:,0],xy[:,1])),
        lambda xy:np.zeros(len(xy),int),candidate['frames'],reference,config=config)
    def sample(branch,world):
        result=field.sample(np.asarray(world)[:,:2])['z']
        if require_finite and not np.isfinite(result).all():raise ValueError('Retained geographic design data has missing elevations; no fabricated fill')
        return result
    evidence={'use':'Generated gameplay-relief DESIGN, not source geometry or physical ownership',
        'input_hashes':{str(p):sha(p)for p in (mapping_path,terrain/'manifest.json',Path(config['design_dem_path']),Path(config['design_dem_manifest']),route_path,candidate_path)},
        'reference_relief_factor':config['reference_relief_factor'],'minimum_mapping_jacobian':float(determinant.min()),
        'inactive_source_geometry_as_authority':False,'original_raster_modified':False,'downloads_performed':False}
    return sample,evidence


def build_retained_preparation(output):
    output=Path(output)
    if output.exists():raise ValueError('Fresh V2 hybrid output required')
    output.mkdir(parents=True)
    if sha(BASE)!=BASE_SHA:raise ValueError('Frozen world changed')
    paths={'ancestor':DATA/'p40r3/coverage_composition03/geometry.npz',
           'base':DATA/'p40r3/source_collision_owner01/geometry.npz',
           'adaptive':DATA/'p40r5/adaptive12/geometry.npz',
           'joint':DATA/'p40r7/joint07/geometry.npz'}
    a={k:dict(np.load(p))for k,p in paths.items()}
    old_manifest=load(paths['ancestor'].parent/'manifest.json')
    flags={int(c['owner']):c['collisionType']!='None'for c in old_manifest['chunks']}
    a['ancestor']['collision_enabled']=np.array([flags[int(i)]for i in a['ancestor']['owners']])
    adaptive,lineage=normalize_descendant(a['ancestor'],a['base'],a['adaptive'])
    assembled,composition=compose_generated(a['base'],[('adaptive',adaptive),('joint',a['joint'])])
    np.savez_compressed(output/'engineering_geometry.npz',**assembled)
    save(output/'lineage.json',lineage);save(output/'composition.json',composition)
    registry=regional_registry();registry.write(output/'semantic_surfaces')
    nomination=DATA/'p40r7/domains03/authored_omitted_nomination.geojson'
    scope_path=DATA/'p40r7/domains03/authored_scope.geojson'
    graph,domains,rows=regional_graph(assembled,registry,shape(load(nomination)),shape(load(scope_path)))
    save(output/'interface_graph.json',graph.seal())
    save(output/'finite_interface_rows.json',rows)
    report={'schema':'nsjt-terrain-v2-hybrid-regional/2','source_world_sha256':BASE_SHA,
        'input_hashes':{str(p):sha(p)for p in paths.values()},'geometry_sha256':sha(output/'engineering_geometry.npz'),
        'surface_registry_sha256':registry.contract()['contract_sha256'],
        'regional_interfaces':domains,'local_components':['adaptive12','joint07'],
        'unqualified_source_clearance_details':registry.clearance_issues(),
        'native_ready':False,'complete_zip_created':False,
        'remaining_gates':['complete finite interface closure','whole source/Forest/vehicle clearance','meaningful visual continuity','actual export validity','qualified environment','determinism'],
        'qualification':'Actual combined generated engineering mesh and regional common-boundary graph; no ready-world claim'}
    save(output/'construction.json',report)
    return report


def construct_retained_region(preparation,output):
    """Compile the regional graph/components without recopying the asset world.

    Unresolved finite interfaces remain explicit blockers. Generated patches
    are separate content, never a rewrite of retained component geometry.
    """
    from p40_components import (FiniteComponent,add_component_domains,
        hybrid_interface_contract,qualify_boundary,orient_component_to_interfaces)
    from p40r7_domains import polygonal
    from p40r_terrain import construct_from_boundaries
    from p40_fixture_inputs import SoftDesignReference
    preparation,output=Path(preparation),Path(output)
    if output.exists():raise ValueError('Fresh regional construction output required')
    output.mkdir(parents=True)
    prior=load(preparation/'construction.json');geometry_path=Path(prior.get('base_geometry',preparation/'engineering_geometry.npz'))
    if sha(geometry_path)!=prior['geometry_sha256']:raise ValueError('Prepared engineering composition changed')
    registry=SurfaceRegistry.read(Path(prior.get('semantic_surface_directory',preparation/'semantic_surfaces')))
    geometry=dict(np.load(geometry_path));rows=load(preparation/'finite_interface_rows.json')
    demand_path=DATA/'p40r7/domains03/authored_omitted_nomination.geojson'
    ordinary,domain_report=design_domain_graph(rows,polygonal(shape(load(demand_path))),registry.contract()['contract_sha256'])
    components=[]
    vertex_ids=np.array(['regional/generated/'+str(i)for i in range(len(geometry['vertices']))])
    for label,roles in [('adaptive',[5,6]),('joint',[7])]:
        face_ids=np.flatnonzero((geometry['branch']==label)&np.isin(geometry['roles'],roles))
        if not len(face_ids):raise ValueError('Required local component absent from composed world')
        component=FiniteComponent.from_selection(geometry['vertices'],geometry['triangles'],face_ids,
            component_id='regional/'+label,branch_id='regional/finite3d/'+label,
            source_geometry_sha256=sha(geometry_path),source_vertex_ids=vertex_ids,
            face_attributes={k:geometry[k]for k in FIELDS},
            local_qualification={'scope':'Retained local construction; recheck interfaces after lineage-safe regional composition',
                'source_report':str(DATA/('p40r5/adaptive12/report.json'if label=='adaptive'else'p40r7/joint07/report.json'))})
        rest=np.delete(geometry['triangles'],face_ids,axis=0)
        regional={'vertices':geometry['vertices'],'triangles':rest,'vertex_ids':vertex_ids}
        bindings={key:key for key in component.vertex_ids}
        proof=qualify_boundary(component,regional,bindings=bindings,registry=registry,
            source_surface_ids=[s.surface_id for s in registry.surfaces.values()if s.physical_support])
        _,orientation=orient_component_to_interfaces(component,regional,bindings,reference_normal=[0,0,1])
        components.append((component,proof,orientation))
    ordinary,binding=bind_component_edges(ordinary,[row[0]for row in components])
    ordinary_contract=ordinary.seal();common=ordinary.editable_successor()
    for component,_,_ in components:add_component_domains(common,component)
    shared=common.seal();save(output/'common_interface_graph.json',shared)
    save(output/'ordinary_interface_graph.json',ordinary_contract)
    save(output/'common_edge_bindings.json',binding)
    local=[]
    for component,proof,orientation in components:
        name=component.component_id.split('/')[-1]
        companion=hybrid_interface_contract(component,shared)
        save(output/(name+'_component.json'),component.contract())
        save(output/(name+'_interfaces.json'),companion)
        save(output/(name+'_qualification.json'),{'boundary':proof,'orientation':orientation})
        local.append({'component':component.component_id,'selected_facets':len(component.triangles),
            'boundary_status_counts':proof['status_counts'],'orientation_qualified':orientation['orientation_qualified'],
            'source_geometry_reconverted':False})
    patch_report={'construction_qualified':False,'failed_invariant':'No qualified ordinary scalar domain yet'}
    if ordinary_contract['domains']:
        guides={}
        by_id={r['id']:r for r in ordinary_contract['vertices']}
        for domain in ordinary_contract['domains']:
            points=np.array([by_id[key]['xyz']for ring in domain['vertex_rings']for key in ring[:-1]])
            guides[domain['branch_id']]=SoftDesignReference(points,domain['branch_id'])
        def target(branch,world):
            return guides[branch](branch,world)
        try:
            patch,patch_report=construct_from_boundaries(ordinary,target,config={'soft_fit_is_acceptance':False})
            if patch is not None:
                np.savez_compressed(output/'generated_soil_patch.npz',**patch)
                patch_report['geometry_sha256']=sha(output/'generated_soil_patch.npz')
        except ValueError as error:
            patch_report={'construction_qualified':False,'failed_invariant':str(error),'native_ready':False}
    save(output/'soil_construction.json',patch_report)
    report={'schema':'nsjt-terrain-v2-hybrid-region-build/2','base_geometry':str(geometry_path),
        'base_geometry_sha256':sha(geometry_path),'base_geometry_copied':False,
        'shared_interface_graph_sha256':shared['contract_sha256'],
        'ordinary_subgraph_sha256':ordinary_contract['contract_sha256'],
        'common_edge_binding':binding,
        'regional_domain_dispositions':domain_report,'finite_3d_components':local,
        'ordinary_construction':patch_report,'originals_road_forest_option_b_modified':False,
        'native_ready':False,'complete_zip_created':False,
        'mandatory_gates':{k:'Unknown'for k in ['physical_support','source_forest_vehicle_clearance','topology','visible_continuity','actual_full_export','environment','determinism']}}
    save(output/'result.json',report)
    return report


def reconstruction_declarations(graph):
    """Ordered common chains nominated by actual remaining face identities."""
    document=graph.seal();interfaces={r['id']:r for r in document['interfaces']};result=[]
    for domain in document['domains']:
        for ring_index,ring in enumerate(domain['rings']):
            rows=[]
            for key,forward in ring:
                row=interfaces[key];ids=row['sampled_vertex_ids'];ids=ids if forward else ids[::-1]
                neighbors=row['source']['retained_generated_neighbor_faces']
                rows.append((ids,neighbors))
            # Start after a free/source-only edge so runs never wrap unnoticed.
            free=next((i for i,(_,n)in enumerate(rows)if not n),None)
            if free is not None:rows=rows[free+1:]+rows[:free+1]
            runs=[];chain=[];faces=set()
            for ids,neighbors in rows:
                if not neighbors:
                    if chain:runs.append((chain,faces));chain=[];faces=set()
                    continue
                if chain and chain[-1]!=ids[0]:raise ValueError('Declared replacement frontier has inconsistent common identities')
                chain.extend(ids if not chain else ids[1:]);faces.update(neighbors)
            if chain:runs.append((chain,faces))
            for chain,faces in runs:
                chains=[chain]
                if chain[0]==chain[-1]:
                    middle=len(chain)//2;chains=[chain[:middle+1],chain[middle:]]
                for ordinal,keys in enumerate(chains):
                    result.append({'interface_id':f"{domain['id']}/ring/{ring_index}/chain/{len(result)}",
                        'branch_id':domain['branch_id'],'left_chain':keys,'right_face_ids':sorted(faces)})
    return result


def required_mutable_frontier(geometry,removed,graph):
    """Every indexed retired/retained XYZ interface precedes triangulation.

    Generated visual/delegated and finite 3D neighbors are mutable participants,
    not immutable controls and not grounds to discard an interface. XY masks,
    role-name matching and equal material names establish no adjacency here.
    The separate geometric T-junction audit is still required downstream.
    """
    from p40r5_adaptive import edge_index
    v=np.asarray(geometry['vertices']);t=np.asarray(geometry['triangles']);retired=np.zeros(len(t),bool);retired[removed]=True
    edges,inverse,faces,order,starts=edge_index(t)
    retired_incidence=np.bincount(inverse,weights=retired[faces],minlength=len(edges))
    total=np.diff(starts);cut=np.flatnonzero((retired_incidence>0)&(retired_incidence<total))
    document=graph.seal();nodes={row['id']:np.array(row['xyz'])for row in document['vertices']};by_parent={}
    for row in document['interfaces']:
        for parent in(row.get('source')or{}).get('retained_generated_neighbor_faces',[]):
            by_parent.setdefault(int(parent),[]).append(row)
    obligations=[];missing=[]
    for index in cut:
        linked=faces[order[starts[index]:starts[index+1]]];neighbors=linked[~retired[linked]]
        a,b=v[edges[index]];delta=b-a;den=float(delta@delta)
        if not den:raise ValueError('Indexed frontier has a zero-length edge; topology reconstruction required')
        bound=32*np.spacing(max(1.,float(np.max(abs(np.r_[a,b])))));length=np.sqrt(den)
        candidates={row['id']:row for parent in neighbors for row in by_parent.get(int(parent),[])}
        intervals=[]
        for row in candidates.values():
            p=np.array([nodes[key]for key in row['sampled_vertex_ids']])
            for first,last in zip(p[:-1],p[1:]):
                station=np.array([(first-a)@delta,(last-a)@delta])/den
                residual=np.linalg.norm(np.array([first,last])-a-station[:,None]*delta,axis=1)
                if max(residual)>bound:continue
                lo,hi=sorted(station);lo=max(0.,lo);hi=min(1.,hi)
                if hi>lo:intervals.append((float(lo),float(hi),row['id']))
        covered=0.;ids=[]
        parameter_bound=0. if length<=bound else bound/length
        for lo,hi,identity in sorted(intervals):
            if lo>covered+parameter_bound:break
            covered=max(covered,hi);ids.append(identity)
        complete=bool(intervals and covered>0 and covered>=1-parameter_bound)
        physical=bool(np.asarray(geometry.get('collision_enabled',np.ones(len(t),bool)))[neighbors].any())
        row={'vertex_ids':edges[index].tolist(),'xyz_m':[a.tolist(),b.tolist()],
            'retained_parent_faces':neighbors.tolist(),'retired_parent_faces':linked[retired[linked]].tolist(),
            'retained_roles':sorted(set(map(int,np.asarray(geometry.get('roles',np.zeros(len(t),int)))[neighbors]))),
            'physical_interface':physical,'generated_neighbor_is_immutable':False,
            'declared_common_interface_ids':sorted(set(ids)),'complete_xyz_coverage':complete}
        obligations.append(row)
        if not complete:missing.append(row)
    return {'schema':'nsjt-required-generated-frontier/2','indexed_interfaces':len(obligations),
        'interfaces':obligations,'missing_common_interfaces':len(missing),
        'missing_physical_interfaces':sum(row['physical_interface']for row in missing),
        'missing_visual_or_delegated_interfaces':sum(not row['physical_interface']for row in missing),
        'construction_scope_complete':not missing,'generated_neighbor_controls_are_immutable':False,
        'qualification_scope':'Exact indexed lineage and declared finite XYZ coverage; geometric T-junctions and clearance remain separate gates'}


def rebuild_mutable_neighborhood(geometry,plan,target,*,config=None,allow_unqualified_preview=False):
    """Replace a complete cavity and reconstruct its actual generated seams.

    The common graph and removed face disposition precede triangulation. Both
    meshes are regenerated from each common finite subdivision; no historical
    generated coordinate edit can deform an unreconstructed adjacent facet.
    """
    from p40r_terrain import construct_from_boundaries
    from p40_components import reconcile_declared_interfaces
    graph=plan['graph'];removed=np.asarray(plan['removed_face_ids'],int)
    preflight=boundary_feasibility(graph)
    if not preflight['passed']:return None,{'construction_qualified':False,'boundary_preflight':preflight,'solver_started':False}
    frontier=required_mutable_frontier(geometry,removed,graph)
    incomplete={'construction_qualified':False,'boundary_preflight':preflight,'required_mutable_frontier':frontier,
        'failed_invariant':'Retained mutable XYZ neighbors are absent from the common construction arrangement',
        'native_ready':False,'source_geometry_modified':False,'solver_started':False}
    if not frontier['construction_scope_complete']and not allow_unqualified_preview:return None,incomplete
    patch,fit=construct_from_boundaries(graph,target,config={'soft_fit_is_acceptance':False,**(config or{})})
    if patch is None or not fit['construction_qualified']:
        return None,{'construction_qualified':False,'boundary_preflight':preflight,'ordinary_fit':fit,'required_mutable_frontier':frontier}
    if not frontier['construction_scope_complete']:
        return {'ordinary_patch':patch},{**incomplete,'ordinary_fit':fit,'solver_started':True,
            'engineering_preview_only':True,'old_neighbor_mesh_merged':False,'complete_domain_coverage_qualified':False}
    keep=np.setdiff1d(np.arange(len(geometry['triangles'])),removed)
    count=len(patch['triangles']);owner=int(np.max(geometry.get('owners',[-1]),initial=-1))+1
    left={**patch,'face_parent_indices':np.arange(count),
        'face_attributes':{'owners':np.full(count,owner,int),'roles':np.zeros(count,int),
            'parent_triangle':np.full(count,-1,int),'collision_enabled':np.ones(count,bool)}}
    right={'vertices':np.array(geometry['vertices'],copy=True),'triangles':geometry['triangles'][keep],
        'vertex_ids':np.array(['regional/generated/'+str(i)for i in range(len(geometry['vertices']))]),
        'face_parent_indices':keep,'face_attributes':{key:geometry[key][keep]for key in FIELDS}}
    right['branch_ids']=np.asarray(geometry['branch_ids'])[keep]if 'branch_ids'in geometry else np.repeat('unqualified/retained-generated',len(keep))
    declarations=reconstruction_declarations(graph)
    protected=[r['id']for r in graph.seal()['vertices']if r['protected']]
    try:
        left,right,interfaces=reconcile_declared_interfaces(left,right,declarations,
            protected_vertex_ids={'left':protected,'right':[]})
    except ValueError as error:
        return {'ordinary_patch':patch}, {'construction_qualified':False,'boundary_preflight':preflight,
            'ordinary_fit':fit,'failed_invariant':str(error),'required_action':'Expand/nodally reconstruct the nominated mutable frontier; no partial edge acceptance',
            'removed_generated_faces':removed.tolist(),'native_ready':False}
    # Explicit shared identities are the only merge authority, never proximity.
    vertices=right['vertices'].tolist();ids=right['vertex_ids'].tolist();lookup={key:i for i,key in enumerate(ids)};mapping=[]
    for key,p in zip(left['vertex_ids'],left['vertices']):
        if key in lookup:
            index=lookup[key]
            if not np.array_equal(vertices[index],p):raise ValueError('Shared interface identity has inconsistent actual XYZ')
        else:index=len(vertices);vertices.append(p.tolist());ids.append(str(key));lookup[str(key)]=index
        mapping.append(index)
    result={'vertices':np.asarray(vertices),'triangles':np.r_[right['triangles'],np.asarray(mapping)[left['triangles']]],
        'vertex_ids':np.asarray(ids),'branch_ids':np.r_[right['branch_ids'],left['branch_ids']],
        'input_face':np.r_[right['face_parent_indices'],np.full(len(left['triangles']),-1,int)]}
    for key in FIELDS:result[key]=np.r_[right['face_attributes'][key],left['face_attributes'][key]]
    parent_ids=right['face_parent_indices'];counts=np.bincount(parent_ids,minlength=len(geometry['triangles']))
    if not np.array_equal(np.flatnonzero(counts),keep):raise ValueError('Retained neighbor lineage was lost or a removed face survived')
    changed=np.any(right['vertices'][right['triangles']]!=geometry['vertices'][geometry['triangles'][parent_ids]],axis=(1,2))
    reconstructed=np.unique(parent_ids[changed|(counts[parent_ids]!=1)]).tolist()
    return result,{'schema':'nsjt-rebuilt-mutable-neighborhood/2','construction_qualified':True,
        'boundary_preflight':preflight,'ordinary_fit':fit,'common_interfaces':interfaces,'required_mutable_frontier':frontier,
        'removed_generated_faces':removed.tolist(),'generated_triangles':len(left['triangles']),
        'reconstructed_neighbor_parent_faces':reconstructed,
        'retained_branch_ids_preserved':'branch_ids'in geometry,
        'source_payloads_modified':False,'all_global_gates_qualified':False,'native_ready':False}


def construct_region(preparation,output,*,engineering_preview=False):
    """Actual replacement construction, using the existing canonical world."""
    from shapely.geometry import mapping
    preparation,output=Path(preparation),Path(output)
    if output.exists():raise ValueError('Fresh mutable regional output required')
    output.mkdir(parents=True)
    prior=load(preparation/'construction.json');path=Path(prior.get('base_geometry',preparation/'engineering_geometry.npz'))
    if sha(path)!=prior['geometry_sha256']or sha(BASE)!=BASE_SHA:raise ValueError('Protected/prepared geometry changed')
    registry_path=Path(prior.get('semantic_surface_directory',preparation/'semantic_surfaces'))
    registry=SurfaceRegistry.read(registry_path);geometry=dict(np.load(path))
    execution=output/'execution_code';execution.mkdir()
    pins={}
    for file in ROOT.glob('tools/p40*.py'):
        pins[str(file)]=sha(file);(execution/file.name).write_bytes(file.read_bytes())
    save(output/'execution_inputs.json',{'code_sha256':pins,'base_geometry':str(path),'base_geometry_sha256':sha(path),
        'frozen_world_sha256':BASE_SHA,'surface_registry_sha256':registry.contract()['contract_sha256'],
        'demand_sha256':sha(DATA/'p40r7/domains03/authored_omitted_nomination.geojson')})
    q=geometry['vertices'][geometry['triangles']];normal=np.cross(q[:,1]-q[:,0],q[:,2]-q[:,0])
    eligible=np.flatnonzero((geometry['roles']==0)&geometry['collision_enabled']&(normal[:,2]>0))
    demand_path=DATA/'p40r7/domains03/authored_omitted_nomination.geojson';demand=shape(load(demand_path))
    geographic_target,geographic_evidence=geographic_design_reference()
    save(output/'geographic_design.json',geographic_evidence)
    def retain_interface_evidence(graph,removed):
        save(output/'candidate_interface_graph.json',graph.seal())
        np.savez_compressed(output/'candidate_removed_faces.npz',face_ids=removed)
    plan,planning=mutable_reconstruction_plan(geometry,demand,registry,ordinary_face_ids=eligible,
        ordinary_branch_id='regional/design-soil',progress=lambda r:save(output/'progress.json',r),design_reference=geographic_target,
        boundary_evidence=lambda rows:save(output/'noded_boundary_rows.json',rows),interface_evidence=retain_interface_evidence)
    save(output/'planning.json',planning)
    result={'schema':'nsjt-terrain-v2-mutable-regional-result/2','base_geometry':str(path),'base_geometry_sha256':sha(path),
        'source_world_sha256':BASE_SHA,'planning':planning,'native_ready':False,'complete_zip_created':False,
        'mandatory_gates':{k:'Unknown'for k in ['physical_support','source_forest_vehicle_clearance','topology','visible_continuity','actual_full_export','environment','determinism']}}
    if plan is not None:
        save(output/'interface_graph.json',plan['graph'].seal());save(output/'domain.geojson',mapping(plan['region']))
        save(output/'finite_interface_rows.json',[{k:(v.tolist()if isinstance(v,np.ndarray)else v)for k,v in row.items()}for row in plan['rows']])
        np.savez_compressed(output/'removed_faces.npz',face_ids=plan['removed_face_ids'])
        try:rebuilt,proof=rebuild_mutable_neighborhood(geometry,plan,geographic_target,allow_unqualified_preview=engineering_preview)
        except (ValueError,np.linalg.LinAlgError)as error:
            rebuilt=None;proof={'construction_qualified':False,'failed_invariant':str(error),'exception_type':type(error).__name__,
                'native_ready':False,'complete_domain_coverage_qualified':False}
        save(output/'reconstruction.json',proof);result['reconstruction']=proof
        if rebuilt is not None:
            if 'ordinary_patch'in rebuilt:
                np.savez_compressed(output/'ordinary_patch.npz',**rebuilt['ordinary_patch'])
            else:
                np.savez_compressed(output/'geometry.npz',**rebuilt);result['geometry_sha256']=sha(output/'geometry.npz')
                result['facets']=len(rebuilt['triangles']);result['vertices']=len(rebuilt['vertices'])
    if any(sha(p)!=pin for p,pin in pins.items()):raise ValueError('Construction code changed during actual execution')
    save(output/'result.json',result)
    return result


def refresh_preparation(preparation,output):
    """Re-evaluate semantic interfaces, reusing exact assembled geometry."""
    preparation,output=Path(preparation),Path(output)
    if output.exists():raise ValueError('Fresh semantic graph output required')
    old=load(preparation/'construction.json')
    path=Path(old.get('base_geometry',preparation/'engineering_geometry.npz'))
    if sha(path)!=old['geometry_sha256']:raise ValueError('Retained assembled geometry changed')
    registry_path=Path(old.get('semantic_surface_directory',preparation/'semantic_surfaces'))
    registry=SurfaceRegistry.read(registry_path)
    graph,domains,rows=regional_graph(dict(np.load(path)),registry,
        shape(load(DATA/'p40r7/domains03/authored_omitted_nomination.geojson')),
        shape(load(DATA/'p40r7/domains03/authored_scope.geojson')))
    output.mkdir(parents=True)
    save(output/'finite_interface_rows.json',rows);save(output/'interface_graph.json',graph.seal())
    result=dict(old,base_geometry=str(path),semantic_surface_directory=str(registry_path),
        regional_interfaces=domains,geometry_copied=False,
        terrain_boundary_authorities='Reviewed ground and road only; foundations/raised obstacles retain clearance roles')
    save(output/'construction.json',result)
    return result


def fresh_boundary_graph(domain, source_loop, target, registry_hash, *, cell_size=512., maximum_grade=1.):
    """New soil arrangement; no historical generated facets participate.

    The finite road loop is a reviewed 3D interface to this explicitly declared
    lower-soil branch, not an XY ownership classification of other source
    geometry. Separate source heights are retained for downstream 3D clearance.
    All cell boundaries are noded together before any cell is triangulated.
    """
    from p40r5_adaptive import shared_arrangement
    from shapely.geometry import box
    p=np.asarray(source_loop,float)
    if p.ndim!=2 or p.shape[1]!=3 or not np.isfinite(p).all() or not np.array_equal(p[0],p[-1]):
        raise ValueError('Closed finite source XYZ interface required')
    road=Polygon(p[:,:2])
    if not domain.is_valid or not road.is_valid or road.area<=0 or not domain.contains(road):
        raise ValueError('Declared soil chart must contain one injective finite road boundary')
    if not np.isfinite(cell_size) or cell_size<=0:raise ValueError('Positive construction-cell size required')
    soil=domain.difference(road)
    lo=np.floor(np.array(domain.bounds[:2])/cell_size)*cell_size
    hi=np.ceil(np.array(domain.bounds[2:])/cell_size)*cell_size
    parts=[]
    for x in np.arange(lo[0],hi[0],cell_size):
        for y in np.arange(lo[1],hi[1],cell_size):
            clipped=soil.intersection(box(x,y,x+cell_size,y+cell_size))
            parts.extend(g for g in shapely.get_parts(clipped)if g.geom_type=='Polygon'and g.area>0)
    cells,_,_,_,arrangement=shared_arrangement(parts,[],[],[],precision=None)
    cells.sort(key=lambda c:(c.bounds,c.wkb_hex))
    # One branch and one exact identity per noded coordinate in that branch.
    # This never welds different source branches or near-coincident vertices.
    xy=sorted({tuple(v)for c in cells for r in [c.exterior,*c.interiors]for v in r.coords[:-1]})
    provisional=np.c_[xy,np.zeros(len(xy))]
    z=np.asarray(target('fresh:regional-soil',provisional),float)
    if z.shape!=(len(xy),)or not np.isfinite(z).all():raise ValueError('Missing geographic design elevations')
    segments=shapely.linestrings(np.stack((p[:-1,:2],p[1:,:2]),axis=1));tree=shapely.STRtree(segments)
    graph=CommonBoundaryGraph(registry_hash);keys={};protected=0
    roundoff=128*np.finfo(float).eps*max(1.,np.max(abs(p)))
    for i,point in enumerate(xy):
        heights=[];parents=[]
        for segment in tree.query(shapely.Point(point),predicate='dwithin',distance=roundoff):
            a,b=p[segment:segment+2];d=b[:2]-a[:2];u=float((np.array(point)-a[:2])@d/(d@d))
            if not -roundoff<=u<=1+roundoff:continue
            heights.append(float(a[2]+u*(b[2]-a[2])));parents.append(int(segment))
        if heights and np.ptp(heights)>roundoff:
            raise ValueError('Different finite road height branches cannot share this scalar junction')
        key='fresh/soil/'+('/'.join(float(v).hex()for v in point));keys[point]=key
        hard=bool(heights);protected+=hard
        graph.add_vertex(key,[*point,heights[0]if hard else z[i]],protected=hard,
            source={'kind':'frozen_road_finite_interface','segments':parents}if hard else
                   {'kind':'generated_geographic_design','immutable':False})
    edges={}
    for ci,cell in enumerate(cells):
        rings=[]
        for ring in [cell.exterior,*cell.interiors]:
            refs=[];coords=list(ring.coords)
            for a,b in zip(coords,coords[1:]):
                ka,kb=keys[tuple(a)],keys[tuple(b)];pair=tuple(sorted((ka,kb)))
                if pair not in edges:
                    identity='fresh/interface/'+hashlib.sha256(repr(pair).encode()).hexdigest()
                    graph.add_interface(identity,pair,branches=['fresh:regional-soil'])
                    edges[pair]=identity
                refs.append((edges[pair],ka==pair[0]))
            rings.append(refs)
        graph.add_domain('fresh/domain/'+str(ci),'fresh:regional-soil',rings,maximum_grade=maximum_grade)
    return graph,{'schema':'nsjt-fresh-soil-arrangement/2','new_domain_area_m2':float(soil.area),
        'cells':len(cells),'common_vertices':len(xy),'road_interface_vertices':protected,
        'shared_arrangement':arrangement,'historical_generated_faces_used':0,
        'source_xy_projection_used_as_soil_ownership':False},soil


def finite_transition_strip(first,second,first_ids,second_ids,*,identity):
    """Explicit 3D band from paired common stations, without a scalar chart.

    Both chains must already belong to the common XYZ interface arrangement.
    No nearest-point pairing, resampling, source deformation or implicit
    triangle welding takes place. Intersection/clearance are separate gates.
    """
    from p40_components import FiniteComponent
    a,b=np.asarray(first,float),np.asarray(second,float)
    if a.shape!=b.shape or a.ndim!=2 or a.shape[1]!=3 or len(a)<2:
        raise ValueError('Two finite common-station XYZ chains required')
    ids=tuple(first_ids)+tuple(second_ids)
    if len(ids)!=2*len(a)or len(set(ids))!=len(ids):raise ValueError('Distinct explicit common vertex identities required')
    v=np.r_[a,b];n=len(a);t=[]
    for i in range(n-1):t.extend(((i,i+1,n+i+1),(i,n+i+1,n+i)))
    t=np.asarray(t,int)
    return FiniteComponent.from_selection(v,t,np.arange(len(t)),component_id=identity,
        branch_id=identity+'/finite-3d',source_geometry_sha256=hashlib.sha256(v.tobytes()+t.tobytes()).hexdigest(),
        local_qualification={'origin':'New generated finite 3D construction','clearance':'Unknown'},source_vertex_ids=ids,
        face_attributes={'roles':np.full(len(t),'finite_transition'),'collision_enabled':np.ones(len(t),bool)})


def fresh_source_contacts(geometry,registry,*,maximum_examples=24):
    """Finite 3D contacts of new soil against all semantic candidate roles.

    Disabled geometry remains a soft reference, even if it happens to cross.
    Raised objects constrain clearance and never provide terrain elevations.
    This bounded cached registry does not constitute full Forest enumeration.
    """
    from p40r_clearance import TerrainIndex,classify_contact
    terrain=TerrainIndex(geometry['vertices'],geometry['triangles']);rows=[]
    counts={'physical_critical':0,'visual_critical':0,'inactive_reference_surfaces_not_support':0,'checked_surfaces':0}
    critical={'transverse interior/interior crossing','coplanar positive-area overlap'}
    for patch in sorted(registry.surfaces.values(),key=lambda p:p.surface_id):
        if patch.geometry_scope=='frozen_generated_road_top':continue
        physical=patch.activation.get('collision_enabled')is not False
        visual=patch.activation.get('render_enabled')is True
        if not physical and not visual:
            counts['inactive_reference_surfaces_not_support']+=1
            continue
        counts['checked_surfaces']+=1
        result=terrain.compare_triangles(patch.triangles,burial_screen=False,include_all_pairs=True)
        for source_face,face in result['all_contact_pairs']:
            contact=classify_contact(patch.triangles[source_face],terrain.tri[face])
            if contact['classification']not in critical:continue
            counts['physical_critical'if physical else'visual_critical']+=1
            if len(rows)<maximum_examples:rows.append({'surface':patch.surface_id,'consumer':patch.consumer,
                'source_facet':int(patch.facet_ids[source_face]),'generated_face':int(face),
                'role':patch.role,'physical':physical,'visual':visual,**contact})
    return {'schema':'nsjt-fresh-finite-clearance/2',**counts,'examples':rows,
        'physical_clearance':'Blocked'if counts['physical_critical']else'Unknown: complete scene/Forest and vehicle volume still required',
        'inactive_geometry_used_as_support':False,'projection_only_test':False,
        'coverage':'All finite potentially active roles in the hash-bound cached registry; not all Forest/scenery consumers'}


def finite_clearance_limits(vertices,triangles,registry,*,clearance_m=.025,maximum_constraints=800000,
                            branch_orders=None,road_interface=None,clearance_ramp_m=1.):
    """Linear finite obstacle separation for an explicitly generated branch.

    XY trees nominate pairs only. Exact projected intersection vertices and
    finite source planes constrain the whole affine overlap. Vertical/folded
    obstacles use their finite minimum elevation when passing below, never soil
    height authority. An already separate upper branch stays above a source
    sheet; an underlying protected plane cannot pull an upper road down.
    Ordering is explicit per semantic branch, never independently chosen from
    soft elevations for each triangle. Only reviewed obstacles/foundations get
    a default lower-side clearance constraint. Unknown or ground/road branches
    require explicit interface construction, not an invented lower-soil order.
    """
    from scipy.sparse import coo_matrix
    if not np.isfinite(clearance_m)or clearance_m<0:raise ValueError('Nonnegative finite clearance required')
    v=np.asarray(vertices,float);t=np.asarray(triangles,int);q=v[t];polys=shapely.polygons(q[:,:,:2])
    tree=shapely.STRtree(polys);inverse=np.linalg.inv(np.stack((q[:,1,:2]-q[:,0,:2],q[:,2,:2]-q[:,0,:2]),axis=2))
    orders=dict(branch_orders or {})
    if any(value not in ('above','below')for value in orders.values()):raise ValueError('Explicit above/below branch separation required')
    seam_tree=None
    if road_interface is not None:
        chain=np.asarray(road_interface,float)
        if chain.ndim!=2 or chain.shape[1]!=3 or len(chain)<2 or clearance_ramp_m<=0:raise ValueError('Finite declared road interface and positive margin ramp required')
        seam_tree=shapely.STRtree(shapely.linestrings(np.stack((chain[:-1,:2],chain[1:,:2]),axis=1)))
    matrix_rows=[];matrix_cols=[];matrix_values=[];caps=[];checked=0;vertical=0;upper=0;source_ranges=[]
    sources=[];pending=[]
    for patch in sorted(registry.surfaces.values(),key=lambda p:p.surface_id):
        if patch.geometry_scope=='frozen_generated_road_top'or patch.activation.get('collision_enabled')is False:continue
        if patch.branch_id not in orders and not(patch.function_reviewed and patch.role in ('obstacle','foundation')):
            pending.append({'surface':patch.surface_id,'branch_id':patch.branch_id,'consumer':patch.consumer,'role':patch.role,
                'disposition':'Finite 3D clearance inspection retained; no implicit above/below or soil-height authority'})
            continue
        source=patch.triangles;checked+=len(source)
        for start in range(0,len(source),1024):
            a=source[start:start+1024];projected=shapely.convex_hull(shapely.multipoints(a[:,:,:2]))
            si,gi=tree.query(projected,predicate='intersects')
            if not len(si):continue
            overlap=shapely.intersection(projected[si],polys[gi])
            coords,part=shapely.get_coordinates(overlap,return_index=True)
            if not len(coords):continue
            source_ids=si[part];generated_ids=gi[part];actual=a[source_ids]
            uv=np.einsum('nij,nj->ni',inverse[generated_ids],coords-q[generated_ids,0,:2])
            weights=np.c_[1-uv.sum(1),uv]
            normals=np.cross(actual[:,1]-actual[:,0],actual[:,2]-actual[:,0])
            scale=np.linalg.norm(actual[:,1:]-actual[:,:1],axis=2).max(1)**2
            scalar=abs(normals[:,2])>64*np.finfo(float).eps*scale
            limit=actual[:,:,2].min(1)
            limit[scalar]=actual[scalar,0,2]-np.sum((coords[scalar]-actual[scalar,0,:2])*normals[scalar,:2],axis=1)/normals[scalar,2]
            vertical+=int((~scalar).sum())
            sign=np.ones(len(coords));margin=np.full(len(coords),clearance_m)
            if seam_tree is not None:
                pairs,distance=seam_tree.query_nearest(shapely.points(coords),all_matches=False,return_distance=True)
                gap=np.empty(len(coords));gap[pairs[0]]=distance
                # This is generated clearance DESIGN, not a geometric weld or
                # enlarged contact tolerance. The safety margin tapers to zero
                # at the exact immutable road interface over a declared metre.
                margin*=np.minimum(1.,gap/clearance_ramp_m)
            if orders.get(patch.branch_id,'below')=='above':
                if patch.role=='obstacle':raise ValueError('Raised obstacles cannot be buried as generated soil ownership')
                limit[~scalar]=actual[~scalar,:,2].max(1)
                sign[:]=-1;upper+=len(coords)
            weights*=sign[:,None];limit*=sign
            if len(caps)+len(coords)>maximum_constraints:raise ValueError('Finite lower-branch clearance exceeds declared bounded constraint budget')
            first=len(caps);count=len(coords)
            matrix_rows.extend(np.repeat(np.arange(first,first+count),3).tolist())
            matrix_cols.extend(t[generated_ids].ravel().tolist());matrix_values.extend(weights.ravel().tolist())
            caps.extend((limit-margin).tolist())
            source_ranges.append({'first':first,'last':first+count,'consumer':patch.consumer,'role':patch.role})
            if len(sources)<24:sources.append({'consumer':patch.consumer,'role':patch.role,'constraints_added':count})
    matrix=coo_matrix((matrix_values,(matrix_rows,matrix_cols)),shape=(len(caps),len(v))).tocsr()
    return (matrix,np.asarray(caps)),{'schema':'nsjt-finite-lower-branch-constraints/2','finite_source_facets':checked,
        'constraints':len(caps),'vertical_obstacle_constraints':vertical,'upper_branch_constraints':upper,'clearance_m':clearance_m,
        'branch_policy':'Explicit whole-branch upper/lower separation proposals; mixed boundaries require separate 3D qualification, not nearest/highest soil selection',
        'branch_orders':orders,
        'interfaces_without_implicit_height_order':pending,
        'road_margin_ramp_m':clearance_ramp_m if seam_tree is not None else None,
        'raised_obstacles_are_height_authorities':False,'source_examples':sources,'source_ranges':source_ranges}


def bounded_geographic_design(reference,domain,*,spacing_m=256.,maximum_extension_m=1024.):
    """Explicit generated halo design where retained DEM has no coverage.

    Finite DEM-derived values are untouched. Missing elevations use a bounded
    weighted local plane fitted to finite design samples. This supplies no
    geographic measurements, source heights or physical ownership.
    """
    from scipy.spatial import cKDTree
    if not np.isfinite([spacing_m,maximum_extension_m]).all()or min(spacing_m,maximum_extension_m)<=0:
        raise ValueError('Positive finite generated design sampling bounds required')
    lo=np.floor(np.array(domain.bounds[:2])/spacing_m)*spacing_m
    hi=np.ceil(np.array(domain.bounds[2:])/spacing_m)*spacing_m
    x,y=np.meshgrid(np.arange(lo[0],hi[0]+spacing_m,spacing_m),np.arange(lo[1],hi[1]+spacing_m,spacing_m))
    points=np.c_[x.ravel(),y.ravel()];points=points[shapely.covers(domain,shapely.points(points))]
    values=reference('fresh:regional-soil',np.c_[points,np.zeros(len(points))]);valid=np.isfinite(values)
    points,values=points[valid],values[valid]
    if len(points)<8:raise ValueError('Insufficient retained design support for a bounded halo')
    tree=cKDTree(points)
    evidence={'policy':'Generated local-plane halo, not DEM or source geometry; no raster altered',
        'spacing_m':spacing_m,'maximum_extension_m':maximum_extension_m,
        'finite_design_samples':len(points),'design_samples_sha256':hashlib.sha256(np.c_[points,values].tobytes()).hexdigest(),
        'maximum_observed_extension_m':0.,'used':False}
    def target(branch,world):
        z=np.asarray(reference(branch,world),float).copy()
        for i in np.flatnonzero(~np.isfinite(z)):
            xy=world[i,:2];distance,index=tree.query(xy,k=8)
            if distance[0]>maximum_extension_m:raise ValueError('Requested terrain exceeds bounded generated design halo')
            a=np.c_[points[index]-xy,np.ones(8)];weight=1/np.maximum(distance,spacing_m/4)
            coefficients,_,rank,_=np.linalg.lstsq(a*weight[:,None],values[index]*weight,rcond=None)
            if rank!=3:raise ValueError('Generated halo has no finite two-dimensional design fit')
            z[i]=coefficients[2];evidence['used']=True
            evidence['maximum_observed_extension_m']=max(evidence['maximum_observed_extension_m'],float(distance[0]))
        return z
    return target,evidence


def export_fresh_probe(geometry,output,*,cell_size=512.):
    """Actual canonical material/collision partitions, explicitly NOT promoted.

    A common deterministic origin prevents independently reconstructed shared
    coordinates across partitions. All three precision models remain required.
    Original assets are referenced from the preserved frozen library, not copied.
    """
    from p40_build import Compiler
    from p40_export import ExportSession,mesh_fingerprint,SCHEMA
    output=Path(output)
    if output.exists():raise ValueError('Fresh export destination required')
    output.mkdir(parents=True)
    v=np.asarray(geometry['vertices']);t=np.asarray(geometry['triangles']);ids=list(map(str,geometry['vertex_ids']))
    cells=np.floor(v[t,:2].mean(1)/cell_size).astype(int)
    keys,owner=np.unique(cells,axis=0,return_inverse=True);order=np.argsort(owner,kind='stable');t=t[order];owner=owner[order]
    compiler=Compiler();material=compiler.material('v2/fresh/soil',{'class':'Material','version':1.5,'groundType':'DIRT',
        'Stages':[{'baseColorMap':'/levels/not_so_japan_toge/art/canonical/texture/ff680d48554ae0b98a51291a2051358bcf5c316f23dc7ecbf147d60415338c1c.color.png',
                   'roughnessFactor':.95,'metallicFactor':0}]})
    origin=np.floor(((v.min(0)+v.max(0))/2)/512)*512
    names=['fresh/'+str(x)+'/'+str(y)for x,y in keys];chunks=[]
    for i,name in enumerate(names):
        selected=np.flatnonzero(owner==i)
        chunks.append({'id':name,'origin':origin.tolist(),'triangle_range':[int(selected[0]),int(selected[-1]+1)]})
    edge_chunks={}
    for f,group in zip(t,owner):
        for a,b in zip(f,np.roll(f,-1)):
            edge_chunks.setdefault(tuple(sorted((ids[a],ids[b]))),set()).add(names[group])
    interfaces=[{'vertex_ids':list(e),'chunks':sorted(cs)}for e,cs in sorted(edge_chunks.items())if len(cs)>1]
    fingerprint=mesh_fingerprint(v,t)
    contract={'schema':SCHEMA,'geometry_fingerprint':fingerprint,'vertex_ids':ids,
        'qualification_mode':'export_probe','qualified_soil':{'status':'Unknown','geometry_fingerprint':fingerprint,
            'evidence_sha256':hashlib.sha256(b'Fresh engineering geometry: mandatory source/visual gates not passed').hexdigest()},
        'chunks':chunks,'interfaces':interfaces,'face_collisionType':['Visible Mesh Final']*len(t),
        'face_material_roles':['soil']*len(t),'material_bindings':{'soil':[material['runtime_name']]},
        'precision':{'required_models':['serialized_float64','local_float32','local_and_origin_float32'],
                     'maximum_vertex_error_m':.002,'maximum_shared_vertex_gap_m':0.}}
    session=ExportSession(v,t,contract);save(output/'contract.json',contract)
    try:
        for group,chunk in enumerate(chunks):
            first,last=chunk['triangle_range']
            compiler.triangles('v2/fresh/'+str(group),v,t[first:last],material,'Visible Mesh Final',
                export_context=session,chunk_id=chunk['id'])
        report=session.verify()
    except ValueError as error:
        report={'export_validity':'Blocked','failed_invariant':str(error),'qualification_mode':'export_probe',
            'production_ready':False,'partitions_completed':len(session.partitions)}
    for name,raw in compiler.files.items():
        path=output/name;path.parent.mkdir(parents=True,exist_ok=True);path.write_bytes(raw)
    save(output/'registry.json',compiler.registry.to_dict());save(output/'export.json',report)
    return report


def build(output,*,config=None):
    """Fresh V2 production entry point from frozen P35, never P4 mesh ancestry."""
    from p40_fixture_inputs import boundary_loops
    from p40r_terrain import construct_from_boundaries
    from p40_export import mesh_fingerprint
    from scipy.spatial import ConvexHull
    c={'cell_size_m':512.,'route_buffer_m':3500.,'maximum_grade':1.,'lp_seconds':60.,'finite_clearance_m':.025}
    c.update(config or {})
    output=Path(output)
    if output.exists():raise ValueError('Fresh V2 landscape output required')
    output.mkdir(parents=True)
    if sha(BASE)!=BASE_SHA:raise ValueError('Frozen P35 world changed')
    # This is an immutable-source geometry cache, not a P4 landscape mesh.
    semantic_path=DATA/'p40_v2/hybrid_regional01/semantic_surfaces'
    registry=SurfaceRegistry.read(semantic_path)
    if not registry.activation_review.get('reviewed'):raise ValueError('Unreviewed source activation')
    if any(p.geometry_scope not in ('conservative_all_declared_details','frozen_generated_road_top')for p in registry.surfaces.values()):
        raise ValueError('Generated historical terrain must not enter the source registry')
    # Retain both protected finite planes as separate lower source branches.
    # Their exact prepared identities, rather than a filename guess, nominate
    # these additional immutable consumers absent from the older source cache.
    plane_path=DATA/'p35/planar01/proposed_scene.json';planes=load(plane_path);orders=dict(c.get('branch_orders',{}))
    source_cache=SourceCache()
    try:
        for plane in planes:
            name=plane['name'];original=source_cache.get(name);branch='protected:option-b:'+name
            registry.register(name,original['triangles'],branch_id=branch,role='ground',record=original['record'],
                evidence={'reviewed':True,'basis':'User-approved finite Option B plane preserved in the frozen world',
                    'reference':str(plane_path),'reference_sha256':sha(plane_path)},provenance=original.get('provenance')or{})
            # Preservation of the plane does not imply ownership of every
            # height branch in its XY projection. Actual 3D contact is checked
            # after construction; no global above/below order is inferred.
    finally:source_cache.close()
    if set(orders)-{p.branch_id for p in registry.surfaces.values()}:raise ValueError('Unknown configured finite source branch')
    road_path=DATA/'p33/engineering03/haruna_akagi_3_7500_3301/geometry.npz'
    road_pin=load(ROOT/'configs/p40_v2_regressions.json')['frozen_road']['sha256']
    if sha(road_path)!=road_pin:raise ValueError('Frozen road changed')
    road=dict(np.load(road_path));v,t=road['vertices'],road['triangles']
    t=t[np.all(t<len(v)//2,axis=1)];normal=np.cross(v[t[:,1]]-v[t[:,0]],v[t[:,2]]-v[t[:,0]])
    loops=boundary_loops(t[normal[:,2]>0])
    if len(loops)!=1:raise ValueError('Frozen road needs explicit multibranch exterior interfaces')
    reference,geographic=geographic_design_reference(require_finite=False)
    mapping_path=DATA/'p40r/terrain_seed05/mapping.npz';world=np.load(mapping_path)['world']
    hull=Polygon(world[ConvexHull(world).vertices]);candidate=load(CANDIDATE)
    route=shapely.LineString([f['position'][:2]for f in candidate['frames']])
    domain=hull.intersection(route.buffer(c['route_buffer_m'],quad_segs=8))
    target,halo=bounded_geographic_design(reference,hull)
    save(output/'geographic_design.json',geographic);save(output/'config.json',c)
    # Preserve user-edited receipts rather than replacing them with new output.
    graph,arrangement,soil=fresh_boundary_graph(domain,v[loops[0]],target,registry.contract()['contract_sha256'],
        cell_size=c['cell_size_m'],maximum_grade=c['maximum_grade'])
    save(output/'interface_graph.json',graph.seal());save(output/'arrangement.json',arrangement)
    save(output/'domain.geojson',shapely.geometry.mapping(soil))
    result={'schema':'nsjt-fresh-v2-landscape-result/2','production_basis':'Frozen functional P3.5R world, immutable source/road and geographic design data',
        'source_world_sha256':BASE_SHA,'frozen_road_sha256':road_pin,'historical_generated_faces_used':0,
        'config':c,'arrangement':arrangement,'native_ready':False,'complete_zip_created':False,
        'runtime_proposal_created':False,'staging_or_native_launch':False}
    def clearance(branch,vertices,faces):
        limits,evidence=finite_clearance_limits(vertices,faces,registry,clearance_m=c['finite_clearance_m'],
            branch_orders=orders,road_interface=v[loops[0]])
        save(output/'finite_clearance_constraints.json',evidence)
        from scipy.sparse import save_npz
        save_npz(output/'finite_clearance_matrix.npz',limits[0]);np.save(output/'finite_clearance_caps.npy',limits[1])
        return limits
    geometry,proof=construct_from_boundaries(graph,target,config={'soft_fit_is_acceptance':False,
        'maximum_refinement_passes':0,'maximum_component_triangles':24000,'lp_seconds':c['lp_seconds']},linear_constraints=clearance)
    save(output/'construction.json',proof);result['construction']=proof
    save(output/'generated_design_halo.json',halo)
    if geometry is not None:
        np.savez_compressed(output/'geometry.npz',**geometry)
        result.update(triangles=len(geometry['triangles']),vertices=len(geometry['vertices']),
            geometry_fingerprint=mesh_fingerprint(geometry['vertices'],geometry['triangles']))
        contacts=fresh_source_contacts(geometry,registry);save(output/'source_contacts.json',contacts)
        result['finite_source_clearance']=contacts
        result['mandatory_gates']={'new_common_domain_construction':'Passed'if proof['construction_qualified']else'Blocked',
            'physical_source_clearance':contacts['physical_clearance'],'whole_forest_vehicle_clearance':'Unknown',
            'source_boundary_visual_continuity':'Unknown','actual_serialized_partitions':'Unknown','qualified_environment':'Unknown'}
    result['status']='Blocked: mandatory physical and visual qualification incomplete'
    result['smallest_missing_construction_capability']='Production extraction and joint reconstruction of the actual finite source/soil interfaces, with explicit height branches; the paired-chain 3D constructor is not yet attached to these real fronts.'
    result['physical_consequence_if_promoted']='New soil may intersect or bury original collision/scenery surfaces despite unchanged source assets and exact road anchors.'
    result['world_infeasibility_established']=False
    if sha(BASE)!=BASE_SHA or sha(road_path)!=road_pin:raise ValueError('Immutable input changed during generation')
    save(output/'result.json',result)
    return result


if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--output',type=Path,required=True);p.add_argument('--preparation',type=Path);p.add_argument('--refresh-preparation',type=Path)
    p.add_argument('--legacy-preparation',action='store_true',help='Historical reconstruction evidence only; not the V2 production strategy')
    p.add_argument('--engineering-preview',action='store_true',help='Allow explicitly unqualified scalar preview, never a complete composition or runtime candidate');a=p.parse_args()
    r=refresh_preparation(a.refresh_preparation,a.output)if a.refresh_preparation else construct_region(a.preparation,a.output,engineering_preview=a.engineering_preview)if a.preparation else build_retained_preparation(a.output)if a.legacy_preparation else build(a.output)
    print(json.dumps({'native_ready':r['native_ready'],'result':str(a.output)}))
