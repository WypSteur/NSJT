"""Whole exclusion-component semantics before sample1822 terrain fitting.

Source resources and their activation are read only. Connected components are
formed from complete saved finite footprints, never a growing local window.
"""
from pathlib import Path
import argparse,collections,json,re,time,sys,ast
import numpy as np
import shapely
from shapely.geometry import shape,Point
from p40_context import DATA,load,save,sha
from p40r2_scenery import SourceCache
from p40r5_interfaces import active_surface_policy,focused_activation_review
from p40r3_branches import edge_components
from p40r2_ownership import _barycentric
from p40r4_junction import segment_triangle_interval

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
        'disabled_reference':policy['collision_enabled']is False,'raised_props_are_height_authorities':False}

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
    p=argparse.ArgumentParser();p.add_argument('--output',type=Path,required=True);p.add_argument('--boundary',type=Path);a=p.parse_args();print(json.dumps(extract_boundary(a.boundary,a.output)if a.boundary else build(a.output)))
