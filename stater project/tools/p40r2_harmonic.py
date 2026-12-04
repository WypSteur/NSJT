"""Bounded source-rim fairing on actual generated topology.

This changes generated construction, not a scalar error label. A fixed 20m
source neighborhood receives a positive-weight discrete Dirichlet solve between
source-qualified rims and retained outer/collar/road controls. Incompatible
branches remain explicit blockers; there is no averaging of fixed controls.
It is a mesh-graph design surface, not a claimed continuous DEM interpolant.
"""
from pathlib import Path
import argparse,json,time
import numpy as np
from scipy.sparse import coo_matrix
from scipy.sparse.linalg import spsolve
from p40_context import load,save,sha
from p40r_terrain import SegmentConstraints
from p40_terrain import boundary_edges

DEFAULT={'band_width_m':20.,'control_tolerance_m':1e-5,'maximum_residual_m':1e-7,'maximum_new_soil_slope_degrees':45.,'source_band_role':4}

def solve_band(vertices,triangles,roles,source,road,config=None):
    c=dict(DEFAULT,**(config or {}));v=np.asarray(vertices,float).copy();old=v.copy();t=np.asarray(triangles,int);roles=np.asarray(roles).copy();ds,zs,_=source.nearest(v[:,:2]);dr,zr,_=road.nearest(v[:,:2]);ordinary=roles==0
    band=ordinary&np.any(ds[t]<c['band_width_m'],axis=1);selected=np.zeros(len(v),bool);selected[np.unique(t[band])]=True
    protected=np.zeros(len(v),bool);protected[np.unique(t[~ordinary])]=True
    outer=ds>=c['band_width_m'];rim=ds<c['control_tolerance_m'];deck=dr<c['control_tolerance_m'];edge=boundary_edges(v,t);external=np.zeros(len(v),bool);external[np.unique(edge)]=True
    conflict=rim&deck&(abs(zs-zr)>.1);conflict|=rim&protected&(abs(v[:,2]-zs)>.1)
    fixed=outer|rim|deck|protected|external|~selected|conflict
    # Source-qualified upper rims apply only on their declared branch and may
    # not displace a protected road/collar control at the same XY.
    pin=rim&selected&~protected&~deck&~conflict;v[pin,2]=zs[pin]
    pinroad=deck&selected&~protected&~conflict;v[pinroad,2]=zr[pinroad]
    free=np.flatnonzero(~fixed);index=np.full(len(v),-1,int);index[free]=np.arange(len(free));edge=np.unique(np.sort(np.r_[t[:,[0,1]],t[:,[1,2]],t[:,[2,0]]],axis=1),axis=0);length=np.linalg.norm(v[edge[:,1],:2]-v[edge[:,0],:2],axis=1)
    if np.any(length<=1e-12):raise ValueError('Vertical edge requires separate 3D-sheet ownership before height fairing')
    weight=1/length;degree=np.zeros(len(v));np.add.at(degree,edge[:,0],weight);np.add.at(degree,edge[:,1],weight)
    if np.any(degree[free]<=0):raise ValueError('Unanchored source-band vertex')
    ii=[];jj=[];data=[];rhs=np.zeros(len(free))
    for a,b in((edge[:,0],edge[:,1]),(edge[:,1],edge[:,0])):
        take=index[a]>=0;aa=a[take];bb=b[take];w=weight[take];internal=index[bb]>=0
        ii.extend(index[aa[internal]]);jj.extend(index[bb[internal]]);data.extend(-w[internal]);np.add.at(rhs,index[aa[~internal]],w[~internal]*v[bb[~internal],2])
    ii.extend(np.arange(len(free)));jj.extend(np.arange(len(free)));data.extend(degree[free]);matrix=coo_matrix((data,(ii,jj)),shape=(len(free),len(free))).tocsr()
    if len(free):v[free,2]=spsolve(matrix,rhs)
    if not np.isfinite(v).all():raise ValueError('Nonfinite/unanchored harmonic source band')
    # Independently recompute the local weighted mean from actual edge pairs.
    weighted=np.zeros(len(v));np.add.at(weighted,edge[:,0],weight*v[edge[:,1],2]);np.add.at(weighted,edge[:,1],weight*v[edge[:,0],2]);residual=abs(v[free,2]-weighted[free]/degree[free])
    def slopes(q):
        n=np.cross(q[:,1]-q[:,0],q[:,2]-q[:,0]);return np.degrees(np.arctan2(np.linalg.norm(n[:,:2],axis=1),abs(n[:,2])))
    before=slopes(old[t[band]]);after=slopes(v[t[band]]);worsened=(after>c['maximum_new_soil_slope_degrees'])&(after>before+1e-7);roles[band]=c['source_band_role']
    conflicts=np.flatnonzero(conflict&selected);source_error=abs(v[pin,2]-zs[pin]);boundary_fixed=~(pin|pinroad|~fixed)
    if not np.array_equal(v[boundary_fixed],old[boundary_fixed])or not np.array_equal(v[:,:2],old[:,:2]):raise ValueError('Protected/outer boundary changed')
    report={'schema':'nsjt-p40r2-source-band-construction/1','config':c,'band_triangles':int(band.sum()),'free_vertices':len(free),'source_rim_pins':int(pin.sum()),'road_pins':int(pinroad.sum()),'source_control_max_error_m':float(source_error.max(initial=0)),'maximum_discrete_weighted_mean_residual_m':float(residual.max(initial=0)),'maximum_generated_z_change_m':float(abs(v[:,2]-old[:,2]).max(initial=0)),'fixed_control_conflicts':len(conflicts),'conflict_examples':[{'vertex':int(i),'world_xyz':old[i].tolist(),'source_z':float(zs[i]),'road_z':float(zr[i]),'protected_other_sheet':bool(protected[i])}for i in conflicts[:30]],'maximum_slope_before_degrees':float(before.max(initial=0)),'maximum_slope_after_degrees':float(after.max(initial=0)),'new_slope_violations':int(worsened.sum()),'outer_controls_unchanged':True,'original_source_changed':False,'original_road_changed':False,'triangles_added':0,'domain_policy':'Fixed20m neighborhood of actual source segments, declared before error screening; not a failed-query relabel','accuracy_policy':'Actual positive-weight graph Dirichlet construction with independent weighted-mean residual and exact controls; not a scalar DEM interpolation claim','separate_required_gates':['Full actual source/Forest/road clearance','Qualified multivalued collar/source ownership','Native landscape appearance/contact'],'construction_gate':'Passed'if not len(conflicts)and not worsened.any()and residual.max(initial=0)<=c['maximum_residual_m']else'Blocked'}
    return v,roles,report

def run(geometry,reference,output,config=None):
    geometry=Path(geometry);reference=Path(reference);output=Path(output)
    if output.exists():raise ValueError('Fresh source-band output required')
    start=time.perf_counter();a=np.load(geometry);constraints=np.load(reference/'active_constraints.npz');source=SegmentConstraints(constraints['segments'],upper_exterior_ownership=True);road=SegmentConstraints(constraints['road_edges']);v,roles,r=solve_band(a['vertices'],a['triangles'],a['roles'],source,road,config)
    output.mkdir(parents=True);arrays={k:a[k]for k in a.files};arrays.update(vertices=v,roles=roles);np.savez_compressed(output/'geometry.npz',**arrays);r.update(input_hashes={str(p):sha(p)for p in(geometry,reference/'active_constraints.npz',Path(__file__))},output_geometry_sha256=sha(output/'geometry.npz'));save(output/'report.json',r);save(output/'metrics.json',{'elapsed_seconds':time.perf_counter()-start});return r

if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--geometry',required=True,type=Path);p.add_argument('--reference',required=True,type=Path);p.add_argument('--output',required=True,type=Path);a=p.parse_args();r=run(a.geometry,a.reference,a.output);print(json.dumps({k:r[k]for k in('construction_gate','band_triangles','free_vertices','fixed_control_conflicts','new_slope_violations','maximum_generated_z_change_m')}))
