"""Deterministic C2 quintic alignment candidates and full-width static metrics.

No native feasibility is inferred. Clearance is a separate required gate.
Uses existing numpy; no custom GIS stack or new dependencies.
"""
from __future__ import annotations
import math
import numpy as np
from p30_contracts import unit,vector,validate_port,validate_profile,fingerprint

def smooth(t):return t*t*t*(10+t*(-15+6*t))

def quintic(p0,p1,v0,v1,ts):
    """Zero endpoint acceleration; analytic position/first/second derivatives."""
    p0,p1,v0,v1=map(lambda x:np.asarray(x,float),(p0,p1,v0,v1))
    d=p1-p0
    coeff=np.array([p0,v0,np.zeros_like(p0),10*d-6*v0-4*v1,-15*d+8*v0+7*v1,6*d-3*v0-3*v1])
    t=np.asarray(ts,float)[:,None]
    pos=sum(coeff[i]*t**i for i in range(6))
    first=sum(i*coeff[i]*t**(i-1) for i in range(1,6))
    second=sum(i*(i-1)*coeff[i]*t**(i-2) for i in range(2,6))
    return pos,first,second

def alignment(start,end,profile,waypoints=(),tension=0.7):
    validate_port(start);validate_port(end);validate_profile(profile)
    a=vector(start['position_m']);b=vector(end['position_m'])
    points=np.array([a,*[vector(p) for p in waypoints],b])
    lengths=np.linalg.norm(np.diff(points[:,:2],axis=0),axis=1)
    if np.any(lengths<1):raise ValueError('Coincident or too-close routing waypoints')
    directions=[unit(start['outward_tangent_unit'])]
    for i in range(1,len(points)-1):directions.append(unit(points[i+1]-points[i-1]))
    directions.append(-unit(end['outward_tangent_unit']))
    # Shared derivatives normalized by physical pseudo-length give C2 joins.
    dirs=np.array(directions);dirs=dirs/np.linalg.norm(dirs[:,:2],axis=1)[:,None]
    all_p=[];all_d=[];all_dd=[]
    for i,L in enumerate(lengths):
        n=max(20,int(math.ceil(L/profile['sample_spacing_m']*2)))
        t=np.linspace(0,1,n+1)
        p,d,dd=quintic(points[i],points[i+1],dirs[i]*L*tension,dirs[i+1]*L*tension,t)
        if i:p,d,dd=p[1:],d[1:],dd[1:]
        all_p.extend(p);all_d.extend(d/L);all_dd.extend(dd/L**2)
    p=np.array(all_p);d=np.array(all_d);dd=np.array(all_dd)
    s=np.r_[0,np.cumsum(np.linalg.norm(np.diff(p,axis=0),axis=1))]
    # Resample actual arc length, include exact source endpoints. Retain dense
    # analytic metrics separately; geometry sampling never hides curve extremes.
    targets=np.r_[np.arange(0,s[-1],profile['sample_spacing_m']),s[-1]]
    q=np.array([np.interp(targets,s,p[:,j]) for j in range(3)]).T
    tangents=np.array([np.interp(targets,s,d[:,j]) for j in range(3)]).T
    tangents/=np.linalg.norm(tangents,axis=1)[:,None]
    h=np.linalg.norm(d[:,:2],axis=1)
    grade=d[:,2]/h
    curvature=np.abs(d[:,0]*dd[:,1]-d[:,1]*dd[:,0])/np.maximum(h**3,1e-15)
    # z'' with respect to horizontal arc length, and vertical profile curvature.
    dh=(d[:,0]*dd[:,0]+d[:,1]*dd[:,1])/np.maximum(h,1e-15)
    zss=(dd[:,2]*h-d[:,2]*dh)/np.maximum(h**3,1e-15)
    vk=np.abs(zss)/np.maximum((1+grade**2)**1.5,1e-15)
    return q,tangents,targets,{'dense_max_abs_grade':float(np.max(np.abs(grade))),
        'dense_max_horizontal_curvature_per_m':float(np.max(curvature)),
        'dense_max_vertical_curvature_per_m':float(np.max(vk)),
        'dense_samples':len(p),'min_parametric_horizontal_speed':float(h.min())}

def bank_angle(normal,tangent):
    t=unit(tangent);left=unit([-t[1],t[0],0]);up=unit(np.cross(t,left));n=unit(normal)
    return math.atan2(float(-n@left),float(n@up))

def frames_for(start,end,points,tangents,distances,profile):
    n=len(points);total=float(distances[-1]);transition=min(profile['transition_length_m'],total/3)
    bank0=bank_angle(start['surface_normal_unit'],tangents[0]);bank1=bank_angle(end['surface_normal_unit'],tangents[-1])
    w0=float(np.linalg.norm(vector(start['left_edge_m'])-vector(start['right_edge_m'])))
    w1=float(np.linalg.norm(vector(end['left_edge_m'])-vector(end['right_edge_m'])))
    frames=[]
    for i,(pos,t,s) in enumerate(zip(points,tangents,distances)):
        f0=1-smooth(min(1,float(s)/transition));f1=1-smooth(min(1,(total-float(s))/transition))
        bank=bank0*f0+bank1*f1;left=unit([-t[1],t[0],0]);up=unit(np.cross(t,left))
        lateral=left*math.cos(bank)+up*math.sin(bank);normal=unit(np.cross(t,lateral))
        width=profile['width_m']+(w0-profile['width_m'])*f0+(w1-profile['width_m'])*f1
        frames.append({'position':pos.tolist(),'tangent':t.tolist(),'normal':normal.tolist(),'width':float(width),
            'left':(pos+lateral*width/2).tolist(),'right':(pos-lateral*width/2).tolist(),
            'distance_m':float(s),'bank_radians':float(bank)})
    # Transport the entire source edge profile into a bounded transition. This
    # preserves crowned/nonplanar seams; flattening is generated design only.
    # Exact supplied source edge chains at two boundaries. Destination travel
    # points into its stage, opposite to that port's outward convention.
    for index,port,reverse in [(0,start,False),(-1,end,True)]:
        chain=port.get('edge_polyline_m',[port['right_edge_m'],port['left_edge_m']])
        chain=[list(p) for p in chain]
        left,right=vector(port['left_edge_m']),vector(port['right_edge_m'])
        if np.linalg.norm(vector(chain[0])-right)>np.linalg.norm(vector(chain[-1])-right):chain.reverse()
        if reverse:chain.reverse();left,right=right,left
        section=np.array(list(reversed(chain)))
        fractions=np.r_[0,np.cumsum(np.linalg.norm(np.diff(section,axis=0),axis=1))]
        fractions/=fractions[-1]
        endpoint=frames[index];et=vector(endpoint['tangent']);en=vector(endpoint['normal'])
        er=unit(np.cross(et,en));basis=np.array([et,er,en])
        linear=vector(endpoint['left'])[None,:]*(1-fractions[:,None])+vector(endpoint['right'])[None,:]*fractions[:,None]
        residual=(section-linear)@basis.T
        # Analytic native-source surface normals provide the continuation slope
        # at each edge vertex. No outside-source height ray is extrapolated.
        observations=port.get('incoming_cross_sections',[])
        normals=observations[0].get('surface_normals_unit',[]) if observations else []
        original=np.asarray(port.get('edge_polyline_m',chain),float)
        slope_correction=[]
        for pt in section:
            k=int(np.argmin(np.linalg.norm(original-pt,axis=1)))
            sn=normals[k] if k<len(normals) else None
            slope_correction.append(0. if sn is None else -(sn[0]*et[0]+sn[1]*et[1])/sn[2]-et[2])
        blend=min(float(profile.get('cross_section_transition_m',20)),total/4)
        for f in frames:
            distance=f['distance_m'] if index==0 else total-f['distance_m']
            if distance>blend:continue
            factor=1-smooth(distance/blend)
            ft=vector(f['tangent']);fn=vector(f['normal']);fr=unit(np.cross(ft,fn))
            base=vector(f['left'])[None,:]*(1-fractions[:,None])+vector(f['right'])[None,:]*fractions[:,None]
            sec=base+factor*(residual@np.array([ft,fr,fn]))
            sec[:,2]+=np.array(slope_correction)*distance*factor*(1 if index==0 else -1)
            f.update(cross_section=sec.tolist(),cross_section_fractions=fractions.tolist())
        frames[index].update(left=left.tolist(),right=right.tolist(),cross_section=section.tolist(),cross_section_fractions=fractions.tolist())
    return frames

def segment_distance(a,b,c,d):
    # Full 3D finite segment closest distance, robust parallel endpoint handling.
    u=b-a;v=d-c;w=a-c;aa=u@u;bb=u@v;cc=v@v;dd=u@w;ee=v@w;den=aa*cc-bb*bb
    if aa<1e-15 or cc<1e-15:return float(min(np.linalg.norm(a-c),np.linalg.norm(b-d)))
    s=np.clip((bb*ee-cc*dd)/den,0,1) if den>1e-12 else 0.
    t=np.clip((bb*s+ee)/cc,0,1);s=np.clip((bb*t-dd)/aa,0,1)
    return float(np.linalg.norm(w+s*u-t*v))

def assess(frames,dense,profile):
    p=np.array([f['position'] for f in frames]);width=np.array([f['width'] for f in frames]);s=np.array([f['distance_m'] for f in frames])
    ds=np.diff(s);bank=np.array([f['bank_radians'] for f in frames]);violations=[]
    measurements={**dense,'length_m':float(s[-1]),'elevation_change_m':float(p[-1,2]-p[0,2]),
        'max_abs_crossfall':float(np.max(np.abs(np.tan(bank)))),
        'max_bank_rate_radians_per_m':float(np.max(np.abs(np.diff(bank)/ds))),
        'min_width_m':float(width.min()),'max_width_m':float(width.max()),'sample_count':len(frames)}
    for label,value,limit in [
        ('longitudinal_grade',dense['dense_max_abs_grade'],profile['max_grade']),
        ('horizontal_curvature',dense['dense_max_horizontal_curvature_per_m'],1/profile['min_horizontal_radius_m']),
        ('vertical_curvature',dense['dense_max_vertical_curvature_per_m'],1/profile['min_vertical_radius_m']),
        ('crossfall',measurements['max_abs_crossfall'],profile['max_crossfall']),
        ('bank_rate',measurements['max_bank_rate_radians_per_m'],profile['max_bank_rate_radians_per_m'])]:
        if value>limit+1e-9:violations.append({'constraint':label,'observed':value,'limit':limit})
    # Full deck local Jacobian: reject reversed/degenerate triangle normals.
    l=np.array([f['left'] for f in frames]);r=np.array([f['right'] for f in frames])
    normals=np.cross(r[1:]-r[:-1],l[:-1]-r[:-1]);up=normals[:,2]
    if np.any(up<=1e-8):violations.append({'constraint':'folded_or_degenerate_deck_cells','count':int(np.sum(up<=1e-8))})
    # Nonadjacent swept-width segment clearance; broadphase boxes avoid O(N2)
    # geometric work. Nearby arc neighbours are excluded only for this self-test.
    collisions=[]
    for i in range(len(p)-1):
        separation=np.maximum(width[i],width)/2+profile['lateral_clearance_m']
        lo=np.minimum(p[i],p[i+1])-width[i]/2-profile['lateral_clearance_m'];hi=np.maximum(p[i],p[i+1])+width[i]/2+profile['lateral_clearance_m']
        mins=np.minimum(p[:-1],p[1:])-width[:-1,None]/2;maxs=np.maximum(p[:-1],p[1:])+width[:-1,None]/2
        indices=np.flatnonzero(np.all(maxs>=lo,axis=1)&np.all(mins<=hi,axis=1)&(s[:-1]-s[i]>max(25,3*width[i])))
        for j in indices:
            if segment_distance(p[i],p[i+1],p[j],p[j+1])<(width[i]+width[j])/2+profile['lateral_clearance_m']:
                collisions.append([i,int(j)])
        if len(collisions)>20:break
    if collisions:violations.append({'constraint':'nonlocal_deck_self_intersection','segment_pairs':collisions})
    measurements['self_intersection_pairs']=collisions
    return measurements,violations

def plan_candidate(start,end,profile,waypoints=(),tension=.7,label='direct'):
    points,tangents,s,dense=alignment(start,end,profile,waypoints,tension)
    frames=frames_for(start,end,points,tangents,s,profile)
    metrics,violations=assess(frames,dense,profile)
    identity={'algorithm':'quintic-profile-2','from_port':start,'to_port':end,'profile':profile,'waypoints':list(waypoints),'tension':tension}
    return {'schema':'nsjt-connection-candidate-1','id':'conn_'+fingerprint(identity)[:20],
        'from_port':start['id'],'to_port':end['id'],'label':label,'waypoints':list(waypoints),'tension':tension,
        'frames':frames,'metrics':metrics,'violations':violations,'feasibility':'Rejected' if violations else 'GeometryQualified_ClearancePending',
        'native_acceptance':'Unknown','elevation_provenance':'Generated design between measured port elevations',
        'environment_policy':'Explicit generated corridor; terrain and clearance gate pending',
        'unresolved_constraints':['source obstacle/forest/terrain clearance','exact full-width source seam','native collision/contact']}

def alternatives(start,end,profile):
    a=vector(start['position_m']);b=vector(end['position_m']);distance=np.linalg.norm(b[:2]-a[:2])
    plans=[('direct',[])]
    for offset in (500.,1200.,2400.):
        for side in (-1,1):
            axis=unit([*(b-a)[:2],0]);left=np.array([-axis[1],axis[0],0])
            middle=(a+b)/2+left*offset*side
            plans.append(('detour_'+str(int(offset))+'_'+str(side),[middle.tolist()]))
    result=[]
    for label,waypoints in plans:
        for tension in (.4,.7,1.0):
            result.append(plan_candidate(start,end,profile,waypoints,tension,label))
    return sorted(result,key=lambda c:(bool(c['violations']),len(c['violations']),c['metrics']['length_m'],c['id']))
