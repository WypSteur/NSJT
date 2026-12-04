"""Finite before/after sections and actual constrained construction preview."""
from pathlib import Path
import argparse,json
import numpy as np
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.collections import LineCollection
from mpl_toolkits.mplot3d.art3d import Poly3DCollection
from p40_context import DATA,load,save,sha
from p40r3_branches import plane_section
from p40r4_preview import finite_selection,display_clip
from p40r4_inset import fixed_edge_obstructions


def build(output):
    output=Path(output)
    if output.exists():raise ValueError('Fresh finite preview output required')
    paths={'before':DATA/'p40r3/coverage_composition03/geometry.npz',
        'R4':DATA/'p40r4/inset03/local_construction.npz',
        'after':DATA/'p40r5/adaptive12/local_construction.npz',
        'source':DATA/'p40/context01/boundaries.npz',
        'road':DATA/'p33/engineering03/haruna_akagi_3_7500_3301/geometry.npz'}
    r4=load(DATA/'p40r4/inset03/report.json');center=np.array(r4['config']['center_xy']);basis=np.array(r4['basis_columns'])
    old=np.load(paths['before']);failed=np.load(paths['R4']);new=np.load(paths['after']);road=np.load(paths['road'])
    geometry={'before':old['vertices'][old['triangles']],
        'R4':failed['new_world_vertices'][failed['new_faces']],
        'after':np.c_[new['xy'],new['z']][new['triangles']],
        'source':np.load(paths['source'])['source_triangles'],
        'road':road['vertices'][road['triangles']]}
    colors={'before':'#999999','R4':'#c84947','after':'#059d85','source':'#af7948','road':'#202b44'}
    pair=np.array(fixed_edge_obstructions(failed)[0]['world_xyz']);mid=pair[:,:2].mean(0)
    sections={}
    for label,c,d,half in [('crossing02',center,basis[:,1],45.),('old_rim',mid,pair[1,:2]-pair[0,:2],3.)]:
        d=np.asarray(d);d/=np.linalg.norm(d)
        sections[label]={'center_xy':c.tolist(),'direction_xy':d.tolist(),'half_length_m':half,
            'layers':{name:plane_section(q,c,d,half)for name,q in geometry.items()}}
    output.mkdir(parents=True);save(output/'finite_sections.json',sections)
    fig,axes=plt.subplots(1,2,figsize=(14,5.5))
    for ax,label in zip(axes,sections):
        for name in ('before','source','R4','after','road'):
            rows=sections[label]['layers'][name]
            if rows:ax.add_collection(LineCollection([r['station_z_m']for r in rows],colors=colors[name],linewidths=2 if name=='after'else 1.2,label=name))
        ax.autoscale();ax.set(xlabel='Section station (m)',ylabel='World elevation (m)',title=label+' — finite triangle intersections')
        ax.grid(alpha=.2);ax.legend()
    axes[0].set_ylim(645,695);axes[1].set_ylim(663,675)
    fig.suptitle('Generated-only reconstruction: before / rejected R4 / constrained R5\nLocal construction passes; complete landscape remains BLOCKED')
    fig.tight_layout();fig.savefig(output/'before_after_sections.png',dpi=170);plt.close(fig)
    fig=plt.figure(figsize=(12,8));ax=fig.add_subplot(111,projection='3d');bounds=(-75,-15,55,50)
    for name in ('source','after','road'):
        q=geometry[name];ids=finite_selection(q,center,basis,bounds);q=q[ids].copy();q[:,:,:2]=(q[:,:,:2]-center)@basis
        polys=display_clip(q,[-75,-15,645],[55,50,695])
        ax.add_collection3d(Poly3DCollection(polys,facecolors=colors[name],edgecolors=colors[name],linewidths=.12,alpha=.25 if name=='source'else .9))
    ax.set(xlim=(-75,55),ylim=(-15,50),zlim=(645,695),xlabel='Source-edge direction u (m)',ylabel='Outward v (m)',zlabel='World Z (m)',title='Actual constrained R5 finite mesh; unchanged source and road\nOrdinary patch <=45 degrees; no native acceptance')
    ax.set_box_aspect((130,65,50));ax.view_init(elev=27,azim=-59);fig.tight_layout();fig.savefig(output/'constrained_patch_3d.png',dpi=170);plt.close(fig)
    report={'schema':'nsjt-p40r5-finite-preview/1','input_hashes':{str(p):sha(p)for p in paths.values()},
        'display_only_clipping':True,'native_ready':False,'files':{p.name:sha(p)for p in output.iterdir()}}
    save(output/'report.json',report);return report


if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--output',required=True);a=p.parse_args();print(json.dumps(build(a.output)))
