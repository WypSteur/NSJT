"""Source-qualified local contact attribution and conservative surface ownership.

All queries use actual serialized facets.  Matching an original contact requires
coverage of the *whole new segment*, not merely nearby endpoints or the presence
of an original contact on the same consumer. No source or Forest edit is made.
"""
from __future__ import annotations
import argparse, collections, itertools, json
from pathlib import Path
import numpy as np
import shapely
from p40r2_scenery import SourceCache, CRITICAL, coplanar_collision_ownership
from p40r_clearance import DATA, TerrainIndex, classify_contact, contact_points, load, save, sha


def segment_coverage(witnesses, controls, tolerance=1e-5):
    """Prove a complete noncoplanar contact segment lies on original curves.

    Controls are actual source/source contact witness arrays. Only collinear
    portions within the absolute 3D tolerance count. Disjoint matching endpoint
    controls cannot conceal an uncovered segment between them.
    """
    points=np.unique(np.asarray(witnesses,float).reshape(-1,3),axis=0)
    if not len(points):return {'covered':False,'reason':'No stable witness','uncovered_length_m':None}
    if not np.isfinite(points).all():raise ValueError('Nonfinite contact witnesses')
    if not np.isfinite(tolerance)or tolerance<=0:raise ValueError('Finite positive absolute tolerance required')
    controls=[np.asarray(curve,float).reshape(-1,3)for curve in controls]
    if any(not curve.size or not np.isfinite(curve).all()for curve in controls):raise ValueError('Nonempty finite source-control witnesses required')
    if len(points)==1:
        distances=[]
        for curve in controls:
            curve=np.asarray(curve,float).reshape(-1,3)
            for a,b in itertools.combinations(curve,2):
                d=b-a;den=d@d;u=np.clip((points[0]-a)@d/den,0,1)if den else 0.
                distances.append(np.linalg.norm(points[0]-a-u*d))
            if len(curve)==1:distances.append(np.linalg.norm(points[0]-curve[0]))
        return {'covered':bool(distances and min(distances)<=tolerance),'segment_length_m':0.,'uncovered_length_m':0. if distances and min(distances)<=tolerance else None}
    a,b=max(itertools.combinations(points,2),key=lambda p:np.linalg.norm(p[1]-p[0]));length=float(np.linalg.norm(b-a));direction=(b-a)/length
    if np.max(np.linalg.norm(np.cross(points-a,direction),axis=1))>tolerance:
        return {'covered':False,'reason':'Nonlinear/coplanar witness requires area ownership, not a segment waiver','uncovered_length_m':None}
    intervals=[]
    for curve in controls:
        curve=np.asarray(curve,float).reshape(-1,3)
        if not np.isfinite(curve).all():raise ValueError('Nonfinite source-control witnesses')
        # A same-facet source-native contact can be an actual coplanar area,
        # not just a curve. Its convex polygon owns any contained subsegment.
        if len(curve)>=3:
            normals=[np.cross(q-p,r-p)for p,q,r in itertools.combinations(curve,3)]
            normal=max(normals,key=np.linalg.norm)
            if np.linalg.norm(normal)>1e-8:
                normal/=np.linalg.norm(normal);keep=[j for j in range(3)if j!=int(np.argmax(abs(normal)))]
                if max(abs((a-curve[0])@normal),abs((b-curve[0])@normal))<=tolerance:
                    polygon=shapely.MultiPoint(curve[:,keep]).convex_hull
                    line=shapely.LineString([a[keep],b[keep]])
                    overlap=line.intersection(polygon.buffer(tolerance*float(max(abs(normal)))))
                    delta=direction[keep];den=delta@delta
                    if den>1e-20:
                        for piece in shapely.get_parts(overlap):
                            coordinates=shapely.get_coordinates(piece)
                            if len(coordinates):
                                stations=(coordinates-a[keep])@delta/den
                                intervals.append((max(0.,float(stations.min())),min(length,float(stations.max()))))
                continue
        for p,q in itertools.combinations(curve,2):
            xp,xq=float((p-a)@direction),float((q-a)@direction)
            if abs(xq-xp)<1e-15:continue
            lo,hi=max(0.,min(xp,xq)),min(length,max(xp,xq))
            if hi<lo:continue
            # Inspect only the relevant subsegment. A long original curve may
            # diverge outside this new finite contact without changing whether
            # the entire finite current segment is source-native.
            pp=p+(q-p)*((lo-xp)/(xq-xp));qq=p+(q-p)*((hi-xp)/(xq-xp))
            if max(np.linalg.norm(np.cross(pp-a,direction)),np.linalg.norm(np.cross(qq-a,direction)))>tolerance:continue
            intervals.append((lo,hi))
    cursor=0.;uncovered=0.;pieces=[]
    for lo,hi in sorted(intervals):
        if lo>cursor+tolerance:uncovered+=lo-cursor;pieces.append([cursor,lo])
        cursor=max(cursor,hi)
    if cursor<length-tolerance:uncovered+=length-cursor;pieces.append([cursor,length])
    return {'covered':uncovered<=tolerance,'segment_length_m':length,'uncovered_length_m':uncovered,'uncovered_parameter_intervals_m':pieces,'tolerance_m':tolerance}


def collision_facet_ids(source):
    """Forest colmesh nodes stay distinct from all render/LOD/alpha cards."""
    if source['kind']!='original_forest':return np.arange(len(source['triangles']),dtype=int)
    ids=[]
    for part in source['metadata']['geometry_parts']:
        if any(str(n).lower().startswith('colmesh')for n in part['node_path']):
            ids.extend(range(part['first_triangle'],part['first_triangle']+part['count']))
    return np.asarray(ids,int)


def inspect_contacts(vertices, triangles, consumers, sources, source_ground,
                     tolerance=1e-5, include_render_details=False,collision_enabled=None):
    """Requery arbitrary final geometry; no retained seed face IDs are reused."""
    index=TerrainIndex(vertices,triangles)
    enabled=None if collision_enabled is None else np.asarray(collision_enabled,bool)
    if enabled is not None and len(enabled)!=len(triangles):raise ValueError('Collision ledger length mismatch')
    original=TerrainIndex(np.asarray(source_ground).reshape(-1,3),np.arange(len(source_ground)*3).reshape(-1,3))
    records=[];summaries=[]
    for consumer in sorted(consumers):
        source=sources.get(consumer);facets=source['triangles'];ids=collision_facet_ids(source)
        if include_render_details:ids=np.arange(len(facets))
        found=index.compare_triangles(facets[ids],include_all_pairs=True,burial_screen=False)
        controls=collections.defaultdict(list);source_contacts=collections.Counter()
        critical_facets=sorted({int(ids[si])for si,gi in found['all_contact_pairs'] if classify_contact(facets[ids[si]],index.tri[gi])['classification']in CRITICAL})
        if critical_facets:
            reference=original.compare_triangles(facets[critical_facets],include_all_pairs=True,burial_screen=False)
            for si,gi in reference['all_contact_pairs']:
                detail=classify_contact(facets[critical_facets[si]],original.tri[gi]);source_contacts[detail['classification']]+=1
                if detail.get('witnesses'):controls[critical_facets[si]].append(contact_points(facets[critical_facets[si]],original.tri[gi]))
        count=collections.Counter();max_root=None
        for si,gi in found['all_contact_pairs']:
            si=int(ids[si]);detail=classify_contact(facets[si],index.tri[gi]);classification=detail['classification'];witnesses=detail.get('witnesses',[])
            part=next((p for p in source['metadata']['geometry_parts']if p['first_triangle']<=si<p['first_triangle']+p['count']),{})
            normal=np.cross(facets[si,1]-facets[si,0],facets[si,2]-facets[si,0]);normal/=np.linalg.norm(normal)
            attribution='Boundary contact; not a positive-area/interior penetration'
            coverage=None
            if classification=='transverse interior/interior crossing':
                coverage=segment_coverage(witnesses,controls[si],tolerance)
                attribution='Source-native same-facet contact segment'if coverage['covered']else'Unresolved new contact extent'
            elif classification=='coplanar positive-area overlap':attribution='Requires exact source-owned area disposition'
            elif classification=='SAT contact without stable point witness':attribution='Numerically unstable; unresolved'
            root_height=None
            if source['kind']=='original_forest'and witnesses:
                r=source['record'];local=(np.asarray(witnesses)-r['pos'])@np.linalg.inv(np.asarray(r['rotationMatrix']).reshape(3,3));root_height=float(local[:,2].max());max_root=max(root_height,max_root)if max_root is not None else root_height
            count[attribution]+=1
            records.append({'consumer':consumer,'kind':source['kind'],'source_facet':si,'generated_face':int(gi),'source_node_path':part.get('node_path'),
                'source_normal':normal.tolist(),'source_near_horizontal':bool(abs(normal[2])>=.8),'classification':classification,'attribution':attribution,
                'contact':detail,'same_facet_source_segment_coverage':coverage,'maximum_contact_local_up_m':root_height,
                'generated_collision_enabled':bool(enabled[gi])if enabled is not None else None,
                'source_shape':source['shape'],'source_collisionType':source['record'].get('collisionType','omitted'),
                'source_geometry_changed':False})
        summaries.append({'consumer':consumer,'source_kind':source['kind'],'actual_source_facets_queried':len(ids),'source_ground_control_counts':dict(source_contacts),
            'current_attribution_counts':dict(count),'maximum_contact_local_up_m':max_root,'active_native_detail_and_physics':'Unknown; offline exact geometric attribution only'})
    return {'schema':'nsjt-p40r3-source-contact-attribution/1','consumers':summaries,'pairs':records,
        'counts':dict(collections.Counter(p['attribution']for p in records)),'source_geometry_and_placements_changed':False,
        'gate':'Source-native contact is an exact local geometric control, not a blanket consumer exemption or native physical acceptance.'}


def reuse_coplanar_owner(vertices,triangles,sources,collision_enabled=None):
    """Reapply owner08 by geometric premises; never copy old face ordinals."""
    return coplanar_collision_ownership(vertices,triangles,sources,['p24_akina_e4e9712cbb408139ee92'],collision_enabled)


def source_owned_removal(vertices,triangles,remove_faces,source_triangles,
                         source_branch_id,source_collision_verified,
                         seam_tolerance=1e-5):
    """Remove a generated patch only if immutable source physically fills it.

    Required evidence: a caller-qualified source branch/collider, complete finite
    projected coverage, and every new boundary segment on that branch in 3D.
    A source surface merely below the patch cannot qualify a mismatched rim.
    Rejected attempts return the unchanged terrain, never a partial hole. This
    deliberately conservative whole-facet operation needs no source edits or
    collision disabling. Refinement/conforming cuts must precede it if needed.
    """
    v=np.asarray(vertices,float);t=np.asarray(triangles,int);src=np.asarray(source_triangles,float)
    if not np.isfinite(seam_tolerance)or seam_tolerance<=0:raise ValueError('Finite positive seam tolerance required')
    if not np.isfinite(v).all():raise ValueError('Finite generated vertices required')
    ids=np.unique(np.asarray(remove_faces,int))
    if not source_branch_id or not source_collision_verified:raise ValueError('Explicit qualified physical source branch required')
    if not len(ids)or np.any(ids<0)or np.any(ids>=len(t)):raise ValueError('Explicit existing generated patch required')
    if src.ndim!=3 or src.shape[1:]!=(3,3)or not np.isfinite(src).all():raise ValueError('Finite actual source triangles required')
    source_polys=shapely.polygons(src[:,:,:2]);source_union=shapely.union_all(source_polys)
    patch=shapely.union_all(shapely.polygons(v[t[ids],:2]));unsupported=float(patch.difference(source_union).area)
    edge=np.sort(np.concatenate([t[ids][:,[0,1]],t[ids][:,[1,2]],t[ids][:,[2,0]]]),axis=1);edges,counts=np.unique(edge,axis=0,return_counts=True);rim=edges[counts==1]
    tree=shapely.STRtree(source_polys);failed=[];covered=[]
    for pair in rim:
        points=v[pair];candidates=tree.query(shapely.LineString(points[:,:2]),predicate='dwithin',distance=seam_tolerance)
        result=segment_coverage(points,[src[j]for j in candidates],seam_tolerance)
        (covered if result['covered']else failed).append({'vertex_ids':pair.tolist(),'world_segment_m':points.tolist(),**result})
    accepted=unsupported<=1e-10 and not failed and len(rim)>0
    keep=np.ones(len(t),bool)
    if accepted:keep[ids]=False
    report={'source_branch':source_branch_id,'source_collision_verified':True,'requested_faces':ids.tolist(),'projected_patch_area_m2':float(patch.area),
        'unsupported_projected_area_m2':unsupported,'boundary_segments':len(rim),'qualified_boundary_segments':len(covered),'failed_boundaries':failed,
        'applied':accepted,'generated_faces_removed':int((~keep).sum()),'source_changed':False,'collision_disabled':False,
        'status':'Generated patch removed; actual source owns its area and rim'if accepted else'Rejected source-ownership removal: finite coverage or 3D rim not established',
        'native_contact':'Unknown; static source-owned composition only'}
    return {'vertices':v.copy(),'triangles':t[keep].copy(),'parent_triangle':np.flatnonzero(keep),'report':report}


def build(output,terrain=None):
    output=Path(output);terrain=Path(terrain or DATA/'p40r2/layered_ownership03/unified_geometry.npz')
    if output.exists():raise ValueError('Fresh contact evidence output required')
    priorities=load(DATA/'p40r2/scenery_region_priority02/regions.json')
    consumers=sorted({r['consumer']for r in priorities if r['priority_class']in {'declared_forest_collision_node_candidate','explicit_source_collision_candidate','original_collision_default_unverified'}})
    a=np.load(terrain);sources=SourceCache()
    try:
        ownership_manifest=load(terrain.parent/'ownership_manifest.json')
        chunk_collision={int(c['owner']):c['collisionType'] for c in ownership_manifest['chunks']}
        enabled=np.asarray([chunk_collision[int(o)]!='None'for o in a['owners']])
        result=inspect_contacts(a['vertices'],a['triangles'],consumers,sources,np.load(DATA/'p40/context01/boundaries.npz')['source_triangles'],collision_enabled=enabled)
        output.mkdir(parents=True);save(output/'contacts.json',result)
        source_ground=np.load(DATA/'p40/context01/boundaries.npz')['source_triangles'];trim_attempts=[]
        # A conservative first test of the two larger original-Forest regions.
        # All original ground is intentionally supplied here as a *coverage*
        # upper bound. Even that generous bound must pass actual finite rims;
        # a failure cannot be repaired by assigning an undocumented branch.
        for suffix in [':141',':34']:
            rows=[p for p in result['pairs']if p['kind']=='original_forest'and p['consumer'].endswith(suffix)and p['classification']in CRITICAL]
            if not rows:continue
            claim=source_owned_removal(a['vertices'],a['triangles'],sorted({p['generated_face']for p in rows}),source_ground,
                'all-original-ground-conservative-coverage-bound-NOT-a-selected-production-branch',True)
            claim['report']['consumer']=rows[0]['consumer'];claim['report']['production_branch_qualified']=False
            trim_attempts.append(claim['report'])
        save(output/'forest_trim_attempts.json',trim_attempts)
        ownership=reuse_coplanar_owner(a['vertices'],a['triangles'],sources,enabled)
        parents=ownership['parent_triangle']
        np.savez_compressed(output/'coplanar_geometry.npz',vertices=ownership['vertices'],triangles=ownership['triangles'],collision_enabled=ownership['collision_enabled'],
            parent_triangle=a['parent_triangle'][parents],input_parent_triangle=parents,roles=a['roles'][parents],owners=a['owners'][parents])
        save(output/'coplanar_ownership.json',ownership['report'])
        receipt={'input_geometry':str(terrain),'input_geometry_sha256':sha(terrain),'contact_pairs':len(result['pairs']),
            'consumer_count':len(consumers),'counts':result['counts'],'coplanar':ownership['report'],'native_ready':False,
            'physical_collision_pair_counts':dict(collections.Counter(p['attribution']for p in result['pairs']if p['generated_collision_enabled'])),
            'inherited_collision_None_faces':int((~enabled).sum()),'inherited_collision_policy_preserved':True,
            'remaining_gate':'New transverse extents and near-horizontal source floors need actual branch construction; no collision disabled to hide penetration.'}
        save(output/'receipt.json',receipt);return receipt
    finally:sources.close()


if __name__=='__main__':
    parser=argparse.ArgumentParser();parser.add_argument('--output',type=Path,required=True);parser.add_argument('--terrain',type=Path);args=parser.parse_args()
    print(json.dumps(build(args.output,args.terrain)))
