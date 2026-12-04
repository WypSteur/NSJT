"""Finite active infrastructure support conformance for P4.0R5.

This generated-only patch changes soil elevations under exact finite collision
surfaces. It does not infer a solid from open props or disable collisions to
hide crossings. Existing steep source-boundary facets are constrained not to
worsen; they are not reclassified as valid ordinary soil by this local module.
"""
from __future__ import annotations
import argparse, collections
from pathlib import Path
import numpy as np
import shapely
from scipy.sparse import coo_matrix, vstack
from p40r_clearance import DATA, TerrainIndex, classify_contact, load, save, sha
from p40r2_scenery import SourceCache, coplanar_collision_ownership
from p40r4_infrastructure import plane_height, finite_height_overlap, facet_digest
from p40r5_constraints import solve_facets, gradient_matrix


def finite_cap_rows(vertices, triangles, source_facets, collision_enabled=None):
    """Barycentric inequalities at EVERY vertex of finite XY intersections.

    Linear source/gen height difference has its extrema on these vertices;
    no projection outside a source triangle and no centroid-only test occurs.
    Only actual nonvertical supporting surfaces qualify as cap owners.
    """
    v=np.asarray(vertices,float);t=np.asarray(triangles,int);src=np.asarray(source_facets,float)
    if v.ndim!=2 or v.shape[1]!=3 or not np.isfinite(v).all() or t.ndim!=2 or t.shape[1]!=3 or np.any(t<0) or np.any(t>=len(v)):
        raise ValueError('Finite referenced generated triangular geometry required')
    if src.ndim!=3 or src.shape[1:]!=(3,3) or not len(src) or not np.isfinite(src).all():raise ValueError('Finite actual source facets required')
    enabled=np.ones(len(t),bool)if collision_enabled is None else np.asarray(collision_enabled,bool)
    if enabled.shape!=(len(t),):raise ValueError('Explicit per-facet collision policy required')
    n=np.cross(src[:,1]-src[:,0],src[:,2]-src[:,0]);length=np.linalg.norm(n,axis=1)
    if np.any(length<=1e-12)or np.any(abs(n[:,2])<.8*length):raise ValueError('Only actual nonvertical support owners qualify')
    gen=v[t];tree=shapely.STRtree(shapely.polygons(src[:,:,:2]));row=[];col=[];values=[];cap=[];witness=[]
    for gi,g in enumerate(gen):
        if not enabled[gi]:continue
        gp=shapely.Polygon(g[:,:2]);candidates=tree.query(gp,predicate='intersects')
        for si in candidates:
            poly=gp.intersection(shapely.Polygon(src[si,:,:2]))
            if poly.area<=1e-12:continue
            xy=shapely.get_coordinates(poly)
            bary=np.linalg.solve((g[1:,:2]-g[0,:2]).T,(xy-g[0,:2]).T).T
            weights=np.column_stack([1-bary.sum(1),bary]);upper=plane_height(src[si],xy)
            # Even currently noncrossing cells are included: fitting must not
            # create another penetration farther along the same finite source.
            for point,w,z in zip(xy,weights,upper):
                k=len(cap);row.extend([k]*3);col.extend(t[gi]);values.extend(w);cap.append(float(z))
                witness.append({'generated_local_face':gi,'source_local_face':int(si),'xy':point.tolist(),'source_z_m':float(z)})
    return coo_matrix((values,(row,col)),shape=(len(cap),len(v))).tocsr(),np.asarray(cap),witness


def reconstruct_support_patch(vertices,triangles,source_facets,seed_faces,*,collision_enabled,
                              protected_vertices=None,buffer_m=15.,maximum_downward_m=1.,time_limit_seconds=30.,support_clearance_m=5e-5):
    v=np.asarray(vertices,float);t=np.asarray(triangles,int);enabled=np.asarray(collision_enabled,bool)
    if not np.isfinite(buffer_m)or buffer_m<=0 or not np.isfinite(maximum_downward_m)or maximum_downward_m<=0 or not np.isfinite(support_clearance_m)or support_clearance_m<0:raise ValueError('Finite bounded generated design domain required')
    seeds=np.unique(np.asarray(seed_faces,int))
    if not len(seeds)or np.any(seeds<0)or np.any(seeds>=len(t)):raise ValueError('Actual existing source-contact seeds required')
    core=shapely.union_all(shapely.polygons(v[t[seeds],:2]));distance=shapely.distance(shapely.points(v[:,:2]),core)
    free=distance<buffer_m
    if protected_vertices is not None:
        p=np.asarray(protected_vertices,bool)
        if p.shape!=(len(v),):raise ValueError('Explicit per-vertex protected mask required')
        free &= ~p
    faces=np.union1d(np.flatnonzero(np.any(free[t],axis=1)),seeds);ids=np.unique(t[faces]);index=np.full(len(v),-1,int);index[ids]=np.arange(len(ids))
    local_t=index[t[faces]];local_v=v[ids];fixed={int(i):float(z)for i,z in enumerate(local_v[:,2])if not free[ids[i]]}
    caps,upper,proof=finite_cap_rows(local_v,local_t,source_facets,enabled[faces])
    # Fade the finite design separation to exactly zero at existing protected
    # source/road seam controls; never move them or introduce duplicate support.
    if not len(upper):
        return {'vertices':v.copy(),'triangles':t.copy(),'changed_vertices':np.empty(0,int),
            'report':{'candidate_passed':False,'solver':{'status':'No finite active support overlap; no vacuous construction pass'},'source_modified':False,'collision_disabled':False}}
    separation=support_clearance_m*np.maximum(0.,np.asarray(caps@free[ids].astype(float)).ravel())
    upper-=separation
    # A finite cap can contradict conserved soil heights independently of the
    # gradient approximation. Bound its minimum over the actual vertex box
    # first; this is a precise obstruction, not a generic LP-infeasible claim.
    minimum=local_v[:,2]-maximum_downward_m;maximum=local_v[:,2].copy()
    for i,zfixed in fixed.items():minimum[i]=maximum[i]=zfixed
    positive=caps.maximum(0);negative=caps.minimum(0)
    least=np.asarray(positive@minimum+negative@maximum).ravel();bad=np.flatnonzero(least-upper>1e-7)
    if len(bad):
        conflicts=[]
        for k in bad:
            columns=caps.getrow(k).indices
            conflicts.append({**proof[k],'minimum_permitted_soil_z_m':float(least[k]),'cap_z_m':float(upper[k]),
                'necessary_cap_or_fixed_height_relaxation_m':float(least[k]-upper[k]),
                'fixed_global_vertices':[int(ids[j])for j in columns if j in fixed]})
        return {'vertices':v.copy(),'triangles':t.copy(),'changed_vertices':np.empty(0,int),
            'report':{'candidate_passed':False,'solver':{'status':'Rejected before LP: fixed soil/finite support-cap contradiction',
                'candidate_passed':False,'infeasibility_scope':'Actual supplied vertex bounds and finite source caps; independent of gradient directions, not proof against alternative reconstruction/ownership'},
                'finite_cap_conflicts':conflicts,'source_modified':False,'collision_disabled':False}}
    g=gradient_matrix(local_v[:,:2],local_t);before=(g@local_v[:,2]).reshape(-1,2);norm=np.linalg.norm(before,axis=1)
    ordinary=norm<=1.+1e-8;oldsteep=np.flatnonzero(~ordinary);extra=[caps];limits=[upper]
    # Preserve the finite old steep-interface geometry limit without calling
    # it ordinary <=45degree terrain. Orient each inscribed polygon so the
    # old gradient lies at a vertex and is itself exactly feasible.
    for k in range(32):
        angle=np.arctan2(before[oldsteep,1],before[oldsteep,0])+(2*k+1)*np.pi/32
        block=g[2*oldsteep].multiply(np.cos(angle)[:,None])+g[2*oldsteep+1].multiply(np.sin(angle)[:,None])
        extra.append(block);limits.append(norm[oldsteep]*np.cos(np.pi/32))
    solve_faces=local_t[ordinary]if ordinary.any()else local_t
    solve_grade=1. if ordinary.any()else float(norm.max()/np.cos(np.pi/32))
    z,solver=solve_facets(local_v[:,:2],solve_faces,local_v[:,2],fixed,maximum_grade=solve_grade,
        lower=local_v[:,2]-maximum_downward_m,upper=local_v[:,2],extra_linear=(vstack(extra),np.concatenate(limits)),time_limit_seconds=time_limit_seconds)
    report={'schema':'nsjt-p40r5-finite-source-support-fit/1','candidate_passed':False,'solver':solver,
        'local_vertices':len(ids),'local_facets':len(faces),'ordinary_facets':int(ordinary.sum()),'inherited_steep_interface_facets':len(oldsteep),
        'finite_cap_constraints':len(upper),'support_clearance_design_m':support_clearance_m,'bounded_buffer_m':buffer_m,'maximum_downward_design_m':maximum_downward_m,
        'source_modified':False,'collision_disabled':False,'steep_interface_acceptance':'Not established here; only non-worsening enforced',
        'finite_cap_witnesses':proof}
    if z is None:return {'vertices':v.copy(),'triangles':t.copy(),'changed_vertices':np.empty(0,int),'report':report}
    out=v.copy();out[ids,2]=z
    actual=(g@z).reshape(-1,2);growth=np.linalg.norm(actual,axis=1)-norm
    violation=float(np.max(caps@z-upper,initial=0));changed=ids[abs(z-local_v[:,2])>1e-9]
    passed=bool(violation<=1e-7 and np.all(np.linalg.norm(actual[ordinary],axis=1)<=1+1e-7)and np.max(growth[~ordinary],initial=0)<=1e-7)
    report.update(candidate_passed=passed,changed_vertices=len(changed),maximum_downward_m=float(np.max(v[:,2]-out[:,2])),
        maximum_source_cap_residual_m=violation,maximum_old_steep_gradient_growth=float(np.max(growth[~ordinary],initial=0)),
        source_payload_changed=False,original_xy_preserved=bool(np.array_equal(v[:,:2],out[:,:2])))
    return {'vertices':out if passed else v.copy(),'triangles':t.copy(),'changed_vertices':changed if passed else np.empty(0,int),'report':report}


def inspect_active_source(source):
    r=source['record'];render=r.get('isRenderEnabled','omitted');collision=r.get('collisionType','omitted')
    return {'render_flag':render,'collisionType':collision,
            'ownership':('collision-only source support'if render is False and collision=='Visible Mesh Final'else
                         'inactive source'if render is False and collision=='None'else'Controller/default activation needs separate evidence'),
            'source_shape':source['shape'],'source_kind':source['kind']}


def build(output,geometry=None):
    output=Path(output)
    if output.exists():raise ValueError('Fresh generated infrastructure evidence required')
    geometry=Path(geometry or DATA/'p40r3/source_collision_owner01/geometry.npz');a=np.load(geometry)
    v,t,enabled=a['vertices'],a['triangles'],a['collision_enabled'];cs=load(DATA/'p40r4/infrastructure03/components.json')
    pending=[c for c in cs if not c['physical_disposition']['qualified']];sources=SourceCache();caps=[];selected=[];unknown=[]
    retained_pairs=load(DATA/'p40r3/source_collision_owner01/contacts.json')['pairs']
    try:
        for c in pending:
            src=sources.get(c['consumer']);tri=src['triangles'][c['source_facets']];n=np.cross(tri[:,1]-tri[:,0],tri[:,2]-tri[:,0]);length=np.linalg.norm(n,axis=1)
            active=inspect_active_source(src)
            relevant=[r for r in retained_pairs if r['consumer']==c['consumer']and r['source_facet']in c['source_facets']and r['generated_collision_enabled']and r['attribution']=='Unresolved new contact extent']
            good={int(i)for i,nn,ll in zip(c['source_facets'],n,length)if ll>1e-12 and abs(nn[2])>=.8*ll}
            cap_ids=sorted({r['source_facet']for r in relevant if r['source_facet']in good})
            if active['ownership']=='collision-only source support'and cap_ids:
                selected.append({**c,'contact_pair_count':sum(r['source_facet']in good for r in relevant),
                    'selected_actual_support_facets':cap_ids});caps.append(src['triangles'][cap_ids])
            pending_rows=[r for r in relevant if r['source_facet']not in good or active['ownership']!='collision-only source support']
            if pending_rows:unknown.append({'component':c['id'],'pair_count':len(pending_rows),'active_source':active,
                'physical_consequence':'Actual standing/open prop-to-soil contacts require finite planted function; cannot use a generic support-plane or global solid exemption',
                'source_facets':sorted({r['source_facet']for r in pending_rows}),'generated_faces':sorted({r['generated_face']for r in pending_rows})})
        protected=np.zeros(len(v),bool);protected[np.unique(t[~enabled])]=True
        # Preserve the actual finite soil patch on which the previously proved
        # node141 planted-contour contract depends. Source geometry alone being
        # unchanged does not preserve that contract after soil reconstruction.
        rootpath=DATA/'p40r4/roots07/root_catalog.json'
        root=next(r for r in load(rootpath)['regions']if r['consumer'].endswith(':141'))
        if root['status']!='Passed':raise ValueError('Qualified finite root-soil premise required')
        rootids=np.asarray(root['generated_soil_facet_ids'],int)
        reference=np.load(DATA/'p40r3/source_collision_owner01/geometry.npz')
        if not np.array_equal(t[rootids],reference['triangles'][rootids])or not np.array_equal(v[np.unique(t[rootids])],reference['vertices'][np.unique(t[rootids])]):
            raise ValueError('Retained node141 finite soil patch no longer matches proof input')
        protected[np.unique(t[rootids])]=True
        # All generated vertices on actual original road decks remain fixed.
        from p40r4_infrastructure import retained_road_index
        road,roadscope=retained_road_index(sources)
        for i,values in enumerate(road.sample(v)):
            if any(abs(v[i,2]-z)<=1e-5 for _,z in values):protected[i]=True
        fit=reconstruct_support_patch(v,t,np.concatenate(caps),sorted({i for c in selected for i in c['generated_faces']}),
            collision_enabled=enabled,protected_vertices=protected)
        result={'schema':'nsjt-p40r5-infrastructure-construction/1','input_geometry':str(geometry),'input_sha256':sha(geometry),
            'selected_support_components':[{'id':c['id'],'source_facets':c['selected_actual_support_facets']}for c in selected],'selected_retained_pairs':sum(c['contact_pair_count']for c in selected),
            'standing_prop_unknowns':unknown,'road_protection':roadscope,'fit':fit['report'],'native_acceptance':'Unknown',
            'retained_root_soil_premise':{'path':str(rootpath),'sha256':sha(rootpath),'actual_protected_soil_faces':rootids.tolist()},
            'readiness':'Blocked'if not fit['report']['candidate_passed']or unknown else'Finite support fit qualified; requires whole-world composition'}
        output.mkdir(parents=True)
        if fit['report']['candidate_passed']:
            # Original source owns support above a distinct generated render/soil
            # surface. Existing owner08 collision disposition stays exact; no new
            # collision flag is changed and no new co-owner priority is invented.
            np.savez_compressed(output/'geometry.npz',vertices=fit['vertices'],triangles=t,collision_enabled=enabled,
                parent_triangle=np.arange(len(t)),owners=a['owners'],roles=a['roles'])
            result['output_geometry_sha256']=sha(output/'geometry.npz')
            result['ownership_policy']='Original collider and generated soil remain geometrically distinct; inherited collision flags unchanged, protected source-owned seam controls fixed.'
        save(output/'review.json',result)
        return result
    finally:sources.close()


if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--output',type=Path,required=True);p.add_argument('--geometry',type=Path);args=p.parse_args()
    r=build(args.output,args.geometry);print({'readiness':r['readiness'],'selected_pairs':r['selected_retained_pairs'],'fit':r['fit']['solver']})
