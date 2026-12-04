"""Bounded local refinement of ordinary hybrid terrain domains.

Roles are inherited from the ownership compiler. This tool cannot relabel a
failed heightfield sample as a 3D surface. Multivalued domains need their own
construction controls and independent clearance, not this scalar-field test.
"""
from pathlib import Path
import argparse,json,time
import numpy as np
from p40_context import load,save,sha
from p40r_terrain import split_edges,SegmentConstraints

DEFAULT={'maximum_triangles':600000,'maximum_passes':3,'near_band_m':80.,'middle_band_m':500.,'near_error_m':.10,'middle_error_m':.50,'far_error_m':2.}

def screen(vertices,triangles,roles,field,source,road,config=None):
    c=dict(DEFAULT,**(config or {}));ids=np.flatnonzero(np.asarray(roles)==0);q=np.asarray(vertices)[np.asarray(triangles)[ids]]
    if not len(ids):return np.zeros(len(triangles)),{'ordinary_triangles':0,'samples':0,'over_tolerance':0,'maximum_error_m':0.,'excluded_roles':'Must pass separate explicit 3D controls'}
    xy=np.concatenate([q[:,[0,1],:2].mean(1),q[:,[1,2],:2].mean(1),q[:,[2,0],:2].mean(1),q[:,:,:2].mean(1)])
    linear=np.concatenate([q[:,[0,1],2].mean(1),q[:,[1,2],2].mean(1),q[:,[2,0],2].mean(1),q[:,:,2].mean(1)])
    value=field(xy);value=value['z']if isinstance(value,dict)else value
    ds=source.nearest(xy)[0];dr=road.nearest(xy)[0]
    tolerance=np.where(dr<c['near_band_m'],c['near_error_m'],np.where(dr<c['middle_band_m'],c['middle_error_m'],c['far_error_m']));tolerance[ds<20]=np.minimum(tolerance[ds<20],c['near_error_m'])
    error=abs(value-linear)
    if not np.isfinite(error).all():raise ValueError('Ordinary terrain field lacks finite reference')
    ratio=np.zeros(len(triangles));ratio[ids]=(error/tolerance).reshape(4,-1).max(0)
    worst=np.argsort(-error)[:20];bands={}
    for label,mask in [('source_lt20m',ds<20),('road_lt80m',dr<80),('road_80to500m',(dr>=80)&(dr<500)),('road_ge500m',dr>=500)]:
        bands[label]={'samples':int(mask.sum()),'over_tolerance':int(((error>tolerance)&mask).sum()),'maximum_error_m':float(error[mask].max(initial=0))}
    return ratio,{'ordinary_triangles':len(ids),'samples':len(error),'over_tolerance':int((error>tolerance).sum()),'maximum_error_m':float(error.max()),'bands':bands,'worst':[{'triangle':int(ids[i%len(ids)]),'world_xy':xy[i].tolist(),'actual_z':float(linear[i]),'intended_z':float(value[i]),'error_m':float(error[i]),'tolerance_m':float(tolerance[i])}for i in worst],'excluded_role_counts':{str(int(k)):int(sum(np.asarray(roles)==k))for k in np.unique(roles)if k!=0},'excluded_roles':'Not accepted by this test; explicit construction and intersection controls required'}

def refine(vertices,triangles,roles,owners,parents,field,source,road,config=None):
    c=dict(DEFAULT,**(config or {}));v=np.asarray(vertices).copy();t=np.asarray(triangles).copy();roles=np.asarray(roles).copy();owners=np.asarray(owners).copy();parents=np.asarray(parents).copy();history=[]
    for iteration in range(c['maximum_passes']+1):
        ratio,report=screen(v,t,roles,field,source,road,c);report.update(iteration=iteration,triangles=len(t));history.append(report)
        if not np.any(ratio>1)or iteration==c['maximum_passes']:break
        # One longest edge per failing ordinary facet, with conforming splits
        # of its neighbors. This is a local bounded allocation, not uniform
        # subdivision or a global resolution/cap increase.
        bad=t[ratio>1];edge=np.stack((bad[:,[0,1]],bad[:,[1,2]],bad[:,[2,0]]),axis=1);length=np.linalg.norm(v[edge[:,:,1],:2]-v[edge[:,:,0],:2],axis=2)
        marked={tuple(sorted(map(int,e)))for e in edge[np.arange(len(bad)),length.argmax(1)]}
        all_edges=np.sort(np.stack((t[:,[0,1]],t[:,[1,2]],t[:,[2,0]]),axis=1).reshape(-1,2),axis=1)
        unique,count=np.unique(all_edges,axis=0,return_counts=True);boundary={tuple(e)for e in unique[count==1]}
        locked=set(boundary)
        for f,r in zip(t,roles):
            if r!=0:locked.update(tuple(sorted(map(int,e)))for e in(f[[0,1]],f[[1,2]],f[[2,0]]))
        predicted=len(t)+sum(tuple(e)in marked for e in all_edges)
        if predicted>c['maximum_triangles']:
            report['stop_reason']='Local conforming split would exceed unchanged triangle cap';report['predicted_triangles']=predicted;break
        xy,newt,origin=split_edges(v[:,:2],t,np.arange(len(t)),marked)
        ordered=sorted(marked);z=np.array([(v[a,2]+v[b,2])*.5 for a,b in ordered]);free=np.array([e not in locked for e in ordered])
        if free.any():
            value=field(xy[len(v):][free]);z[free]=value['z']if isinstance(value,dict)else value
        v=np.r_[v,np.c_[xy[len(v):],z]];t=newt;roles=roles[origin];owners=owners[origin];parents=parents[origin]
        report['split_edges']=len(marked);report['locked_interface_splits']=int((~free).sum())
    return dict(vertices=v,triangles=t,roles=roles,owners=owners,parent_triangle=parents),{'schema':'nsjt-p40r2-domain-refinement/1','config':c,'history':history,'ordinary_error_gate':'Passed'if history[-1]['over_tolerance']==0 else'Blocked','whole_world_gate':'Requires all separate 3D, source, road, topology and dependency gates','roles_changed':False}

def run(geometry,reference,context,receipt,output,config=None):
    from p40r_visibility import reconstructed_field,verified_context
    geometry=Path(geometry);reference=Path(reference);output=Path(output)
    if output.exists():raise ValueError('Fresh refinement output required')
    a=np.load(geometry);ctx=verified_context(context);frames=load(ctx['candidate_path'])['frames'];field,dem,replay=reconstructed_field(ctx,frames,reference,receipt);constraints=np.load(reference/'active_constraints.npz');source=SegmentConstraints(constraints['segments'],upper_exterior_ownership=True);road=SegmentConstraints(constraints['road_edges']);start=time.perf_counter()
    try:result,report=refine(*(a[k]for k in('vertices','triangles','roles','owners','parent_triangle')),field,source,road,config)
    finally:dem.close()
    output.mkdir(parents=True);np.savez_compressed(output/'geometry.npz',**result);report.update(input_geometry_sha256=sha(geometry),reference=replay,code_sha256=sha(__file__),output_sha256=sha(output/'geometry.npz'));save(output/'report.json',report);save(output/'metrics.json',{'elapsed_seconds':time.perf_counter()-start});return report

if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--geometry',required=True,type=Path);p.add_argument('--reference',required=True,type=Path);p.add_argument('--context',required=True,type=Path);p.add_argument('--receipt',required=True,type=Path);p.add_argument('--output',required=True,type=Path);a=p.parse_args();r=run(a.geometry,a.reference,a.context,a.receipt,a.output);print(json.dumps({'gate':r['ordinary_error_gate'],'history':[{k:q[k]for k in('iteration','triangles','over_tolerance','maximum_error_m')}for q in r['history']]}))
