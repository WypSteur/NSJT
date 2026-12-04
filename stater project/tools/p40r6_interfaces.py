"""Finite active-source sample1822 interface reconstruction (generated only)."""
from pathlib import Path
import argparse,json,collections
import numpy as np
import shapely
from p40_context import DATA,load,save,sha
from p40r2_scenery import SourceCache
from p40r5_interfaces import active_surface_policy,focused_activation_review
from p40r5_adaptive import edge_index,shared_arrangement,frontier,compose,topology_report
from p40r5_constraints import solve_facets
from p40r2_ownership import _parts,_barycentric,densify_ring
from scipy.spatial import cKDTree
from shapely.geometry import Polygon,Point,box
from p40r4_infrastructure import retained_road_index
from p40r5_interfaces import query_patch
from p40r4_junction import segment_triangle_interval,interval_union
from p40r_clearance import TerrainIndex

BASELINE=DATA/'p40r3/coverage_composition03/geometry.npz'

def finite_segment_coverage(segment, authorities, tolerance=1e-7):
    """Complete finite collinear interval ownership, with no plane extension."""
    p=np.asarray(segment,float);q=np.asarray(authorities,float)
    if p.ndim!=2 or len(p)!=2 or q.ndim!=3 or q.shape[1:]!=p.shape or not np.isfinite(p).all()or not np.isfinite(q).all():
        raise ValueError('Finite segment and equally dimensional authority segments required')
    if tolerance<=0 or not np.isfinite(tolerance):raise ValueError('Positive finite metric tolerance required')
    d=p[1]-p[0];length=np.linalg.norm(d)
    if length<=1e-15:return []
    intervals=[]
    for a,b in q:
        e=b-a;den=e@e
        if den<=1e-30:continue
        # Test the candidate's clipped part on the finite authority, so a long
        # remote endpoint cannot amplify harmless serialization residuals.
        u=np.array([(a-p[0])@d,(b-p[0])@d])/(length*length)
        lo=max(0.,float(u.min()));hi=min(1.,float(u.max()))
        if hi<=lo:continue
        x=p[0]+np.array([lo,hi])[:,None]*d;v=np.clip((x-a)@e/den,0,1)
        if np.max(np.linalg.norm(x-a-v[:,None]*e,axis=1))<=tolerance:intervals.append([lo,hi])
    union=interval_union(intervals)
    if len(union)==1:
        if union[0][0]*length<=tolerance:union[0][0]=0.
        if (1-union[0][1])*length<=tolerance:union[0][1]=1.
    return union

def audit(geometry,output):
    """Independent finite boundary lineage for an actual constructed branch."""
    geometry=Path(geometry);output=Path(output);output.mkdir(parents=True,exist_ok=False)
    data=dict(np.load(geometry));prior=dict(np.load(BASELINE));v,t=data['vertices'],data['triangles']
    ids=np.flatnonzero(data['input_triangle']<0);edge,_,_,_,starts=edge_index(t);free=edge[np.diff(starts)==1]
    new_edges={tuple(sorted(e))for tr in t[ids]for e in zip(tr,np.roll(tr,-1))}
    free=np.array([e for e in free if tuple(e)in new_edges],int)
    oe,_,_,_,os=edge_index(prior['triangles']);oldsegments=prior['vertices'][oe[np.diff(os)==1]]
    oldtree=shapely.STRtree(shapely.linestrings(oldsegments[:,:,:2]))
    retained=np.flatnonzero(data['input_triangle']>=0);retained=retained[data['collision_enabled'][retained]]
    ri=TerrainIndex(v,t[retained]);cache=SourceCache();report=load(geometry.parent/'report.json')
    try:
        activation=focused_activation_review(cache);supports=[];support_labels=[];policies={}
        for key in report['active_consumers']:
            obj=cache.get(key);policies[key]=active_surface_policy(obj['record'],map_activation_reviewed=True)
            if not policies[key]['collision_enabled']:raise ValueError('Disabled support rejected')
            supports.extend(obj['triangles']);support_labels.extend((key,int(i))for i in range(len(obj['triangles'])))
        frozenpath=DATA/'p33/engineering03/haruna_akagi_3_7500_3301/geometry.npz';frozen=np.load(frozenpath)
        q=frozen['vertices'][frozen['triangles']];supports.extend(q);support_labels.extend(('frozen_physical_road',int(i))for i in range(len(q)))
        q=np.array(supports);si=TerrainIndex(q.reshape(-1,3),np.arange(len(q)*3).reshape(-1,3));rows=[]
        for e in free:
            segment=v[e];bounds=np.array([segment.min(0)-1e-7,segment.max(0)+1e-7]);physical=[];oldhits=[]
            for j in si.bounds_candidates(bounds):
                interval=segment_triangle_interval(segment,si.tri[j])
                if interval:physical.append({'support':support_labels[j],'interval':interval})
            for j in ri.bounds_candidates(bounds):
                interval=segment_triangle_interval(segment,ri.tri[j])
                if interval:oldhits.append({'retained_face':int(retained[j]),'interval':interval})
            candidates=oldtree.query(shapely.LineString(segment[:,:2]),predicate='dwithin',distance=1e-7)
            old=oldsegments[candidates]
            xyz=finite_segment_coverage(segment,old);xy=finite_segment_coverage(segment[:,:2],old[:,:,:2])
            active_coverage=interval_union([r['interval']for r in physical]);retained_coverage=interval_union([r['interval']for r in oldhits])
            state=('Finite active support'if active_coverage==[[0.,1.]]else'Exact inherited exterior'if xyz==[[0.,1.]]else'Retained support; conformance required'if retained_coverage==[[0.,1.]]else'Reheighted inherited exterior; closure required'if xy==[[0.,1.]]else'Introduced unsupported boundary; closure required')
            rows.append({'edge':e.tolist(),'segment_m':segment.tolist(),'length_m':float(np.linalg.norm(segment[1]-segment[0])),'disposition':state,
                'active_support':physical,'active_coverage':active_coverage,'retained_support':oldhits,'retained_coverage':retained_coverage,'input_exterior_xyz':xyz,'input_exterior_xy':xy})
        contacts=load(geometry.parent/'contacts.json');counts=dict(collections.Counter(r['disposition']for r in rows))
        summary={'schema':'nsjt-p40r6-sample1822-finite-audit/1','geometry':str(geometry),'geometry_sha256':sha(geometry),'input_geometry':str(BASELINE),'input_sha256':sha(BASELINE),
            'new_faces':len(ids),'new_free_edges':len(rows),'boundary_dispositions':counts,'required_changed_boundary_closed':not any('required'in r['disposition']for r in rows),
            'critical_contacts':len(contacts['critical_contacts']),'road_prism_pairs':len(contacts['road_prism_conflicts']),
            'source_policies':policies,'source_or_road_changed':False,'original_vertex_prefix_preserved':np.array_equal(v[:len(prior['vertices'])],prior['vertices']),
            'qualified':False,'native_ready':False,'scope':'Actual finite branch diagnostic; no global impossibility claim and no source-equivalent cliff inferred from generated height gaps.'}
        save(output/'boundary.json',{'summary':summary,'rows':rows});save(output/'activation.json',activation);save(output/'report.json',summary)
        save(output/'physical_contacts.json',contacts)
        return summary
    finally:cache.close()

def build(output, radius=40., release=None, preserve_exterior=False):
    output=Path(output);output.mkdir(parents=True,exist_ok=False)
    prior=dict(np.load(BASELINE));v,t=prior['vertices'],prior['triangles']
    flags={int(r['owner']):r['collisionType']!='None'for r in load(BASELINE.parent/'manifest.json')['chunks']}
    prior['collision_enabled']=np.array([flags[int(i)]for i in prior['owners']],bool)
    s=np.load(DATA/'p40/context01/boundaries.npz')['source_triangles']
    seed=shapely.union_all(shapely.polygons(s[[43757,44741,44742],:,:2]))
    local=load(DATA/'p40r6/interfaces_inspect02/inspect.json');cache=SourceCache()
    try:
        activation=focused_activation_review(cache)
        obstacles=[r['consumer']for r in local['sources']if r['policy']['collision_enabled']]
        ground_catalog={r['id']for r in load(DATA/'p40/context01/source_boundary_ledger.json')}
        # An active roadside prop is an obstacle, not a soil-height authority.
        # The four local colliders include raised roadother/roadside features;
        # conflating their caps with ground created the artificial 8cm curb
        # height contradiction in earlier generated construction attempts.
        active=[key for key in obstacles if key in ground_catalog]
        # Select complete actual generated facets and release every old source-exclusion control.
        oldpolys=shapely.polygons(v[t,:2]);eligible=np.isin(prior['roles'],(0,1))
        selected=set(map(int,np.flatnonzero(shapely.intersects(oldpolys,seed.buffer(radius))&eligible)))
        if release is not None:selected.update(map(int,np.load(release)))
        index=edge_index(t);history=[]
        for iteration in range(128):
            if len(selected)>40000:raise ValueError('Finite sample construction exceeds 40000-face budget')
            outer,bad,expand=frontier(v,t,selected,index,eligible,1.)
            history.append({'iteration':iteration,'selected':len(selected),'bad_boundary':len(bad)})
            if not bad:break
            ids=np.unique([r['vertex_ids']for r in bad]);expand.update(map(int,np.flatnonzero(np.any(np.isin(t,ids),axis=1)&eligible)))
            if not expand-selected:raise ValueError('Unreleasable generated frontier')
            selected.update(expand)
        if bad:raise ValueError('Finite sample frontier budget exhausted; no solve with incompatible fixed boundary')
        # A historical exterior remains a boundary contract only where it is
        # still an exterior of this reconstructed domain. Interior exclusion
        # rims are released; unchanged remote exclusions keep exact XYZ.
        ie,_,_,_,istarts=index
        exterior=v[ie[np.diff(istarts)==1]]
        exterior_tree=shapely.STRtree(shapely.linestrings(exterior[:,:,:2]))
        # Source closure follows the actual expanded construction, not the
        # smaller historical inspection box. Reuse typed ground/road catalog
        # and scene bounds; do not instantiate every scenery/Forest resource.
        footprint=shapely.union_all([shapely.union_all(oldpolys[sorted(selected)]),seed])
        lo=np.array(footprint.bounds[:2]);hi=np.array(footprint.bounds[2:])
        for row in load(DATA/'p40/context01/source_boundary_ledger.json'):
            record=cache.scene[row['id']]
            if record['record'].get('collisionType')!='Visible Mesh Final':continue
            bounds=np.array(record['bounds_m'])
            if np.all(bounds[1,:2]>=lo)and np.all(bounds[0,:2]<=hi):active.append(row['id'])
        active=sorted(set(active));sources=[];source_ids=[]
        for key in active:
            q=cache.get(key)['triangles'];near=np.flatnonzero(shapely.intersects(shapely.polygons(q[:,:,:2]),footprint.buffer(1e-6)))
            sources.extend(q[near]);source_ids.extend((key,int(i))for i in near)
        frozen=np.load(DATA/'p33/engineering03/haruna_akagi_3_7500_3301/geometry.npz');q=frozen['vertices'][frozen['triangles']]
        normal=np.cross(q[:,1]-q[:,0],q[:,2]-q[:,0]);upward=normal[:,2]/np.linalg.norm(normal,axis=1)>.9
        frozen_near=np.flatnonzero(upward&shapely.intersects(shapely.polygons(q[:,:,:2]),footprint.buffer(1e-6)))
        sources.extend(q[frozen_near]);source_ids.extend(('frozen_physical_road',int(i))for i in frozen_near)
        sources=np.asarray(sources);source_polys=shapely.polygons(sources[:,:,:2]);source_domain=shapely.union_all(source_polys)
        rawdomain=footprint.difference(source_domain)
        precision=1e-7;domain=shapely.set_precision(rawdomain,precision);parts=[]
        lo=np.floor(np.array(domain.bounds[:2])/4).astype(int);hi=np.ceil(np.array(domain.bounds[2:])/4).astype(int)
        for x in range(lo[0],hi[0]):
            for y in range(lo[1],hi[1]):parts.extend(_parts(domain.intersection(box(4*x,4*y,4*x+4,4*y+4))))
        parts,_,_,_,arr=shared_arrangement(parts,[],[],[],precision)
        # Exact retained boundary XY is the shared authority after generated normalization.
        segments=np.asarray([r['world_xyz']for r in outer])
        external=np.all(shapely.distance(shapely.points(exterior[:,:,:2]),domain.boundary)<2e-7,axis=1)&(shapely.distance(shapely.points(exterior[:,:,:2].mean(1)),domain.boundary)<2e-7)
        exterior=exterior[external]if preserve_exterior else exterior[:0];exterior_tree=shapely.STRtree(shapely.linestrings(exterior[:,:,:2]))
        attachment_segments=np.r_[segments,exterior]
        endpoints=np.unique(attachment_segments[:,:,:2].reshape(-1,2),axis=0);near=cKDTree(endpoints)
        attachment_tree=shapely.STRtree(shapely.linestrings(attachment_segments[:,:,:2]))
        outtree=shapely.STRtree(shapely.linestrings(segments[:,:,:2]));projection={}
        source_boundary=source_domain.boundary
        source_endpoints=np.unique(shapely.get_coordinates(source_boundary),axis=0);source_near=cKDTree(source_endpoints)
        def attach(p):
            key=tuple(p)
            if key in projection:return projection[key]
            distance,j=near.query(p)
            if distance<=2e-7:q=endpoints[j]
            else:
                choices=[]
                for j in attachment_tree.query(Point(p),predicate='dwithin',distance=2e-7):
                    a,b=attachment_segments[j,:,:2];d=b-a;u=np.clip((p-a)@d/(d@d),0,1);q=a+u*d;choices.append((float(np.linalg.norm(q-p)),int(j),q))
                q=min(choices,key=lambda r:r[:2])[2]if choices else np.asarray(p)
            # The generated Boolean approximation may not introduce a tiny
            # artificial triangle inside a protected steep source corner.
            # Reattach only its numerical rim to the actual finite boundary.
            sd,sj=source_near.query(q)
            if sd<=1e-7:q=source_endpoints[sj]
            elif Point(q).distance(source_boundary)<=1e-7:
                q=shapely.get_coordinates(shapely.shortest_line(Point(q),source_boundary))[1]
            projection[key]=q;return q
        numerical_holes=[]
        def reattach_polygon(p):
            holes=[]
            for h in p.interiors:
                coordinates=np.array(h.coords);d=coordinates[:,None]-coordinates[None,:];a,b=np.unravel_index(np.argmax(np.linalg.norm(d,axis=2)),d.shape[:2]);axis=coordinates[b]-coordinates[a]
                width=np.max(abs((coordinates-coordinates[a])@np.array([-axis[1],axis[0]])))/np.linalg.norm(axis)if np.linalg.norm(axis)else 0.
                if width<=2e-7:
                    numerical_holes.append({'area_m2':Polygon(h).area,'maximum_width_m':float(width),'coordinates':coordinates.tolist()})
                else:holes.append([attach(q)for q in h.coords])
            return Polygon([attach(q)for q in p.exterior.coords],holes)
        parts=[reattach_polygon(p)for p in parts]
        save(output/'numerical_holes.json',numerical_holes)
        parts=[p for p in parts if p.area>1e-12]
        authority=np.unique(np.concatenate([shapely.get_coordinates(p)for p in parts]),axis=0);tree=shapely.STRtree(shapely.points(authority))
        xy=[];faces=[];lookup={}
        def point(p):
            key=tuple(p)
            if key not in lookup:lookup[key]=len(xy);xy.append(p)
            return lookup[key]
        for p in parts:
            poly=Polygon(densify_ring(p.exterior.coords,authority,tree,1e-9),[densify_ring(h.coords,authority,tree,1e-9)for h in p.interiors])
            if not poly.is_valid:
                save(output/'invalid_polygon.json',{'reason':shapely.is_valid_reason(poly),'wkt':poly.wkt,'before_wkt':p.wkt})
                raise ValueError('Invalid generated construction polygon: '+shapely.is_valid_reason(poly))
            for tr in shapely.get_parts(shapely.constrained_delaunay_triangles(poly)):
                if tr.area>1e-12:faces.append([point(p)for p in np.array(tr.exterior.coords)[:3]])
        xy=np.asarray(xy);faces=np.asarray(faces,int);fixed={};types={};source_controls=[]
        srctree=shapely.STRtree(source_polys)
        for i,p in enumerate(xy):
            controls=[]
            for j in outtree.query(Point(p),predicate='dwithin',distance=2e-7):
                a,b=segments[j];d=b-a;u=np.clip((p-a[:2])@d[:2]/(d[:2]@d[:2]),0,1);foot=a+u*d
                if np.linalg.norm(foot[:2]-p)<=2e-7:controls.append((foot[2],'retained_generated_boundary'))
            onsrc=[]
            if Point(p).distance(domain.boundary)<2e-7:
                if not controls:
                    for j in exterior_tree.query(Point(p),predicate='dwithin',distance=2e-7):
                        a,b=exterior[j];d=b-a;u=np.clip((p-a[:2])@d[:2]/(d[:2]@d[:2]),0,1);foot=a+u*d
                        if np.linalg.norm(foot[:2]-p)<=2e-7:controls.append((foot[2],'inherited_exterior'))
                for j in srctree.query(Point(p),predicate='dwithin',distance=2e-7):
                    q=sources[j];normal=np.cross(q[1]-q[0],q[2]-q[0])
                    if abs(normal[2])<1e-9:continue
                    z=float(_barycentric(p[None],q)[0]);onsrc.append((z,int(j)))
            if onsrc:
                frozen_controls=[r for r in onsrc if source_ids[r[1]][0]=='frozen_physical_road']
                z,j=max(frozen_controls)if frozen_controls else min(onsrc)
                controls.append((z,'protected_road'if frozen_controls else'active_finite_source'));source_controls.append({'point':i,'source':source_ids[j],'z':z})
            if controls:
                values=[q[0]for q in controls]
                if max(values)-min(values)>1e-5:raise ValueError('Conflicting finite interface controls: '+str((p.tolist(),controls)))
                fixed[i]=float(np.mean(values));types[i]=controls[-1][1]
        # Fitting target is the nearest actual retained upper-soil point; historical disabled floor is released.
        oldpoints=v[np.unique(t[sorted(selected)])];upper=oldpoints[oldpoints[:,2]>660.]
        _,ids=cKDTree(upper[:,:2]).query(xy);target=upper[ids,2]
        patch={'xy':xy,'faces':faces,'fixed':fixed,'types':types,'target':target,'ring_count':len(faces),'inset_parent_faces':np.array([],int),'domain':shapely.union_all(parts)}
        np.savez_compressed(output/'local_construction.npz',xy=xy,triangles=faces,target=target,fixed_ids=np.array(list(fixed)),fixed_z=np.array(list(fixed.values())),selected=np.array(sorted(selected)))
        z,fit=solve_facets(xy,faces,target,fixed,maximum_grade=1.,time_limit_seconds=60.)
        expansions=set();unreleasable=[]
        if z is None:
            for witness in fit.get('witnesses',[]):
                for i in faces[witness['face']]:
                    if types.get(int(i))!='retained_generated_boundary':continue
                    for j in outtree.query(Point(xy[i]),predicate='dwithin',distance=1e-6):
                        expansions.update(int(k)for k in outer[j]['outside_faces']if eligible[k])
                        expansions.update(map(int,np.flatnonzero(np.any(np.isin(t,outer[j]['vertex_ids']),axis=1)&eligible)))
            expansions-=selected
            if expansions:np.save(output/'released_incident_faces.npy',np.array(sorted(selected|expansions),int))
        save(output/'construction.json',{'history':history,'fit':fit,'source_controls':source_controls,'active_consumers':active,'arrangement':arr,'domain_area_m2':domain.area,
            'released_fixed_facet_incident_faces':len(expansions),'release_input':str(release)if release else None,'tool_sha256':sha(Path(__file__))})
        if z is None:return {'qualified':False,'reason':'Selected finite construction infeasible; see constraint certificate','output':str(output)}
        result,composition=compose(prior,selected,patch,z)
        ids=np.flatnonzero(result['input_triangle']<0)
        np.savez_compressed(output/'geometry.npz',**result)
        road,_=retained_road_index(cache)
        check=query_patch(result,ids,cache,road,relevant_source_consumers=sorted(set(active)|set(obstacles)))
        save(output/'contacts.json',check)
        report={'qualified':False,'qualification_status':'Finite boundary audit and complete physical closure still required','contact_query_passed':check['qualified_contacts'],'new_faces':len(ids),'composition':composition,'fit':fit,'input':str(BASELINE),'input_sha256':sha(BASELINE),'active_consumers':active,'source_changed':False,'native_ready':False}
        save(output/'report.json',report);return report
    finally:cache.close()

def inspect(output):
    output=Path(output);output.mkdir(parents=True,exist_ok=False)
    a=dict(np.load(BASELINE));v,t=a['vertices'],a['triangles'];s=np.load(DATA/'p40/context01/boundaries.npz')['source_triangles']
    edges,inv,faces,order,starts=edge_index(t);counts=np.diff(starts)
    free=edges[counts==1];q=v[free];near=np.all(q.max(1)[:,:2]>[-7410,2100],axis=1)&np.all(q.min(1)[:,:2]<[-7310,2240],axis=1)
    rows=[]
    for e in free[near]:
        face=int(np.flatnonzero(np.any(t==e[0],axis=1)&np.any(t==e[1],axis=1))[0])
        rows.append({'edge':e.tolist(),'xyz':v[e].tolist(),'face':face,'role':int(a['roles'][face])})
    cache=SourceCache();activation=focused_activation_review(cache);sources=[]
    try:
        for key,record in cache.scene.items():
            r=record['record'];pos=np.array(r.get('position',r.get('pos',[0,0,0])))
            # Source bounding context is finite; only instantiate world shapes whose broad placement can overlap.
            try:obj=cache.get(key)
            except ValueError:continue
            tri=obj['triangles'];lo=tri.min((0,1));hi=tri.max((0,1))
            if np.all(hi[:2]>[-7430,2080])and np.all(lo[:2]<[-7290,2260]):
                local=np.flatnonzero(np.all(tri.max(1)[:,:2]>[-7430,2080],axis=1)&np.all(tri.min(1)[:,:2]<[-7290,2260],axis=1))
                sources.append({'consumer':key,'policy':active_surface_policy(r,map_activation_reviewed=True),'facets':local.tolist(),'bounds':[lo.tolist(),hi.tolist()]})
                np.savez_compressed(output/(key+'.npz'),triangles=tri[local],facet_ids=local)
    finally:cache.close()
    save(output/'inspect.json',{'free_edges':rows,'sources':sources,'reference':{str(i):s[i].tolist()for i in[43757,44439,44440,44741,44742]}})
    return {'free_edges':len(rows),'sources':len(sources),'output':str(output)}

if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--output',type=Path,required=True);p.add_argument('--inspect',action='store_true');p.add_argument('--audit',type=Path);p.add_argument('--radius',type=float,default=40.);p.add_argument('--release',type=Path);p.add_argument('--preserve-exterior',action='store_true');a=p.parse_args()
    print(json.dumps(audit(a.audit,a.output)if a.audit else inspect(a.output)if a.inspect else build(a.output,a.radius,a.release,a.preserve_exterior)))
