"""Finite obstruction views of the failed R4 inset; never a release gate.

All plotted facets and cross-sections come from pinned finite geometry. The
three-metre road prism is the existing declared design screen, not a measured
vehicle height or a claim that complete clearance has passed.
"""
from pathlib import Path
import argparse
import numpy as np
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.collections import LineCollection
from matplotlib.patches import Patch
from mpl_toolkits.mplot3d.art3d import Poly3DCollection, Line3DCollection
from p40_context import DATA, load, save, sha
from p40r3_branches import plane_section
from p40r4_inset import fixed_edge_obstructions

COLORS={'source':'#bc814c','road':'#202c42','envelope':'#559de8',
        'inset':'#23ad91','ring':'#e4ad43','retained':'#969ca3','blocked':'#d11a70'}


def display_clip(triangles, lower, upper):
    """Clip finite display polygons; no model vertex is changed or extrapolated."""
    polygons=[]
    for triangle in triangles:
        points=list(triangle)
        for axis in range(3):
            for bound,sign in ((lower[axis],1),(upper[axis],-1)):
                result=[]
                for a,b in zip(points,points[1:]+points[:1]):
                    da,db=sign*(a[axis]-bound),sign*(b[axis]-bound)
                    if da>=0:result.append(a)
                    if (da>=0)!=(db>=0):result.append(a+(b-a)*da/(da-db))
                points=result
                if not points:break
            if not points:break
        if len(points)>=3:polygons.append(np.asarray(points))
    return polygons


def finite_selection(triangles, center, basis, bounds):
    q=np.asarray(triangles,float)
    if not np.isfinite(q).all():raise ValueError('Finite preview facets required')
    xy=(q[:,:,:2]-center)@basis
    lo,hi=xy.min(1),xy.max(1)
    x0,y0,x1,y1=bounds
    return np.flatnonzero((hi[:,0]>=x0)&(lo[:,0]<=x1)&(hi[:,1]>=y0)&(lo[:,1]<=y1))


def build(inset, output):
    inset,output=Path(inset),Path(output)
    if output.exists():raise ValueError('Fresh obstruction evidence directory required')
    report=load(inset/'report.json');a=np.load(inset/'local_construction.npz')
    if report['construction_gate']!='Blocked':raise ValueError('This is a failed-inset diagnostic, not a success preview')
    center=np.asarray(report['config']['center_xy']);basis=np.asarray(report['basis_columns'])
    local=a['new_local_vertices'];v=a['new_world_vertices'];t=a['new_faces'];n=int(a['ring_face_count'])
    bounds=[-75,-8,50,42]
    sourcepath=DATA/'p40/context01/boundaries.npz'
    priorpath=DATA/'p40r3/coverage_composition03/geometry.npz'
    roadpath=DATA/'p33/engineering03/haruna_akagi_3_7500_3301/geometry.npz'
    source=np.load(sourcepath)['source_triangles'];prior=np.load(priorpath);road=np.load(roadpath)
    sq=source;gq=prior['vertices'][prior['triangles']];rq=road['vertices'][road['triangles']]
    ids={'source':finite_selection(sq,center,basis,bounds),
         'retained':finite_selection(gq,center,basis,bounds),
         'road':finite_selection(rq,center,basis,bounds)}
    surfaces={'source':sq[ids['source']], 'retained':gq[ids['retained']],
              'road':rq[ids['road']], 'ring':v[t[:n]],'inset':v[t[n:]]}
    # Actual top-facing deck facets only; do not extend a plan-view rectangle
    # across road bends or infer full collision clearance from these pictures.
    deck=surfaces['road'];norm=np.cross(deck[:,1]-deck[:,0],deck[:,2]-deck[:,0])
    deck=deck[norm[:,2]>1e-8];top=deck+np.array([0,0,3.])
    surfaces['envelope']=top
    obstructions=fixed_edge_obstructions(a);worst=obstructions[0]
    pair=np.asarray(worst['world_xyz']);mid=pair.mean(0)
    output.mkdir(parents=True)
    def relative(q):
        q=q.copy();q[...,:2]=(q[...,:2]-center)@basis;return q
    def draw(ax,name,alpha=.7,limits=((-75,-8,655),(50,42,690))):
        q=display_clip(relative(surfaces[name]),*limits)
        if q:ax.add_collection3d(Poly3DCollection(q,facecolors=COLORS[name],edgecolors=COLORS[name],linewidths=.12,alpha=alpha))
    legend=[Patch(color=COLORS[k],label=label)for k,label in [
        ('source','Immutable original mountain sheet'),('road','Frozen physical road'),
        ('envelope','Declared road +3 m design prism'),('inset','Actual finite P33 inset'),
        ('ring','New transition ring (FAILED)'),('blocked','Fixed edges requiring >45 degrees')]]
    fig=plt.figure(figsize=(14,9));ax=fig.add_subplot(111,projection='3d')
    draw(ax,'source',.25);draw(ax,'ring',.65);draw(ax,'inset',.95);draw(ax,'road',.95);draw(ax,'envelope',.13)
    bad=np.asarray([r['world_xyz']for r in obstructions])
    ax.add_collection3d(Line3DCollection(relative(bad),colors=COLORS['blocked'],linewidths=2.))
    p=relative(pair);ax.scatter(p[:,0],p[:,1],p[:,2],s=22,color=COLORS['blocked'])
    ax.text(*p[0], ' Worst imposed rim edge\n0.151 m XY / 0.546 m rise',fontsize=8)
    cross=np.array([center[0],center[1],666.693899624]);upper=cross.copy();upper[2]=675.841742443
    for point,label,color in [(cross,'Frozen road edge z=666.694',COLORS['road']),
                              (upper,'Original upper sheet z=675.842',COLORS['source'])]:
        pos=relative(point);ax.scatter(*pos,color=color,s=35);ax.text(*pos,' '+label,fontsize=8)
    ax.set(xlim=(-75,50),ylim=(-8,42),zlim=(655,690),xlabel='Source-edge direction u (m)',
           ylabel='Outward direction v (m)',zlabel='World Z (m)',title='crossing02: actual finite reconstruction — BLOCKED\nSource geometry and road remain separate and immutable')
    ax.set_box_aspect((125,50,35));ax.view_init(elev=27,azim=-59)
    fig.legend(handles=legend,loc='lower center',ncol=3,fontsize=9);fig.subplots_adjust(bottom=.15)
    fig.savefig(output/'crossing02_3d.png',dpi=180);plt.close(fig)
    fig=plt.figure(figsize=(11,8));ax=fig.add_subplot(111,projection='3d')
    limits=((40,-1,664),(46,5,674))
    for name,alpha in [('source',.25),('ring',.65),('inset',.95),('road',.95),('envelope',.13)]:draw(ax,name,alpha,limits)
    ax.plot(p[:,0],p[:,1],p[:,2],'-o',color=COLORS['blocked'],lw=3)
    ax.text(*p[0], '  Fixed rim\n  grade=3.617\n  74.547 degrees',fontsize=9)
    ax.set(xlim=(40,46),ylim=(-1,5),zlim=(664,674),xlabel='u (m)',ylabel='v (m)',zlabel='World Z (m)',
           title='Finite generated rim obstruction — no source/road movement\nA steeper imposed edge cannot be repaired by solving interior heights')
    ax.set_box_aspect((6,6,10));ax.view_init(elev=20,azim=-46)
    fig.legend(handles=legend,loc='lower center',ncol=2,fontsize=8);fig.subplots_adjust(bottom=.18)
    fig.savefig(output/'fixed_rim_3d.png',dpi=180);plt.close(fig)
    # Exact finite plane/triangle sections; serialize each intersected facet.
    sections={}
    for name,c,d,half in [('crossing02',center,basis[:,1],40.),
                          ('fixed_rim',(pair[0,:2]+pair[1,:2])/2,(pair[1,:2]-pair[0,:2]),2.)]:
        sections[name]={'center_xy':c.tolist(),'direction_xy':(d/np.linalg.norm(d)).tolist(),
                        'half_length_m':half,'layers':{}}
        for layer,q in surfaces.items():
            sections[name]['layers'][layer]=plane_section(q,c,d,half)
    save(output/'finite_sections.json',sections)
    fig,axes=plt.subplots(1,2,figsize=(14,6))
    for ax,name in zip(axes,('crossing02','fixed_rim')):
        for layer in ('retained','source','ring','inset','road','envelope'):
            rows=sections[name]['layers'][layer]
            if rows:ax.add_collection(LineCollection([r['station_z_m']for r in rows],colors=COLORS[layer],
                          linewidths=1.5 if layer in ('ring','inset') else 1,alpha=.75))
        ax.autoscale();ax.set(xlabel='Finite section station (m)',ylabel='World Z (m)');ax.grid(alpha=.2)
    axes[0].set(xlim=(-8,35),ylim=(658,686),title='Across crossing02: finite triangles only')
    ds=worst['plan_length_m'];dz=worst['absolute_height_difference_m'];ends=np.c_[[-ds/2,ds/2],pair[:,2]]
    axes[1].plot(ends[:,0],ends[:,1],'-o',color=COLORS['blocked'],lw=3)
    low=ends[np.argmin(ends[:,1])];sgn=1 if low[0]<0 else -1
    axes[1].plot([low[0],low[0]+sgn*dz],[low[1],low[1]+dz],'--',color='black',label='45-degree necessary horizontal run')
    axes[1].set(xlim=(-.7,.7),ylim=(668.1,669.25),title=f'Fixed generated rim: grade {worst["required_edge_grade"]:.3f}\nXY {ds:.6f} m; rise {dz:.6f} m')
    axes[1].legend(fontsize=8)
    fig.legend(handles=legend[:-1]+[Patch(color=COLORS['retained'],label='Retained generated terrain')],loc='lower center',ncol=3,fontsize=8)
    fig.tight_layout(rect=(0,.13,1,1));fig.savefig(output/'finite_sections.png',dpi=180);plt.close(fig)
    # Obstruction is in retained generated controls. Releasing road/source
    # controls is neither necessary for this lower-bound obstruction nor allowed.
    outer=set(map(int,a['outer_control_indices']));road_ids=set(map(int,a['road_control_indices']))
    involved={i for r in obstructions for i in r['indices']};outer_involved=sorted(involved&outer)
    save(output/'obstruction.json',{
        'status':'Blocked','claim':'Necessary boundary-edge lower bound, not a sufficient repair design',
        'fixed_violating_edges':len(obstructions),'involved_outer_generated_controls':outer_involved,
        'involved_protected_road_controls':sorted(involved&road_ids),
        'all_violations_have_a_generated_outer_control':all(bool(set(r['indices'])&outer)for r in obstructions),
        'worst':worst,'minimum_additional_xy_run_for_worst_edge_m':dz-ds,
        'smallest_additional_freedom':'Reconstruct the finite generated outer rim and its incident outside generated strip; retain all source, frozen-road and P33 inset controls. At least one generated control on each violating edge must change or the imposed interface must change. The necessary extra run is not a sufficient domain width or guarantee of feasibility.',
        'source_global_facet':32893,'source_consumer':'p24_akina_fadba82c27312994c3e3',
        'source_shape':'sm_akina_dry_mountain_04_4a7d2283_4f31a85d.dae',
        'original_source_z_m':675.841742443,'frozen_road_z_m':666.693899624,
        'road_envelope_policy':'Actual frozen top deck facets through Z+3m, visualization only; no full clearance claim',
        'selected_global_facet_ids':{k:x.tolist()for k,x in ids.items()},
        'no_new_corrective_iteration':True,'native_ready':False,
        'input_hashes':{str(p):sha(p)for p in (inset/'report.json',inset/'local_construction.npz',sourcepath,priorpath,roadpath,Path(__file__))}})
    return {'output':str(output),'fixed_edges':len(obstructions),'outer_controls':len(outer_involved),'road_controls':len(involved&road_ids)}


if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--inset',required=True);p.add_argument('--output',required=True)
    a=p.parse_args();print(build(a.inset,a.output))
