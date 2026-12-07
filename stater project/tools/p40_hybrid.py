"""V2 regional construction: scalar soil and explicitly finite 3D components.

Original stage resources never enter the mutable vertex pool. Historical
generated surfaces are reusable components/design guides, not immutable terrain
targets. Every unresolved regional interface blocks standalone packaging.
"""
from __future__ import annotations
import argparse,copy,hashlib,json
from pathlib import Path
import numpy as np
import shapely
from shapely.geometry import shape,Polygon
from p40_context import ROOT,DATA,BASE,BASE_SHA,load,save,sha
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
        'policy':'Known finite interfaces hard; unsupported generated design frontiers releasable',
        'historical_mask_is_physical_authority':False}
    for component,poly in enumerate(domains):
        selected=[copy.deepcopy(r)for r in rows if r['component']==component]
        known=[]
        for row in selected:
            generated=[b for b in row['branches']if any(s['kind']=='actual_generated_soil_interface'for s in b['supports'])]
            chosen=generated[0]if len(generated)==1 else row['branches'][0]if not generated and len(row['branches'])==1 else None
            row['chosen']=chosen
            if chosen:known.extend(np.c_[row['xy_m'],chosen['height_endpoints_m']].tolist())
        if len(known)<3:
            report['unresolved_interfaces'].append({'component':component,'consequence':'Insufficient finite neighboring soil to define a generated boundary design guide'})
            continue
        points=np.asarray(known);xy,inverse=np.unique(points[:,:2],axis=0,return_inverse=True)
        heights=[];ambiguous=False
        for i in range(len(xy)):
            z=points[inverse==i,2]
            if np.ptp(z)>1e-7:ambiguous=True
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
                hard=row['chosen']is not None
                z=row['chosen']['height_endpoints_m']if hard else guide(row['xy_m'])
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
            'physical_integration_qualified':False})
    return graph,report


def bind_component_edges(ordinary,components):
    """Share actual finite EDGE identities before triangulation; no welding.

    Merely coincident points are insufficient. Unmatched interior edge samples
    require a later explicit common-edge subdivision/reconstruction; this
    routine neither snaps nor invents that integration.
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


def build(output):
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


def construct_region(preparation,output):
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


if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--output',type=Path,required=True);p.add_argument('--preparation',type=Path);p.add_argument('--refresh-preparation',type=Path);a=p.parse_args()
    r=refresh_preparation(a.refresh_preparation,a.output)if a.refresh_preparation else construct_region(a.preparation,a.output)if a.preparation else build(a.output)
    print(json.dumps({'native_ready':r['native_ready'],'result':str(a.output)}))
