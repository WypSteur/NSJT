"""Actual recomposed contact queries and finite open-interface diagnostics."""
from pathlib import Path
import argparse,collections,json
import numpy as np
from p40_context import DATA,load,save,sha
from p40r_clearance import TerrainIndex
from p40r2_scenery import SourceCache
from p40r3_contacts import inspect_contacts
from p40r4_junction import segment_triangle_interval,interval_union


def boundary_support(data,edges,excluded_faces=(),tolerance=1e-7):
    """Finite 3D retained collision coverage; never a disabled-object credit.

    Coverage is geometric evidence only. A generated T junction still needs
    indexed conformance; a complete interval does not silently pass topology.
    """
    v=data['vertices'];t=data['triangles'];mask=np.asarray(data['collision_enabled'],bool).copy()
    mask[np.asarray(excluded_faces,int)]=False;ids=np.flatnonzero(mask);index=TerrainIndex(v,t[ids]);rows=[]
    for edge in edges:
        segment=v[list(edge)]
        if np.linalg.norm(segment[1]-segment[0])<=1e-15:
            rows.append({'edge':list(edge),'status':'Degenerate edge; not support','coverage':[]});continue
        hits=[];low=segment.min(0)-tolerance;high=segment.max(0)+tolerance
        for j in index.bounds_candidates(np.array([low,high])):
            q=index.tri[j]
            if np.any(q.min(0)>high)or np.any(q.max(0)<low):continue
            iv=segment_triangle_interval(segment,q,tolerance)
            if iv:hits.append({'face':int(ids[j]),'interval':iv})
        union=interval_union([r['interval']for r in hits])
        rows.append({'edge':[int(x)for x in edge],'world_segment':segment.tolist(),
            'length_m':float(np.linalg.norm(segment[1]-segment[0])),'coverage':union,'support':hits,
            'status':'Finite retained collision support; indexing not established'if union==[[0.,1.]]else'Incomplete finite retained collision support'})
    return rows


def run(geometry,output):
    geometry,output=Path(geometry),Path(output)
    if output.exists():raise ValueError('Fresh verification output required')
    a=dict(np.load(geometry));previous=load(DATA/'p40r3/source_collision_owner01/contacts.json')
    consumers=[r['consumer']for r in previous['consumers']];cache=SourceCache()
    try:
        result=inspect_contacts(a['vertices'],a['triangles'],consumers,cache,
            np.load(DATA/'p40/context01/boundaries.npz')['source_triangles'],collision_enabled=a['collision_enabled'])
    finally:cache.close()
    output.mkdir(parents=True);save(output/'contacts.json',result)
    counts=collections.Counter(r['consumer']for r in result['pairs']if r['generated_collision_enabled']and r['attribution']=='Unresolved new contact extent')
    report={'schema':'nsjt-p40r5-actual-composed-contact-requery/1','geometry':str(geometry),'geometry_sha256':sha(geometry),
        'tool_sha256':sha(Path(__file__)),'consumer_count':len(consumers),'actual_attribution_counts':result['counts'],
        'unresolved_physical_by_consumer':dict(counts),'native_ready':False,
        'limit':'Finite contact attribution, not blanket penetration acceptance or all391 scenery consumers'}
    save(output/'report.json',report);return report


def interfaces(output):
    output=Path(output)
    if output.exists():raise ValueError('Fresh interface inspection required')
    p=DATA/'p40r5/interfaces03/sample1822_geometry.npz';a=dict(np.load(p));r=load(p.parent/'sample1822.json')
    rows=boundary_support(a,[e['edge']for e in r['unqualified_new_free_edges']],r['new_face_indices'])
    report={'schema':'nsjt-p40r5-sample1822-retained-support/1','geometry_sha256':sha(p),'rows':rows,
        'complete_retained_support_edges':sum(q['coverage']==[[0.,1.]]for q in rows),
        'native_ready':False,'scope':'New reference boundary only; source-only support is separately retained in interfaces03'}
    output.mkdir(parents=True);save(output/'report.json',report);return report


if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--output',required=True);p.add_argument('--geometry');p.add_argument('--interfaces',action='store_true');a=p.parse_args()
    print(json.dumps(interfaces(a.output)if a.interfaces else run(a.geometry,a.output)))
