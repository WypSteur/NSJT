"""Active-source ownership and finite generated-only interface continuations.

Disabled authoring facets are reference geometry, never active support. New
substitutions remain explicit generated resources with separate collision and
material ownership. No source flag, asset or placement is changed.
"""
from __future__ import annotations
import argparse, collections, hashlib, itertools, json, re, zipfile
from pathlib import Path
import numpy as np
import shapely
from p40r_clearance import DATA, BASE, BASE_SHA, TerrainIndex, classify_contact, contact_points, load, save, sha
from p40r2_scenery import SourceCache
from p40r3_composition import finite_distance
from p40r4_junction import repair, repair_wall_fold, segment_triangle_interval, interval_union
from p40r4_infrastructure import retained_road_index, road_prism_conflicts

SOURCE=Path(r'D:/Initial D The Arcade Map Ports/gameproject_akina_day_dry.zip')
SOURCE_SHA='77c4c49f70443f873c80d9c72af1a91ca44df4eca89817fd18d6e6d4d27d4b4e'


def active_surface_policy(record, *, map_activation_reviewed=False):
    """Explicit serialized flags; unknown omissions never become active soil."""
    render=record.get('isRenderEnabled')
    visible=render is True and record.get('hidden') is not True
    render_known=render is False or render is True
    collision=record.get('collisionType')
    physical=collision in ('Visible Mesh Final','Collision Mesh','Visible Mesh')
    physical_known=collision=='None' or physical
    if not render_known or not physical_known:
        state='Unresolved serialized activation'
    elif visible and physical:state='Render and collision enabled'
    elif visible:state='Render only'
    elif physical:state='Collision only'
    else:state='Disabled'
    return {'state':state,'render_enabled':visible if render_known else None,
            'collision_enabled':physical if physical_known else None,
            'serialized_isRenderEnabled':render,'serialized_hidden':record.get('hidden','omitted'),
            'serialized_collisionType':collision or 'omitted',
            'current_map_activation_reviewed':bool(map_activation_reviewed),
            'runtime_activation':'No source activation by inspected current map controller' if map_activation_reviewed else 'Unknown; inspect actual active controller',
            'native_render_or_contact':'Unknown; serialized ownership is not native acceptance'}


def focused_activation_review(cache):
    """Inspect exactly the frozen authored controller and source map callback."""
    if sha(SOURCE)!=SOURCE_SHA:raise ValueError('Original source hash mismatch')
    current_member='levels/not_so_japan_toge/mainLevel.lua'
    text=cache.archive.read(current_member).decode('utf-8-sig')
    lua_members=sorted(n for n in cache.archive.namelist() if n.startswith('levels/not_so_japan_toge/') and n.lower().endswith('.lua'))
    calls=[]
    # A reviewed bounded controller, not a purported general Lua proof. Reject
    # any newly introduced invocation able to import code or mutate objects.
    forbidden=re.compile(r'\b(?:require|dofile|loadfile|loadstring|load|setField|setHidden|setShapeName|reloadCollision|delete|queueLuaCommand)\s*\(')
    for i,line in enumerate(text.splitlines(),1):
        if forbidden.search(line):calls.append({'line':i,'text':line.strip()})
    current_reviewed=lua_members==[current_member] and not calls and 'M.onClientStartMission=onClientStartMission' in text
    with zipfile.ZipFile(SOURCE) as z:
        original_member='levels/gameproject_akina_day_dry/mainlevel.lua';raw=z.read(original_member)
        original=raw.decode('utf-8-sig').splitlines()
    excerpts=[{'line':i,'text':line.strip()}for i,line in enumerate(original,1)
              if any(x in line for x in ('object.hidden = hidden','setHiddenRec(object:at(i), hidden)',
                 'hideGroup("exported"','hideGroup("bigmap"'))]
    return {'schema':'nsjt-p40r5-focused-source-activation/1',
            'current_controller':current_member,'current_controller_sha256':hashlib.sha256(text.encode()).hexdigest(),
            'authored_level_lua_members':lua_members,'unexpected_mutation_or_import_calls':calls,
            'current_read_only_map_controller_reviewed':current_reviewed,
            'original_controller_member':original_member,'original_controller_sha256':hashlib.sha256(raw).hexdigest(),
            'original_group_visibility_excerpt':excerpts,
            'original_controller_executed_by_current_world':False,
            'conclusion':'Original bigmap/exported hidden toggles are not part of this current log-only controller. Disabled soko/mountain05 have no inspected map-code activation and receive no active-support credit.',
            'engine_global_or_future_controller_activation':'Unknown; no native session or installation change'}


def closest_on_triangles(point, triangles):
    """Actual finite 3D closest point, retaining source triangle identity."""
    p=np.asarray(point,float);q=np.asarray(triangles,float)
    if p.shape!=(3,)or q.ndim!=3 or q.shape[1:]!=(3,3)or not len(q)or not np.isfinite(np.r_[p,q.reshape(-1)]).all():
        raise ValueError('Finite point and nonempty actual source facets required')
    n=np.cross(q[:,1]-q[:,0],q[:,2]-q[:,0]);L=np.linalg.norm(n,axis=1)
    if np.any(L<=1e-12):raise ValueError('Degenerate source support')
    n/=L[:,None];signed=np.einsum('ij,ij->i',p-q[:,0],n);foot=p-signed[:,None]*n
    inside=np.ones(len(q),bool)
    for a,b in zip(range(3),(1,2,0)):
        e=q[:,b]-q[:,a];inside &= np.einsum('ij,ij->i',np.cross(e,foot-q[:,a]),n)>=-1e-10*np.linalg.norm(e,axis=1)
    points=[];owners=[]
    for i in np.flatnonzero(inside):points.append(foot[i]);owners.append(int(i))
    for a,b in zip(range(3),(1,2,0)):
        edge=q[:,b]-q[:,a];u=np.clip(np.einsum('ij,ij->i',p-q[:,a],edge)/np.einsum('ij,ij->i',edge,edge),0,1)
        points.extend(q[:,a]+u[:,None]*edge);owners.extend(range(len(q)))
    distances=np.linalg.norm(np.asarray(points)-p,axis=1);i=int(np.argmin(distances))
    return np.asarray(points[i]),owners[i],float(distances[i])


def append_active_ribbons(data, boundary_edges, source_triangles, *, source_consumer,
                          source_policy, maximum_width_m=.02, tolerance_m=1e-7):
    """Add only finite tiny joints to explicitly active physical source facets.

    Existing vertices/faces stay exact; all new target edges must be completely
    on finite active source supports. Entire matching old seams need no second
    collision surface. Returned new faces have explicit collision ownership.
    """
    if not source_policy.get('collision_enabled') or not source_policy.get('current_map_activation_reviewed'):
        raise ValueError('Reviewed active physical source support required')
    if not np.isfinite(maximum_width_m)or maximum_width_m<=0 or not np.isfinite(tolerance_m)or tolerance_m<=0:
        raise ValueError('Finite positive seam budgets required')
    v=np.asarray(data['vertices'],float);t=np.asarray(data['triangles'],int);s=np.asarray(source_triangles,float)
    if not np.isfinite(v).all()or t.ndim!=2 or t.shape[1]!=3 or np.any(t<0)or np.any(t>=len(v)):
        raise ValueError('Finite indexed generated geometry required')
    vertices=v.tolist(); pool={tuple(p):i for i,p in enumerate(v)};faces=[];rows=[];incoming={};outgoing={}
    def point(p):
        key=tuple(float(x)for x in p)
        if key not in pool:pool[key]=len(vertices);vertices.append(list(key))
        return pool[key]
    for edge in boundary_edges:
        a,b=map(int,edge)
        if a==b or min(a,b)<0 or max(a,b)>=len(v):raise ValueError('Valid distinct boundary edge required')
        inherited=np.flatnonzero(np.any(t==a,axis=1)&np.any(t==b,axis=1))
        if len(inherited)!=1:raise ValueError('Only actual single-incidence boundary edges may be closed')
        face=t[inherited[0]]
        if not any(x==a and y==b for x,y in zip(face,np.roll(face,-1))):a,b=b,a
        old=v[[a,b]]
        old_intervals=[segment_triangle_interval(old,q,tolerance_m)for q in s]
        covered=interval_union([r for r in old_intervals if r])
        if covered==[[0.,1.]]:
            rows.append({'old_edge':[a,b],'status':'Existing active collision-support seam','source_consumer':source_consumer,
                         'source_policy':source_policy,'new_faces':[]});continue
        aa,ai,da=closest_on_triangles(v[a],s);bb,bi,db=closest_on_triangles(v[b],s)
        if max(da,db)>maximum_width_m:raise ValueError('Finite active-source seam exceeds declared local continuation width')
        target=np.array([aa,bb]);intervals=[segment_triangle_interval(target,q,tolerance_m)for q in s]
        full=interval_union([r for r in intervals if r])
        if full!=[[0.,1.]]:
            # At an actual source crease, independently closest points can lie
            # on different faces. Choose one finite convex source facet for
            # this edge and explicitly close the resulting corner fan below.
            candidates=[]
            for j,tr in enumerate(s):
                pa,_,dpa=closest_on_triangles(v[a],tr[None]);pb,_,dpb=closest_on_triangles(v[b],tr[None])
                candidates.append((max(dpa,dpb),j,pa,pb,dpa,dpb))
            _,j,aa,bb,da,db=min(candidates,key=lambda x:(x[0],x[1]));ai=bi=j
            if max(da,db)>maximum_width_m:raise ValueError('Source crease has no bounded finite seam path')
            target=np.array([aa,bb]);intervals=[segment_triangle_interval(target,q,tolerance_m)for q in s]
            full=interval_union([r for r in intervals if r])
            if full!=[[0.,1.]]:raise ValueError('Finite source facet target failed complete edge support')
        ia,ib=point(aa),point(bb);added=[]
        outgoing[a]=(ia,ai);incoming[b]=(ib,bi)
        for f in [[b,a,ia],[b,ia,ib]]:
            q=np.asarray(vertices)[f];area=float(np.linalg.norm(np.cross(q[1]-q[0],q[2]-q[0]))*.5)
            if area<=1e-13:continue
            added.append(len(t)+len(faces));faces.append(f)
        rows.append({'old_edge':[a,b],'status':'Generated finite physical/visible seam continuation','source_consumer':source_consumer,
                     'source_policy':source_policy,'target_edge':[ia,ib],'source_target_facet_ids':[int(ai),int(bi)],
                     'maximum_width_m':max(da,db),'new_faces':added,'finite_target_coverage':full})
    corners=[]
    for old in sorted(set(incoming)&set(outgoing)):
        left,li=incoming[old];right,ri=outgoing[old]
        if left==right or np.linalg.norm(np.asarray(vertices[left])-vertices[right])<=tolerance_m:continue
        common=[p for p in s[li]if any(np.linalg.norm(p-q)<=tolerance_m for q in s[ri])]
        if not common:raise ValueError('Source crease corner has no actual shared finite vertex')
        middle=min(common,key=lambda p:np.linalg.norm(p-v[old]));mi=point(middle)
        if np.linalg.norm(middle-v[old])>maximum_width_m:raise ValueError('Finite source crease fan exceeds local width')
        new=[]
        for f in [[old,left,mi],[old,mi,right]]:
            q=np.asarray(vertices)[f]
            if np.linalg.norm(np.cross(q[1]-q[0],q[2]-q[0]))*.5<=1e-13:continue
            new.append(len(t)+len(faces));faces.append(f)
        corners.append({'old_vertex':old,'source_corner':middle.tolist(),'new_faces':new,'source_facets':[int(li),int(ri)]})
    q=np.asarray(vertices,float);faces=np.asarray(faces,int).reshape(-1,3)
    result={k:np.asarray(value).copy()for k,value in data.items()}
    result['vertices']=q;result['triangles']=np.r_[t,faces]
    for k,value in list(result.items()):
        if k not in ('vertices','triangles')and len(value)==len(t):
            fill=np.zeros(len(faces),dtype=value.dtype)
            if k=='owners':fill[:]=max(np.asarray(data['owners']))+1
            elif k=='roles':fill[:]=7
            elif k in ('parent_triangle','input_triangle'):fill[:]=-1
            elif k=='collision_enabled':fill[:]=True
            result[k]=np.r_[value,fill]
    if 'collision_enabled'not in result:result['collision_enabled']=np.r_[np.ones(len(t),bool),np.ones(len(faces),bool)]
    return result,{'schema':'nsjt-p40r5-active-source-seam-ribbon/1','edges':rows,'finite_source_crease_fans':corners,
                   'new_face_indices':list(range(len(t),len(t)+len(faces))),'new_faces':len(faces),'old_vertices_changed':0,
                   'old_faces_changed':0,'generated_material_role':'p40r/terrain/forest',
                   'new_face_role':7,'new_physical_owner':'Generated finite interface; Visible Mesh Final',
                   'new_render_owner':'Generated interface, not hidden source','source_changed':False,
                   'qualification':'Requires actual old/generated/source/road requery'}


def _conform_reference(data, source_triangles, reference_ids, tolerance=1e-7):
    """Construct an explicit new generated patch on finite source references.

    Used only for separately approved inactive-surface replacement. Original
    object activation is untouched. All reference-edge old vertices become
    constrained vertices so partial old rims are not hidden by T cracks.
    """
    v=np.asarray(data['vertices']);old_t=np.asarray(data['triangles']);vertices=v.tolist();pool={tuple(p):i for i,p in enumerate(v)}
    faces=[];parents=[]
    def point(p):
        # Existing source seam vertices are retained within the explicit metric
        # serialization tolerance. No old coordinate is overwritten.
        d=np.linalg.norm(v-p,axis=1);i=int(np.argmin(d))
        if d[i]<=tolerance:return i
        key=tuple(float(x)for x in p)
        if key not in pool:pool[key]=len(vertices);vertices.append(list(key))
        return pool[key]
    for rid in reference_ids:
        tr=np.asarray(source_triangles[rid]);n=np.cross(tr[1]-tr[0],tr[2]-tr[0]);drop=int(np.argmax(abs(n)))
        keep=[i for i in range(3)if i!=drop];xy=tr[:,keep]
        candidates=np.flatnonzero(np.all(v>=tr.min(0)-tolerance,axis=1)&np.all(v<=tr.max(0)+tolerance,axis=1))
        ring=[]
        for a,b in zip(tr,np.roll(tr,-1,axis=0)):
            d=b-a;den=d@d
            pos=np.clip((v[candidates]-a)@d/den,0,1)
            on=np.linalg.norm(v[candidates]-a-pos[:,None]*d,axis=1)<=tolerance
            items=[(0.,a),(1.,b)]+[(float(u),v[i])for i,u in zip(candidates[on],pos[on])]
            seen=[]
            for u,p in sorted(items,key=lambda q:q[0]):
                ideal=(a+u*d)[keep]
                if u<1-1e-12 and not any(np.linalg.norm(ideal-x)<=tolerance for x in seen):
                    ring.append(ideal);seen.append(ideal)
        polygon=shapely.Polygon(ring)
        if not polygon.is_valid or polygon.area<=1e-12:raise ValueError('Invalid finite reference facet construction')
        for part in shapely.get_parts(shapely.constrained_delaunay_triangles(polygon)):
            if part.area<=1e-12:continue
            p2=np.asarray(part.exterior.coords)[:3];p3=np.zeros((3,3));p3[:,keep]=p2
            p3[:,drop]=tr[0,drop]-((p2-tr[0,keep])@n[keep])/n[drop]
            f=[point(p)for p in p3]
            actual=np.asarray(vertices)[f]
            if len(set(f))!=3 or np.linalg.norm(np.cross(actual[1]-actual[0],actual[2]-actual[0]))<=1e-12:
                raise ValueError('Generated finite-reference facet collapsed during seam attachment; local retriangulation required, source parent '+str(rid))
            if np.cross(actual[1]-actual[0],actual[2]-actual[0])@n<0:f=f[::-1]
            faces.append(f);parents.append(int(rid))
    result={k:np.asarray(value).copy()for k,value in data.items()};faces=np.asarray(faces,int)
    result['vertices']=np.asarray(vertices);result['triangles']=np.r_[old_t,faces]
    for k,value in list(result.items()):
        if k not in('vertices','triangles')and len(value)==len(old_t):
            fill=np.zeros(len(faces),dtype=value.dtype)
            if k=='owners':fill[:]=max(data['owners'])+1
            elif k=='roles':fill[:]=8
            elif k in('parent_triangle','input_triangle'):fill[:]=-1
            elif k=='collision_enabled':fill[:]=True
            result[k]=np.r_[value,fill]
    if 'collision_enabled'not in result:result['collision_enabled']=np.ones(len(result['triangles']),bool)
    return result,{'new_face_indices':list(range(len(old_t),len(old_t)+len(faces))),
                   'reference_source_facets':reference_ids,'generated_face_reference_facets':parents,
                   'new_face_role':8,'original_source_activation_changed':False,'original_vertices_changed':0,
                   'ownership':'New project generated-only finite replacement; source disabled geometry used solely as finite construction reference',
                   'material_role':'p40r/terrain/forest','qualification':'New finite patch needs remaining boundary and contact qualification'}


def query_patch(data, new_faces, source_cache, road, *, relevant_source_consumers):
    """Bounded exact new/old, new/new, active-source and traffic check."""
    v=np.asarray(data['vertices']);t=np.asarray(data['triangles']);ids=np.asarray(new_faces,int)
    if not len(ids):return {'critical_contacts':[],'road_prism_conflicts':[],'qualified_contacts':True}
    q=v[t[ids]];old=np.setdiff1d(np.arange(len(t)),ids)
    if not np.isfinite(q).all()or np.any(np.linalg.norm(np.cross(q[:,1]-q[:,0],q[:,2]-q[:,0]),axis=1)<=1e-12):
        raise ValueError('Degenerate/nonfinite new patch cannot enter contact qualification')
    index=TerrainIndex(v,t[old]);pairs=index.compare_triangles(q,include_all_pairs=True,burial_screen=False)
    critical=[];counts=collections.Counter();details=[]
    for ni,oi in pairs['all_contact_pairs']:
        d=classify_contact(q[ni],index.tri[oi]);counts[d['classification']]+=1
        if d['classification']in('transverse interior/interior crossing','coplanar positive-area overlap'):
            critical.append({'new_face':int(ids[ni]),'other_face':int(old[oi]),'kind':'retained_generated',**d})
    for i,j in itertools.combinations(range(len(q)),2):
        if np.any(q[i].max(0)<q[j].min(0)-1e-7)or np.any(q[j].max(0)<q[i].min(0)-1e-7):continue
        points=contact_points(q[i],q[j])
        if not len(points):continue
        d=classify_contact(q[i],q[j]);counts['new/new '+d['classification']]+=1
        if d['classification']in('transverse interior/interior crossing','coplanar positive-area overlap'):
            critical.append({'new_face':int(ids[i]),'other_face':int(ids[j]),'kind':'new_generated',**d})
    for consumer in relevant_source_consumers:
        s=source_cache.get(consumer);policy=active_surface_policy(s['record'],map_activation_reviewed=True)
        if not policy['collision_enabled']:continue
        si=TerrainIndex(s['triangles'].reshape(-1,3),np.arange(len(s['triangles'])*3).reshape(-1,3))
        found=si.compare_triangles(q,include_all_pairs=True,burial_screen=False)
        for ni,oi in found['all_contact_pairs']:
            d=classify_contact(q[ni],si.tri[oi]);counts['active_source '+d['classification']]+=1
            if d['classification']in('transverse interior/interior crossing','coplanar positive-area overlap'):
                critical.append({'new_face':int(ids[ni]),'source_consumer':consumer,'source_face':int(oi),'kind':'active_source',**d})
    # Vertical finite rock/interface facets have no XY area; the prism routine
    # handles ordinary triangles. A vertical patch needs a separate finite
    # projection exclusion, checked conservatively by actual road footprint.
    prism=road_prism_conflicts(q,road)
    for i,tr in enumerate(q):
        normal=np.cross(tr[1]-tr[0],tr[2]-tr[0])
        if abs(normal[2])>1e-12:continue
        points=shapely.MultiPoint(tr[:,:2]).convex_hull
        for j in road.tree.query(points.buffer(1e-7),predicate='intersects'):
            poly=shapely.Polygon(road.tri[j,:,:2])
            if not poly.intersects(points):continue
            if tr[:,2].max()>=road.tri[j,:,2].min()-.05 and tr[:,2].min()<=road.tri[j,:,2].max()+3.:
                prism.append({'generated_local_face':i,'road_face':int(j),'vertical_projection_overlap':True})
    return {'critical_contacts':critical,'contact_counts':dict(counts),'road_prism_conflicts':prism,
            'qualified_contacts':not critical and not prism,'native_acceptance':'Unknown'}


def build(output, geometry=None):
    output=Path(output)
    if output.exists():raise ValueError('Fresh interface output required')
    geometry=Path(geometry or DATA/'p40r3/coverage_composition03/geometry.npz');data=dict(np.load(geometry))
    if 'collision_enabled'not in data:
        manifest=load(DATA/'p40r3/coverage_composition03/manifest.json')
        ownership={int(c['owner']):c['collisionType']!='None'for c in manifest['chunks']}
        if any(int(i)not in ownership for i in np.unique(data['owners'])):
            raise ValueError('Explicit inherited collision ownership required for successor geometry')
        data['collision_enabled']=np.array([ownership[int(i)]for i in data['owners']],bool)
    cache=SourceCache()
    try:
        activation=focused_activation_review(cache)
        if not activation['current_read_only_map_controller_reviewed']:raise ValueError('Current controller activation is unresolved')
        original=np.load(DATA/'p40/context01/boundaries.npz')['source_triangles']
        ledger=load(DATA/'p40/context01/source_boundary_ledger.json');off=0;sourceowners=[]
        for row in ledger:sourceowners.extend([row['id']]*row['triangles'])
        relevant=sorted(set(sourceowners[i]for i in[43757,44439,44741,45851,45853,6635,21149]))
        policies={key:active_surface_policy(cache.get(key)['record'],map_activation_reviewed=True)for key in relevant}
        xfixed,xreport=repair(data)
        free=load(DATA/'p40r4/independent01/lowercliff_source_interface.json')['rows']
        branch='p24_akina_2218547c37bf0a43a2ec';support=cache.get(branch)['triangles']
        lower,lreport=append_active_ribbons(xfixed,[r['generated_edge_ids']for r in free],support,
                                            source_consumer=branch,source_policy=policies[branch])
        road,road_report=retained_road_index(cache)
        lreport['contact_verification']=query_patch(lower,lreport['new_face_indices'],cache,road,relevant_source_consumers=relevant)
        # R4 endcap geometry is now explicitly generated ownership, not a
        # claim that the original hidden soko wall provides physical support.
        folded,fold_report=repair_wall_fold(lower,original)
        sample,sreport=_conform_reference(folded,original,[43757,44439,44440,44741,44742])
        sreport['contact_verification']=query_patch(sample,sreport['new_face_indices'],cache,road,relevant_source_consumers=relevant)
        # Requery genuinely NEW free edges. A source-reference endpoint alone
        # does not qualify an open generated boundary against a disabled wall.
        tt=sample['triangles'];edges=np.sort(np.r_[tt[:,[0,1]],tt[:,[1,2]],tt[:,[2,0]]],axis=1)
        edge,counts=np.unique(edges,axis=0,return_counts=True);free_edges={tuple(e)for e in edge[counts==1]}
        new_edge=set(tuple(sorted(e))for f in tt[sreport['new_face_indices']]for e in zip(f,np.roll(f,-1)))
        remaining=[]
        for e in sorted(free_edges&new_edge):
            segment=sample['vertices'][list(e)];physical=[]
            for consumer in relevant:
                if not policies[consumer]['collision_enabled']:continue
                for j,q in enumerate(cache.get(consumer)['triangles']):
                    iv=segment_triangle_interval(segment,q)
                    if iv:physical.append({'consumer':consumer,'source_facet':j,'interval':iv})
            union=interval_union([r['interval']for r in physical])
            if union!=[[0.,1.]]:remaining.append({'edge':[int(x)for x in e],'segment_m':segment.tolist(),'length_m':float(np.linalg.norm(segment[1]-segment[0])),
                                               'active_source_support':physical,'active_coverage':union})
        sreport['unqualified_new_free_edges']=remaining
        sreport['qualified']=sreport['contact_verification']['qualified_contacts'] and not remaining
        lreport['qualified']=lreport['contact_verification']['qualified_contacts']
        output.mkdir(parents=True)
        np.savez_compressed(output/'lower_geometry.npz',**lower)
        np.savez_compressed(output/'sample1822_geometry.npz',**sample)
        save(output/'activation.json',activation);save(output/'source_policies.json',policies)
        save(output/'lower_cliff.json',lreport);save(output/'sample1822.json',sreport)
        xreport.pop('output_to_input_triangle',None);fold_report.pop('output_to_input_triangle',None)
        save(output/'construction_lineage.json',{'x':xreport,'sample_fold':fold_report})
        result={'schema':'nsjt-p40r5-active-interface-construction/1','input_geometry':str(geometry),'input_sha256':sha(geometry),
                'lower_cliff_qualified':lreport['qualified'],'lower_cliff_new_faces':lreport['new_faces'],
                'sample1822_qualified':sreport['qualified'],'sample1822_new_reference_faces':len(sreport['new_face_indices']),
                'sample1822_unqualified_new_free_edges':len(remaining),'original_source_changed':False,
                'original_activation_changed':False,'native_ready':False,'new_material_role':'p40r/terrain/forest',
                'road_manifest':road_report,'tool_sha256':sha(Path(__file__)),
                'accepted_baseline_sha256':BASE_SHA,'artifact_hashes':{p.name:sha(p)for p in output.iterdir()}}
        save(output/'report.json',result);return result
    finally:cache.close()


if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--output',type=Path,required=True);p.add_argument('--geometry',type=Path);a=p.parse_args()
    print(json.dumps(build(a.output,a.geometry)))
