"""Whole exclusion-component semantics before sample1822 terrain fitting.

Source resources and their activation are read only. Connected components are
formed from complete saved finite footprints, never a growing local window.
"""
from pathlib import Path
import argparse,collections,json,re,time,sys,ast,importlib.util,shutil
import numpy as np
import shapely
from shapely.geometry import shape,Point
from p40_context import DATA,load,save,sha
from p40r2_scenery import SourceCache
from p40r5_interfaces import active_surface_policy,focused_activation_review
from p40r3_branches import edge_components
from p40r2_ownership import _barycentric
from p40r4_junction import segment_triangle_interval
from p40r_clearance import TerrainIndex,classify_contact

def freeze_execution(output):
    """Freeze this execution version and direct local imports before reads."""
    root=Path(__file__).parent;source=Path(__file__);snapshot=Path(output)/'execution_version';snapshot.mkdir()
    files={source}
    for node in ast.walk(ast.parse(source.read_text())):
        if isinstance(node,ast.ImportFrom)and node.module:
            dependency=root/(node.module.split('.')[0]+'.py')
            if dependency.exists():files.add(dependency)
    hashes={}
    for path in sorted(files):
        data=path.read_bytes();(snapshot/path.name).write_bytes(data);hashes[str(path)]=sha(path)
    save(snapshot/'receipt.json',{'timing':'Frozen before semantic input reads or construction','file_sha256':hashes,
        'python':sys.version,'numpy':np.__version__,'shapely':shapely.__version__})
    return hashes[str(source)]

def finite_xy_interval(segment,triangle,tolerance=1e-7):
    """Finite triangle projection support; never an infinite plane control."""
    p=np.asarray(segment,float);q=np.asarray(triangle,float)
    if p.shape!=(2,2)or q.shape!=(3,2)or not np.isfinite(np.r_[p,q]).all():raise ValueError('Finite XY segment/triangle required')
    d=p[1]-p[0];den=d@d
    if den<=1e-30:return None
    poly=shapely.Polygon(q)
    if poly.area<=1e-12:return None
    return segment_triangle_interval(np.c_[p,np.zeros(2)],np.c_[q,np.zeros(3)],tolerance)

def boundary_contract(domain,layers,scope,tolerance=1e-7):
    """Node finite projected boundaries, retaining every distinct XYZ sheet."""
    indexes=[]
    for kind,triangles,identities,hard in layers:
        q=np.asarray(triangles);normal=np.cross(q[:,1]-q[:,0],q[:,2]-q[:,0]);eligible=abs(normal[:,2])>1e-10
        ids=np.flatnonzero(eligible);polys=shapely.polygons(q[ids,:,:2]);indexes.append((kind,q,ids,shapely.STRtree(polys),identities,hard))
    rows=[];component=0
    for poly in polygonal(domain):
        rings=[poly.exterior]+list(poly.interiors)
        for ring_id,ring in enumerate(rings):
            xy=np.asarray(ring.coords)
            for a,b in zip(xy[:-1],xy[1:]):
                segment=np.array([a,b]);d=b-a;length=np.linalg.norm(d)
                if length<=1e-12:continue
                line=shapely.LineString(segment);candidates=[];cuts=[0.,1.]
                for kind,q,ids,tree,identities,hard in indexes:
                    for local in tree.query(line,predicate='dwithin',distance=tolerance):
                        i=int(ids[local]);interval=finite_xy_interval(segment,q[i,:,:2],tolerance)
                        if not interval:continue
                        candidates.append((kind,i,interval,q[i],identities[i],hard))
                        # Noding uses actual finite facet corners/intersections,
                        # never the +/-metric acceptance band. Cutting at the
                        # band limit manufactures long unsupported slivers.
                        projected=q[i,:,:2];u=(projected-a)@d/(length*length)
                        feet=a+u[:,None]*d
                        for parameter,gap in zip(u,np.linalg.norm(projected-feet,axis=1)):
                            if gap<=tolerance and 0<parameter<1:cuts.append(float(parameter))
                        clipped=line.intersection(shapely.Polygon(projected))
                        if not clipped.is_empty:
                            for parameter in((shapely.get_coordinates(clipped)-a)@d/(length*length)):
                                if 0<parameter<1:cuts.append(float(parameter))
                cuts=sorted(set(cuts))
                for start,end in zip(cuts[:-1],cuts[1:]):
                    if (end-start)*length<=tolerance:continue
                    sub=np.array([a+start*d,a+end*d]);mid=(start+end)*.5;supports=[]
                    for kind,i,iv,q,identity,hard in candidates:
                        if iv[0]<=mid<=iv[1]:supports.append({'kind':kind,'identity':identity,'hard':hard,'height_endpoints_m':_barycentric(sub,q).tolist()})
                    groups=[]
                    for support in supports:
                        z=np.array(support['height_endpoints_m']);group=next((g for g in groups if np.max(abs(np.array(g['height_endpoints_m'])-z))<=tolerance),None)
                        if group is None:groups.append({'height_endpoints_m':z.tolist(),'supports':[support]})
                        else:group['supports'].append(support)
                    hardgroups=[g for g in groups if any(s['hard']for s in g['supports'])]
                    onscope=shapely.LineString(sub).difference(scope.boundary.buffer(tolerance)).length<=tolerance
                    status='Multiple finite physical sheets; branch selection required'if len(hardgroups)>1 else'Unique finite physical height branch'if len(hardgroups)==1 else'Generated neighbor; releasable shared interface'if groups else'Authored landscape perimeter'if onscope else'Unsupported finite boundary'
                    rows.append({'component':component,'ring':ring_id,'xy_m':sub.tolist(),'length_m':float((end-start)*length),'ownership':status,'on_authored_perimeter':bool(onscope),'branches':groups})
        component+=1
    return rows

def extract_boundary(nomination,output):
    nomination=Path(nomination);output=Path(output);output.mkdir(parents=True,exist_ok=False)
    version=freeze_execution(output)
    domain=shape(load(nomination/'authored_omitted_nomination.geojson'));scope=shape(load(nomination/'authored_scope.geojson'))
    semantics=load(nomination/'source_semantics.json');source=np.load(DATA/'p40/context01/boundaries.npz')['source_triangles']
    take=np.concatenate([np.arange(*r['global_facet_range'])for r in semantics if r['physical_authority']]);identities=[int(i)for i in take]
    a=np.load(BASELINE);q=a['vertices'][a['triangles']]
    frozenpath=DATA/'p33/engineering03/haruna_akagi_3_7500_3301/geometry.npz';f=np.load(frozenpath);r=f['vertices'][f['triangles']]
    normal=np.cross(r[:,1]-r[:,0],r[:,2]-r[:,0]);up=np.flatnonzero(normal[:,2]>.9*np.linalg.norm(normal,axis=1))
    layers=[('active_original_ground_or_road',source[take],identities,True),('frozen_road_top',r[up],[int(i)for i in up],True),
            ('generated_neighbor',q,[int(i)for i in range(len(q))],False)]
    rows=boundary_contract(domain,layers,scope)
    counts=collections.Counter(r['ownership']for r in rows);lengths=collections.Counter()
    for row in rows:lengths[row['ownership']]+=row['length_m']
    report={'schema':'nsjt-p40r7-finite-semantic-boundary/1','nomination':str(nomination),'nomination_sha256':sha(nomination/'authored_omitted_nomination.geojson'),
        'nomination_area_m2':domain.area,'finite_noded_edges':len(rows),'ownership_counts':dict(counts),'ownership_lengths_m':dict(lengths),
        'qualified':False,'native_ready':False,'solver_started':False,'meaning':'All distinct finite height branches retained; no implicit min/max selection or scalar merge. Generated boundary is releasable.',
        'tool_sha256':version}
    save(output/'boundary.json',{'report':report,'rows':rows});save(output/'domain.json',report)
    np.savez_compressed(output/'boundary_xy.npz',segments=np.array([r['xy_m']for r in rows]),components=np.array([r['component']for r in rows]))
    return report

BASELINE=DATA/'p40r3/coverage_composition03/geometry.npz'

def polygonal(geometry):
    return [p for p in shapely.get_parts(geometry)if p.geom_type=='Polygon'and p.area>1e-8]

def component_at(geometry,witness):
    """Return the complete finite polygon(s) intersecting actual witness area."""
    return shapely.union_all([p for p in polygonal(geometry)if p.intersection(witness).area>1e-8])

def authored_scope():
    """The actual saved builder coverage, including its recorded 81mm moat."""
    path=DATA/'p40r/visibility_seed03/adaptivecoverage.geojson';record=load(path)
    coverage=shape(record['geometry']if record.get('type')=='Feature'else record)
    config=load(DATA/'p40r/terrain_seed05/manifest.json')['config']
    return coverage.buffer(config['close_previous_construction_moat_m']),path

def classify_source(record,names):
    policy=active_surface_policy(record,map_activation_reviewed=True)
    ground=any(re.search(r'(?:_ground_|_mountain[a-z]?_)',Path(n).name,re.I)for n in names)
    road=any(re.search(r'_road[a-z]?_',Path(n).name,re.I)for n in names)
    return {'physical_authority':bool(policy['collision_enabled']and(ground or road)),
        'semantic_role':'ground_or_mountain'if ground else'road'if road else'non_ground_obstacle',
        'serialized_policy':policy,'visible_function':'Unknown: serialized render flag alone does not establish native visual ownership',
        'disabled_reference':policy['collision_enabled']is False and policy['render_enabled']is False,
        'nonphysical_design_reference':policy['collision_enabled']is False,'raised_props_are_height_authorities':False}

def clipped_reference_parts(triangle,scope):
    """Clip a real 3D facet by the authored vertical footprint, walls included."""
    q=np.asarray(triangle,float);normal=np.cross(q[1]-q[0],q[2]-q[0])
    if np.linalg.norm(normal)<=1e-12:raise ValueError('Degenerate original design reference')
    if normal[2]!=0.:
        cut=shapely.Polygon(q[:,:2]).intersection(scope);out=[]
        for poly in polygonal(cut):
            for tr in shapely.get_parts(shapely.constrained_delaunay_triangles(poly)):
                xy=np.asarray(tr.exterior.coords)[:3];xyz=np.c_[xy,_barycentric(xy,q)]
                if np.cross(xyz[1]-xyz[0],xyz[2]-xyz[0])@normal<0:xyz=xyz[::-1]
                out.append(xyz)
        return out
    distances=np.linalg.norm(q[:,None,:2]-q[None,:,:2],axis=2);a,b=np.unravel_index(np.argmax(distances),distances.shape)
    origin=q[a,:2];axis=q[b,:2]-origin;axis/=np.linalg.norm(axis);station=(q[:,:2]-origin)@axis
    line=shapely.LineString([origin+station.min()*axis,origin+station.max()*axis]);cut=line.intersection(scope);uv=shapely.Polygon(np.c_[station,q[:,2]]);out=[]
    for part in shapely.get_parts(cut):
        if part.geom_type!='LineString'or part.length<=1e-12:continue
        stations=(np.asarray(part.coords)-origin)@axis;lo,hi=stations.min(),stations.max()
        clipped=uv.intersection(shapely.box(lo,q[:,2].min()-1.,hi,q[:,2].max()+1.))
        for poly in polygonal(clipped):
            for tr in shapely.get_parts(shapely.constrained_delaunay_triangles(poly)):
                sz=np.asarray(tr.exterior.coords)[:3];xyz=np.c_[origin+sz[:,0,None]*axis,sz[:,1]]
                if np.cross(xyz[1]-xyz[0],xyz[2]-xyz[0])@normal<0:xyz=xyz[::-1]
                out.append(xyz)
    return out

def construct_reference(nomination,output,joint):
    """One actual complete, explicitly branched generated design candidate.

    The nonphysical source geometry is a fitting/design input only. Physical
    support is requeried against active original facets and actual fitted soil.
    No activation, collision ownership or source equivalence is inherited.
    """
    nomination=Path(nomination);joint=Path(joint);output=Path(output);output.mkdir(parents=True,exist_ok=False);version=freeze_execution(output)
    helperpath=DATA/'p40r7/joint04/execution_version.py';helperhash='1037d146d0ba7a49773894ad5a84153f397fa9767d3387e8179a8fbff1c3dc8e'
    if sha(helperpath)!=helperhash:raise ValueError('Frozen shared mesh helper changed')
    helpercopy=output/'execution_version/shared_mesh.py';shutil.copyfile(helperpath,helpercopy)
    spec=importlib.util.spec_from_file_location('p40r7_domain_shared_mesh',helpercopy);helper=importlib.util.module_from_spec(spec);spec.loader.exec_module(helper)
    inputs=[nomination/'source_semantics.json',nomination/'authored_scope.geojson',DATA/'p40/context01/boundaries.npz',joint,helperpath]
    save(output/'execution_inputs.json',{'inputs':{str(p):sha(p)for p in inputs},'tool_sha256':version,'frozen_shared_helper_sha256':helperhash})
    scope=shape(load(nomination/'authored_scope.geojson'));semantics=load(nomination/'source_semantics.json');source=np.load(DATA/'p40/context01/boundaries.npz')['source_triangles']
    disabled=np.concatenate([np.arange(*r['global_facet_range'])for r in semantics if r['disabled_reference']]);labels=edge_components(source[disabled])
    reference_ids=[43757,44439,44440,44741,44742];chosen={int(labels[np.flatnonzero(disabled==i)[0]])for i in reference_ids}
    selected=disabled[np.isin(labels,list(chosen))];cache=SourceCache();parts=[]
    try:
        for row in semantics:
            lo,hi=row['global_facet_range'];ids=selected[(selected>=lo)&(selected<hi)]
            if not len(ids):continue
            obj=cache.get(row['consumer'])
            if not np.array_equal(obj['triangles'],source[lo:hi]):raise ValueError('Saved source ordinals differ from exact metadata geometry')
            parts.append({'consumer':row['consumer'],'references':ids.tolist(),'source_record_policy':row['serialized_policy'],
                'declared_parts':obj['metadata']['geometry_parts'],'native_active_detail':'Unknown; this candidate does not assume original activation'})
        save(output/'reference_components.json',{'references':reference_ids,'selected_source_facets':selected.tolist(),'source_facet_count':len(selected),'source_consumers':parts})
        # Exact source anchors precede all derivative clip points. The existing
        # shared numerical registry is complete-link and never chains welds.
        anchors=np.unique(source[selected].reshape(-1,3),axis=0);pool=helper.RoundoffPool(anchors)
        faces=[];parents=[];clip_account=[]
        for i in selected:
            triangles=clipped_reference_parts(source[i],scope);start=len(faces)
            for tri in triangles:faces.append([pool.point(p)for p in tri]);parents.append(int(i))
            clip_account.append({'source_facet':int(i),'clipped_generated_faces':len(faces)-start,'disposition':'Outside authored scope'if start==len(faces)else'Explicit generated design reference, physical clearance not established'})
        v=np.asarray(pool.points);t=np.asarray(faces,int);parents=np.asarray(parents,int)
        # Canonicalize exact duplicate coverage explicitly, retaining every
        # original parent identity in the receipt. No nonzero cell is deleted.
        canonical=np.sort(t,axis=1);_,keep,inverse,counts=np.unique(canonical,axis=0,return_index=True,return_inverse=True,return_counts=True)
        duplicates=[{'kept_face':int(keep[g]),'source_facets':parents[inverse==g].tolist()}for g in np.flatnonzero(counts>1)]
        keep=np.sort(keep);t=t[keep];parents=parents[keep]
        if any(len(set(f))<3 for f in t):raise ValueError('Shared reference clipping collapsed a finite cell')
        incidence=helper.edge_incidence(t);normal=np.cross(v[t[:,1]]-v[t[:,0]],v[t[:,2]]-v[t[:,0]]);norm=normal/np.linalg.norm(normal,axis=1)[:,None]
        protected=set()
        for edge,linked in incidence.items():
            if len(linked)!=2 or abs(norm[linked[0]]@norm[linked[1]])<1-1e-12:protected.add(edge)
        np.savez_compressed(output/'raw_patch.npz',vertices=v,triangles=t,reference_parent=parents,collision_enabled=np.ones(len(t),bool))
        remeshed,proof=helper.remesh_small_cells(v,t,protected);save(output/'simplification.json',proof)
        # All original 3D sheet boundaries and noncoplanar creases are retained.
        t=remeshed;np.savez_compressed(output/'candidate_patch.npz',vertices=v,triangles=t,collision_enabled=np.ones(len(t),bool),
            owners=np.zeros(len(t),int),roles=np.full(len(t),8,int),input_triangle=np.full(len(t),-1,int),parent_triangle=np.full(len(t),-1,int))
        save(output/'clipping.json',{'facets':clip_account,'exact_duplicate_coverage':duplicates,'original_source_changed':False,
            'maximum_numeric_identity_m':pool.maximum_identified_distance,'protected_reference_creases_and_boundary_edges':len(protected)})
        serial=[];tiles=np.floor(v[t].mean(1)[:,:2]/512).astype(int)
        for cell in np.unique(tiles,axis=0):
            ids=np.flatnonzero(np.all(tiles==cell,axis=1))
            try:check,raw,stress,used=helper.serializer_check(v,t[ids],label='p40r7_domain_'+str(len(serial)))
            except ValueError as error:check={'qualified':False,'error':str(error),'facets':len(ids)}
            serial.append({'cell':cell.tolist(),**check})
        save(output/'serialization.json',serial)
        prior=dict(np.load(joint));ri=TerrainIndex(prior['vertices'],prior['triangles'][prior['collision_enabled']]);physical_ids=np.concatenate([np.arange(*r['global_facet_range'])for r in semantics if r['physical_authority']]);q=source[physical_ids]
        si=TerrainIndex(q.reshape(-1,3),np.arange(len(q)*3).reshape(-1,3));edge_rows=[];incidence=helper.edge_incidence(t)
        for edge,linked in incidence.items():
            if len(linked)!=1:continue
            segment=v[list(edge)];bounds=np.array([segment.min(0)-1e-7,segment.max(0)+1e-7]);hits=[]
            for label,index in [('active_source',si),('actual_joint_fitted_generated',ri)]:
                for j in index.bounds_candidates(bounds):
                    iv=segment_triangle_interval(segment,index.tri[j])
                    if iv:hits.append({'layer':label,'facet':int(physical_ids[j])if label=='active_source'else int(j),'interval':iv})
            from p40r4_junction import interval_union
            union=interval_union([r['interval']for r in hits]);line=shapely.LineString(segment[:,:2]);perimeter=line.difference(scope.boundary.buffer(1e-7)).length<=1e-7
            edge_rows.append({'edge':list(edge),'segment_m':segment.tolist(),'length_m':float(np.linalg.norm(segment[1]-segment[0])),
                'supported':union==[[0.,1.]],'support':hits,'coverage':union,'authored_outer_perimeter':bool(perimeter)})
        save(output/'boundary.json',edge_rows)
        contacts=ri.compare_triangles(v[t],include_all_pairs=True,burial_screen=False);critical=[]
        for ni,oi in contacts['all_contact_pairs']:
            d=classify_contact(v[t[ni]],ri.tri[oi])
            if d['classification']in('transverse interior/interior crossing','coplanar positive-area overlap'):critical.append({'new_face':ni,'retained_local_face':oi,**d})
        save(output/'retained_contacts.json',{'critical':critical,'actual_pair_count':len(contacts['all_contact_pairs'])})
        result={'schema':'nsjt-p40r7-complete-branched-reference-construction/1','qualified':False,'native_ready':False,
            'input_reference_facets':len(selected),'generated_facets':len(t),'global_candidate_triangle_upper_bound':len(t)+len(prior['triangles']),
            'within_existing_600k_budget':len(t)+len(prior['triangles'])<=600000,'finite_boundary_edges':len(edge_rows),
            'unsupported_interior_edges':sum(not r['supported']and not r['authored_outer_perimeter']for r in edge_rows),
            'unsupported_interior_length_m':sum(r['length_m']for r in edge_rows if not r['supported']and not r['authored_outer_perimeter']),
            'retained_critical_contacts':len(critical),'simplification_passed':bool(proof['qualified']),
            'serialization_passed':all(r['qualified']for r in serial),'source_or_road_changed':False,'fitted_joint_input':str(joint),
            'candidate_geometry':str(output/'candidate_patch.npz'),'tool_sha256':version,
            'design_scope':'Actual generated replacement on complete finite nonphysical reference component, clipped to immutable authored scope. Source activation is not inherited. Source/Forest/road clearance and visible function remain mandatory.'}
        save(output/'construction.json',result);return result
    finally:cache.close()

def build(output):
    output=Path(output);output.mkdir(parents=True,exist_ok=False);started=time.perf_counter()
    version=freeze_execution(output)
    context=DATA/'p40/context01';ledger=load(context/'source_boundary_ledger.json');s=np.load(context/'boundaries.npz')['source_triangles']
    sample=shapely.union_all(shapely.polygons(s[[43757,44741,44742],:,:2]));cache=SourceCache();parts=[];physical=[];disabled=[];rows=[];offset=0
    try:
        activation=focused_activation_review(cache)
        for row in ledger:
            count=row.get('triangles',0)
            if not count:continue
            tri=s[offset:offset+count];begin=offset;offset+=count
            if len(tri)!=count:raise ValueError('Saved whole-source ordinals do not match ledger')
            polys=shapely.polygons(tri[:,:,:2]);footprint=shapely.union_all(polys[shapely.area(polys)>1e-8]);parts.append(footprint)
            semantic=classify_source(cache.scene[row['id']]['record'],row['source_names'])
            if semantic['physical_authority']:physical.append(footprint)
            if semantic['disabled_reference']:disabled.append(footprint)
            rows.append({'consumer':row['id'],'global_facet_range':[begin,offset],'area_m2':footprint.area,'bounds':list(footprint.bounds)if not footprint.is_empty else None,
                'sample_intersection_m2':footprint.intersection(sample).area,**semantic})
        if offset!=len(s):raise ValueError('Unowned saved source facets')
        allsource=shapely.union_all(parts);active=shapely.union_all(physical);inactive=shapely.union_all(disabled)
        save(output/'source_semantics.json',rows);save(output/'activation.json',activation)
        sourcecomponent=component_at(allsource,sample)
        inactivecomponent=component_at(inactive.difference(active),sample)
        save(output/'source_component.geojson',json.loads(shapely.to_geojson(sourcecomponent)));save(output/'inactive_component.geojson',json.loads(shapely.to_geojson(inactivecomponent)))
        text={'source_component_area_m2':sourcecomponent.area,'inactive_minus_physical_component_area_m2':inactivecomponent.area,
            'source_component_bounds':list(sourcecomponent.bounds),'inactive_component_bounds':list(inactivecomponent.bounds),
            'whole_source_consumers':len(rows),'source_policy_ignores_activation':True,'phase':'Complete finite source semantics extracted; generated/plane ownership next'}
        save(output/'phase01.json',text);print(json.dumps(text),flush=True)
        a=np.load(BASELINE);v,t=a['vertices'],a['triangles'];generated=shapely.union_all(shapely.polygons(v[t,:2]))
        planes=np.load(DATA/'p40r/inputs01/source_planes.npz')['triangles'];planefootprint=shapely.union_all(shapely.polygons(planes[:,:,:2]))
        frozen=np.load(DATA/'p33/engineering03/haruna_akagi_3_7500_3301/geometry.npz');rq=frozen['vertices'][frozen['triangles']]
        normal=np.cross(rq[:,1]-rq[:,0],rq[:,2]-rq[:,0]);up=rq[normal[:,2]>.9*np.linalg.norm(normal,axis=1)]
        road=shapely.union_all(shapely.polygons(up[:,:,:2]))
        omitted=allsource.difference(active.union(generated).union(road))
        component=component_at(omitted,sample)
        # Planes are a separate owned sheet. Record their projection explicitly;
        # never use it to remove an upper-soil branch without 3D attribution.
        plane_overlap=component.intersection(planefootprint)
        save(output/'omitted_component.geojson',json.loads(shapely.to_geojson(component)))
        save(output/'plane_projection_overlap.geojson',json.loads(shapely.to_geojson(plane_overlap)))
        save(output/'generated_footprint.geojson',json.loads(shapely.to_geojson(generated)))
        save(output/'active_ground_footprint.geojson',json.loads(shapely.to_geojson(active)))
        save(output/'frozen_road_top_footprint.geojson',json.loads(shapely.to_geojson(road)))
        scope,scopepath=authored_scope();required_nomination=component_at(omitted.intersection(scope),sample)
        save(output/'authored_scope.geojson',json.loads(shapely.to_geojson(scope)))
        save(output/'authored_omitted_nomination.geojson',json.loads(shapely.to_geojson(required_nomination)))
        labels=edge_components(s);reference_ids=[43757,44439,44440,44741,44742]
        branches=[]
        for label in sorted(set(int(labels[i])for i in reference_ids)):
            ids=np.flatnonzero(labels==label);tri=s[ids];fp=shapely.union_all(shapely.polygons(tri[:,:,:2]))
            consumers=[r['consumer']for r in rows if any(r['global_facet_range'][0]<=i<r['global_facet_range'][1]for i in ids)]
            branches.append({'label':label,'references':[i for i in reference_ids if labels[i]==label],
                'source_facets':ids.tolist(),'source_consumers':consumers,'facets':len(ids),'bounds_xyz_m':[tri.min((0,1)).tolist(),tri.max((0,1)).tolist()],
                'projected_area_m2':fp.area,'within_authored_scope_m2':fp.intersection(scope).area,
                'positive_projected_overlap_with_current_generated_m2':fp.intersection(generated).area,
                'meaning':'Exact XYZ edge-connected authored reference; physical/visible activation remains per consumer. Connectivity is not a single-valued soil proof.'})
        save(output/'reference_3d_branches.json',branches)
        np.savez_compressed(output/'source_3d_components.npz',labels=labels)
        result={**text,'phase':'Whole projected exclusions and exact3D reference branches extracted; ownership nomination only',
            'omitted_component_area_m2':component.area,'omitted_component_bounds':list(component.bounds),
            'component_count':len(polygonal(component)),'boundary_length_m':component.length,
            'option_b_projection_overlap_m2':plane_overlap.area,'input_geometry':str(BASELINE),'input_sha256':sha(BASELINE),
            'source_exclusion_area_m2':allsource.area,'physical_source_projection_area_m2':active.area,
            'authored_omitted_nomination_area_m2':required_nomination.area,'authored_omitted_nomination_bounds':list(required_nomination.bounds),
            'authored_omitted_components':[{'area_m2':p.area,'bounds':list(p.bounds),'boundary_m':p.length,'touches_authored_scope_boundary':p.distance(scope.boundary)<=1e-7}for p in polygonal(required_nomination)],
            'authored_scope_path':str(scopepath),'authored_scope_sha256':sha(scopepath),'projected_ownership_scope':'Nomination only: projecting all active lower sheets away does not prove absence of required upper soil.',
            'whole_exclusion_union_error_m2':allsource.symmetric_difference(shape(load(context/'context.json')['protected_exclusions'])).area,
            'qualified':False,'native_ready':False,'tool_sha256':version,'elapsed_seconds':time.perf_counter()-started}
        save(output/'domain.json',result)
        np.savez_compressed(output/'source_ownership.npz',global_ranges=np.array([r['global_facet_range']for r in rows]),physical=np.array([r['physical_authority']for r in rows]))
        return result
    finally:cache.close()

if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--output',type=Path,required=True);p.add_argument('--boundary',type=Path);p.add_argument('--construct',type=Path);p.add_argument('--joint',type=Path,default=DATA/'p40r7/joint04/geometry.npz');a=p.parse_args();print(json.dumps(construct_reference(a.construct,a.output,a.joint)if a.construct else extract_boundary(a.boundary,a.output)if a.boundary else build(a.output)))
