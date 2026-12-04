"""Finite conservative fallback assessment, never historical-playability approval.

Evaluate a concrete isolation cut in replaceable generated terrain. Original
stage assets, Option B sheets and the frozen road remain immutable. A fallback
must actually support the complete new frontier, including its interiors.
"""
from pathlib import Path
import argparse,json
import numpy as np
import shapely
from shapely.geometry import shape,mapping
from p40_context import DATA,load,save,sha
from p40r_clearance import TerrainIndex
from p40r4_junction import segment_triangle_interval,interval_union
from p40r4_roots import _contour
from p40r2_scenery import SourceCache
from p40r3_contacts import collision_facet_ids

def finite_frontier_support(vertices,edges,layers,tolerance=1e-7):
    """All finite intervals must be covered by explicitly typed physical soil."""
    vertices=np.asarray(vertices,float);rows=[];indices=[]
    if not np.isfinite(vertices).all():raise ValueError('Finite generated frontier required')
    for label,q in layers:
        q=np.asarray(q,float)
        if q.shape[1:]!=(3,3)or not np.isfinite(q).all():raise ValueError('Finite physical triangular layer required')
        if len(q):indices.append((label,TerrainIndex(q.reshape(-1,3),np.arange(len(q)*3).reshape(-1,3))))
    for edge in edges:
        segment=vertices[np.asarray(edge,int)];length=float(np.linalg.norm(segment[1]-segment[0]));hits=[]
        if length<=1e-15:raise ValueError('Collapsed frontier is not fallback support')
        bounds=np.array([segment.min(0)-tolerance,segment.max(0)+tolerance])
        for label,index in indices:
            for j in index.bounds_candidates(bounds):
                interval=segment_triangle_interval(segment,index.tri[j],tolerance)
                if interval:hits.append({'layer':label,'facet':int(j),'interval':interval})
        union=interval_union([r['interval']for r in hits])
        rows.append({'edge':[int(i)for i in edge],'segment_m':segment.tolist(),'length_m':length,
            'coverage':union,'supported':union==[[0.,1.]],'support':hits})
    return rows

def cut_frontier(triangles,selected):
    """Only actual selected/retained indexed edges define the isolation cut."""
    t=np.asarray(triangles,int);selected=np.asarray(selected,bool)
    if selected.shape!=(len(t),):raise ValueError('Typed generated face selection required')
    e=np.sort(np.r_[t[:,[0,1]],t[:,[1,2]],t[:,[2,0]]],axis=1);mask=np.tile(selected,3)
    unique,inv,count=np.unique(e,axis=0,return_inverse=True,return_counts=True)
    touched=np.bincount(inv,weights=mask,minlength=len(unique))
    return unique[(touched>0)&(touched<count)]

def evaluate(domain_path,output):
    output=Path(output);domain_path=Path(domain_path)
    if output.exists():raise ValueError('Fresh fallback evidence required')
    priorpath=DATA/'p40r3/coverage_composition03/geometry.npz';prior=dict(np.load(priorpath));v,t=prior['vertices'],prior['triangles']
    doc=load(domain_path);domain=shape(doc['features'][0]['geometry'])if doc.get('type')=='FeatureCollection'else shape(doc.get('geometry',doc))
    root=next(r for r in load(DATA/'p40r4/roots07/root_catalog.json')['regions']if r['consumer'].endswith(':141'))
    cache=SourceCache()
    try:obj=cache.get(root['consumer']);node=obj['triangles'][collision_facet_ids(obj)]
    finally:cache.close()
    root_domain=shapely.union_all(shapely.polygons(node[:,:,:2]));isolation=domain.union(root_domain)
    polys=shapely.polygons(v[t,:2]);selected=shapely.intersects(polys,isolation);front=cut_frontier(t,selected)
    frozenpath=DATA/'p33/landscape03/terrain_geometry.npz';frozen=np.load(frozenpath);foundation=frozen['vertices'][frozen['triangles']]
    sourcepath=DATA/'p40/context01/boundaries.npz';source=np.load(sourcepath)['source_triangles'];ledger=load(DATA/'p40/context01/source_boundary_ledger.json')
    bounds={r['id']:r for r in load(DATA/'p40/context01/source_scene_bounds.json')};physical=[];physical_rows=[];offset=0
    for row in ledger:
        count=row['triangles'];record=bounds[row['id']]
        if record.get('collisionType')=='Visible Mesh Final'and record.get('hidden')is not True:
            physical.append(source[offset:offset+count]);physical_rows.append(row['id'])
        offset+=count
    if offset!=len(source):raise ValueError('Actual source facet ledger mismatch')
    physical=np.concatenate(physical);planepath=DATA/'p40r/inputs01/source_planes.npz';planes=np.load(planepath)['triangles']
    layers=[('frozen_P35R_landscape',foundation),('catalog_physical_ground_road',physical),('OptionB_distinct_sheets',planes)]
    rows=finite_frontier_support(v,front,layers)
    # Full changed R6 seam remains a separate necessary observation, never
    # mistaken for the only possible fallback isolation boundary.
    oldrows=load(DATA/'p40r6/interfaces_audit01/boundary.json')['rows'];required=[r for r in oldrows if r['disposition']in
        ('Introduced unsupported boundary; closure required','Reheighted inherited exterior; closure required')]
    points=np.concatenate([np.array(r['segment_m'])for r in required]);required_edges=np.arange(len(points)).reshape(-1,2)
    seam=finite_frontier_support(points,required_edges,layers)
    roottri=[]
    for label,q in layers:
        ids=shapely.STRtree(shapely.polygons(q[:,:,:2])).query(root_domain,predicate='intersects')
        if len(ids):roottri.append(q[ids])
    contour=_contour(node,np.concatenate(roottri),1e-5)if roottri else {'qualified':False,'contacts':[]}
    original=load(DATA/'p40r3/coverage_composition03/manifest.json');flags={int(c['owner']):c['collisionType']!='None'for c in original['chunks']}
    physical_selected=selected&np.array([flags[int(owner)]for owner in prior['owners']])
    qualified=bool(len(front)and all(r['supported']for r in rows)and contour.get('qualified'))
    output.mkdir(parents=True);np.save(output/'selected_generated_faces.npy',np.flatnonzero(selected));save(output/'frontier.json',rows);save(output/'changed_seam.json',seam)
    save(output/'isolation.geojson',{'type':'Feature','properties':{'role':'Proposed conservative isolation, not accepted'},'geometry':mapping(isolation)})
    save(output/'root_fallback_contour.json',contour)
    report={'schema':'nsjt-p40r7-conservative-isolation-assessment/1','qualified':qualified,'native_ready':False,
        'inputs':{str(p):sha(p)for p in(priorpath,domain_path,frozenpath,sourcepath,planepath,Path(__file__))},
        'selected_generated_faces':int(selected.sum()),'selected_physical_generated_faces':int(physical_selected.sum()),
        'isolation_boundary_edges':len(rows),'unsupported_isolation_edges':sum(not r['supported']for r in rows),
        'unsupported_isolation_length_m':sum(r['length_m']for r in rows if not r['supported']),
        'changed_sample_edges':len(seam),'supported_changed_sample_edges':sum(r['supported']for r in seam),
        'fallback_root_contour_closed':bool(contour.get('qualified')),'physical_catalog_consumers':physical_rows,
        'source_or_frozen_geometry_changed':False,'original_forest_changed':False,'complete_zip_created':False,
        'visibility':'Not promoted. Retaining outside regional mesh does not prove meaningful coverage through this failed cut.',
        'scope':'One actual indexed generated isolation cut plus finite frozen/support layers. Failure rejects this fallback, not all possible mixed reconstructions. Catalog all-LOD physical projections are not proof of native detail selection.',
        'decision':'Use fallback only after complete frontier/root/physical/visibility verification. Otherwise reconstruct the complete semantic terrain and shared finite strip.'}
    save(output/'report.json',report);return report

if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--domain',required=True);p.add_argument('--output',required=True);a=p.parse_args()
    print(json.dumps(evaluate(a.domain,a.output)))
