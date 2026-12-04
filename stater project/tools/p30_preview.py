"""Static design preview from a frozen connector build; never a game image."""
import argparse
import json
from pathlib import Path
import numpy as np
from p30_backend import prepare_sections

def render(build,output):
    import matplotlib
    matplotlib.use('Agg')
    import matplotlib.pyplot as plt
    build=Path(build);output=Path(output)
    if output.exists():raise ValueError('Preserve existing preview')
    c=json.loads((build/'candidate.json').read_text());g=json.loads((build/'geometry_report.json').read_text())
    sections,points,_,_,_=prepare_sections(c['frames'])
    fig=plt.figure(figsize=(13,9),layout='constrained')
    ax=fig.add_subplot(211,projection='3d')
    for j in (0,-1):ax.plot(*sections[::8,j].T,color='#343b45',linewidth=2)
    for pier in g['piers']:
        x,y,z=pier['center_m'];ax.plot([x,x],[y,y],[pier['base_z_m'],z],color='#99998c',alpha=.55,linewidth=.8)
    ax.scatter(*points[0],color='green',s=35,label='Akina source joint')
    ax.scatter(*points[-1],color='blue',s=35,label='Akagi source joint')
    ax.set(xlabel='World X (m)',ylabel='World Y (m)',zlabel='Design/source Z (m)')
    ax.set_box_aspect((4,1.4,1));ax.view_init(elev=25,azim=-105);ax.legend(fontsize=8)
    for k,(index,label) in enumerate([(0,'Akina'),(-1,'Akagi')]):
        a=fig.add_subplot(2,2,k+3);sec=sections[index];distance=np.r_[0,np.cumsum(np.linalg.norm(np.diff(sec,axis=0),axis=1))]
        chord=np.linspace(sec[0,2],sec[-1,2],len(sec))
        a.plot(distance,(sec[:,2]-np.interp(distance,[distance[0],distance[-1]],[sec[0,2],sec[-1,2]]))*1000,'o-',color='#334b88')
        a.axhline(0,color='#888888',linewidth=.8);a.grid(alpha=.25)
        a.set(title=label+' exact joint cross-section',xlabel='Travel left-to-right distance (m)',ylabel='Height above outer-edge chord (mm)')
    fig.suptitle('P3.0 generated technical viaduct — STATIC PREVIEW, native import/contact Unknown\nPiers to generated datum or measured footprint foundations; not structural certification')
    output.parent.mkdir(parents=True,exist_ok=True);fig.savefig(output,dpi=140);plt.close(fig)

if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--build',required=True);p.add_argument('--output',required=True);a=p.parse_args();render(a.build,a.output)
