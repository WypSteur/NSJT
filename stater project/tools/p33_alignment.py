"""Bounded deterministic reconstruction of GIS-informed generated-only roads.

Quintic interpolating B-splines satisfy measured headings and zero generated
endpoint second derivatives. Internal anchors and endpoint position MOVE during
constrained optimization. No original road or stage is rescaled or deformed.
"""
import math
import numpy as np
from scipy.interpolate import make_interp_spline,PPoly
from scipy.optimize import minimize
from scipy.spatial import cKDTree
from numpy.polynomial import Polynomial
from shapely.geometry import LineString


def unit(v):
    a=np.asarray(v,float);n=np.linalg.norm(a)
    if n<1e-10:raise ValueError('Zero tangent')
    return a/n


def geographic_features(route,max_points=8,tolerance_m=450.):
    raw=np.asarray(route['local_xy_m'],float)
    reduced=np.asarray(LineString(raw).simplify(tolerance_m,preserve_topology=False).coords)
    # Remove least significant triangle-area anchors until bounded dimensionality.
    while len(reduced)>max_points:
        a=reduced[1:-1]-reduced[:-2];b=reduced[2:]-reduced[1:-1]
        score=np.abs(a[:,0]*b[:,1]-a[:,1]*b[:,0])
        reduced=np.delete(reduced,1+int(np.argmin(score)),axis=0)
    if len(reduced)<5:
        s=np.r_[0,np.cumsum(np.linalg.norm(np.diff(raw,axis=0),axis=1))]
        at=np.linspace(0,s[-1],5);reduced=np.column_stack([np.interp(at,s,raw[:,i]) for i in range(2)])
    segments=np.diff(reduced,axis=0);lengths=np.linalg.norm(segments,axis=1)
    # Long straights contract more than short important bends. This is an
    # initial design scaffold, NOT uniform contraction of an OSM vertex chain.
    design_lengths=np.sqrt(lengths*400.)
    scaffold=np.r_[[[0.,0.]],np.cumsum(segments/lengths[:,None]*design_lengths[:,None],axis=0)]
    return {'source_reduced_xy_m':reduced.tolist(),'source_reduced_segment_lengths_m':lengths.tolist(),
            'initial_design_segment_weights_m':design_lengths.tolist(),'scaffold':scaffold,
            'source_route_id':route['id'],'source_bridge_way_ids':route['bridge_way_ids'],
            'source_tunnel_way_ids':route['tunnel_way_ids'],'road_class_sequence':route['road_class_sequence'],
            'rural_fraction':route['rural_zoning_fraction'],'generalization_tolerance_m':tolerance_m,
            'meaning':'GIS-derived major-bend sequence; length weights generated, not survey coordinates'}


def make_curve(controls,headings,speeds):
    n=len(controls);t=np.linspace(0,1,n)
    return make_interp_spline(t,np.asarray(controls,float),k=5,
        bc_type=([(1,unit(headings[0])*speeds[0]),(2,[0.,0.])],[(1,unit(headings[1])*speeds[1]),(2,[0.,0.])]))


def sample_curve(curve,n=1201):
    t=np.linspace(0,1,n);xy=curve(t);d=curve(t,1);dd=curve(t,2)
    speed=np.linalg.norm(d,axis=1);cross=d[:,0]*dd[:,1]-d[:,1]*dd[:,0]
    k=np.abs(cross)/np.maximum(speed,1e-12)**3
    s=np.r_[0,np.cumsum(np.linalg.norm(np.diff(xy,axis=0),axis=1))]
    return t,xy,d,dd,s,k


def curvature_extrema(curve,half_width=3.):
    """Piecewise polynomial critical-point checks, normalized for conditioning."""
    pp=[PPoly.from_spline((curve.t,curve.c[:,axis],curve.k)) for axis in range(2)]
    checks=[];all_k=[];min_speed=float('inf')
    for i,(lo,hi) in enumerate(zip(pp[0].x,pp[0].x[1:])):
        h=hi-lo
        if h<=1e-12:continue
        x,y=[Polynomial(p.c[:,i][::-1]*h**np.arange(p.c.shape[0])) for p in pp]
        dx,dy=x.deriv(),y.deriv();a=dx*dy.deriv()-dy*dx.deriv();b=dx*dx+dy*dy
        extremum=2*a.deriv()*b-3*a*b.deriv();roots=[]
        for poly in (extremum,b.deriv()):
            roots.extend(float(r.real) for r in poly.roots() if abs(r.imag)<1e-7 and 0<r.real<1)
        t=np.unique(np.r_[0,1,roots,np.linspace(0,1,33)])
        bs=b(t);speed=np.sqrt(np.maximum(bs,0))/h
        if bs.min()<=1e-12:return {'passed':False,'reason':'Stationary/cusped parameterization','max_curvature_per_m':float('inf')}
        k=np.abs(a(t))/bs**1.5
        min_speed=min(min_speed,float(speed.min()));all_k.extend(k.tolist())
        checks.extend({'u':float(lo+q*h),'curvature_per_m':float(v)} for q,v in zip(t,k))
    maximum=max(all_k);inner=1/maximum-half_width if maximum else None
    return {'method':'Normalized piece polynomial roots + endpoints + dense cross-check; floating numerical screening',
            'max_curvature_per_m':maximum,'minimum_center_radius_m':None if maximum<1e-12 else 1/maximum,
            'minimum_inner_edge_radius_m':inner,'min_parameter_speed_m':min_speed,'extrema':checks,
            'passed':min_speed>1,'radius_evidence':'Numerical continuous-piece extrema, not a formal interval-arithmetic proof'}


def optimize(route,start_xy,headings,target_length,seed=0,minimum_radius=80.,max_iterations=100,envelope_half_width=3.5):
    features=geographic_features(route);scaffold=features['scaffold'];total=np.linalg.norm(np.diff(scaffold,axis=0),axis=1).sum()
    base=np.asarray(start_xy)+scaffold*(target_length/total*.90)
    # Deterministic alternatives move control points, not add decorative hairpins.
    rng=np.random.default_rng(seed);initial=base.copy()
    for i in range(1,len(base)-1):initial[i]+=rng.normal(0,target_length*.008,2)
    n=len(base);anchor=np.asarray(start_xy,float)
    # Optimize relative normalized coordinates to avoid large world-coordinate conditioning.
    ref=(base-anchor)/target_length
    initial_vars=np.r_[((initial[1:]-anchor)/target_length).ravel(),.75,.75]
    deviation=.12
    bounds=[(v-deviation,v+deviation) for v in ref[1:].ravel()]+[(.25,1.8),(.25,1.8)]
    def curve_for(v):
        pts=np.vstack(([0,0],v[:-2].reshape(-1,2)))*target_length+anchor
        return make_curve(pts,headings,v[-2:]*target_length)
    def stats(v,count=161):return sample_curve(curve_for(v),count)
    evaluations=0
    def objective(v):
        nonlocal evaluations
        evaluations+=1
        t,xy,d,dd,s,k=stats(v)
        fidelity=float(np.mean((v[:-2]-ref[1:].ravel())**2))
        return ((s[-1]/target_length-1)*3)**2+fidelity*2+float(np.mean((k*minimum_radius)**2))*.015
    def constraints(v):
        t,xy,d,dd,s,k=stats(v,201)
        speed=np.linalg.norm(d,axis=1)/target_length
        # A 12% curvature reserve allows denser/critical-point refinement later.
        return np.r_[.88-k*minimum_radius,speed-.025,s[-1]/target_length-.90,1.10-s[-1]/target_length]
    result=minimize(objective,initial_vars,method='SLSQP',bounds=bounds,
                    constraints=[{'type':'ineq','fun':constraints}],options={'maxiter':max_iterations,'ftol':1e-8,'disp':False})
    curve=curve_for(result.x);t,xy,d,dd,s,k=sample_curve(curve,2401)
    exact=curvature_extrema(curve,envelope_half_width)
    width=LineString(xy).buffer(envelope_half_width)
    # Check nonlocal swept width, not validity of a unioned buffer alone.
    max_segment=float(np.diff(s).max());diameter=2*envelope_half_width
    near=cKDTree(xy).query_pairs(diameter+2*max_segment,output_type='ndarray')
    nonlocal_pairs=near[np.abs(s[near[:,1]]-s[near[:,0]])>2*diameter] if len(near) else []
    overlaps=[]
    for i,j in nonlocal_pairs:
        if i>=len(xy)-1 or j>=len(xy)-1:continue
        distance=LineString(xy[i:i+2]).distance(LineString(xy[j:j+2]))
        if distance<diameter:overlaps.append([int(i),int(j),float(distance)])
    violations=[]
    if not LineString(xy).is_simple:violations.append('centerline_self_intersection')
    if not width.is_valid:violations.append('road_envelope_invalid')
    if overlaps:violations.append('nonlocal_full_width_self_overlap')
    if exact.get('minimum_inner_edge_radius_m',0)<minimum_radius:violations.append('horizontal_radius')
    if not .90*target_length<=s[-1]<=1.10*target_length:violations.append('target_band')
    if exact.get('min_parameter_speed_m',0)<=1:violations.append('parameter_stationarity')
    controls=np.vstack((anchor,result.x[:-2].reshape(-1,2)*target_length+anchor))
    return {'curve':curve,'controls':controls,'xy':xy,'t':t,'derivatives':d,'chainage':s,
            'report':{'schema':'nsjt-p33-xy-1','route_id':route['id'],'seed':seed,'target_length_m':target_length,
                'length_m':float(s[-1]),'minimum_required_inner_radius_m':minimum_radius,
                'curvature':exact,'violations':violations,'passed':not violations,
                'optimizer_success':bool(result.success),'optimizer_message':str(result.message),'iterations':int(result.nit),'function_evaluations':evaluations,
                'objective':float(result.fun),'control_points_world_m':controls.tolist(),'initial_scaffold_world_m':base.tolist(),
                'self_width_check':{'half_width_m':envelope_half_width,'nonlocal_overlaps':overlaps,'local_neighbor_exclusion_chainage_m':2*diameter},
                'geographic_design_scaffold_hausdorff_m':float(LineString(xy).hausdorff_distance(LineString(base))),
                'maximum_control_movement_from_scaffold_m':float(np.linalg.norm(controls-base,axis=1).max()),
                'finite_search_bounds':{'internal_and_endpoint_xy_delta_fraction_of_target':deviation,'tangent_speed_fraction':[.25,1.8]},
                'geographic_features':{k:v for k,v in features.items() if k!='scaffold'},
                'global_optimality':'Not claimed; bounded deterministic multi-start local constrained optimization',
                'full_width_clearance':'Pending actual source/forest/terrain checks','native_contact':'Unknown'}}
