"""Static geometry diagnostic only; no screenshots or runtime claims."""
import argparse
import json
from pathlib import Path
import numpy as np
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.collections import PolyCollection
from p21_probe import read_chain


def preview(build,sources,output):
    manifest=json.loads((Path(build)/'pair/manifest.json').read_text())
    fig,axes=plt.subplots(1,3,figsize=(14,6))
    colors={'akina':'#417fbe','akagi':'#4a9b65'}
    for dep in manifest['dependencies']:
        chain=read_chain(sources,dep['pilot'],dep['role']=='markings')
        tri=chain['triangles']
        index=0 if dep['pilot']=='akina' else 1
        for ax,points in [(axes[index],tri),(axes[2],tri+dep['placement']['translation_m'])]:
            ax.add_collection(PolyCollection(points[:,:,:2],facecolors=colors[dep['pilot']] if dep['role']=='road' else '#e7ac37',
                              edgecolors='none',alpha=.65 if dep['role']=='road' else 1))
        if dep['role']=='road':
            p=dep['placement']['surface_support_m'];direction=dep['placement']['proposed_spawn_forward_xy']
            axes[2].plot(p[0],p[1],'k+',markersize=12)
            axes[2].arrow(p[0],p[1],direction[0]*8,direction[1]*8,width=.35,color='black')
            axes[2].annotate(dep['pilot'],p[:2],xytext=(6,8),textcoords='offset points')
    for ax,title in zip(axes,['Akina source XY','Akagi source XY','Pair world XY: 25 m chain-bounds gap']):
        ax.autoscale_view();ax.set_aspect('equal');ax.margins(.15);ax.set_title(title)
        ax.set_xlabel('X (m)');ax.set_ylabel('Y (m)');ax.grid(alpha=.2)
    axes[1].tick_params(axis='x',labelrotation=45,labelsize=8)
    fig.suptitle('P2.1 static road + markings geometry — no floor, no connector, runtime unverified')
    fig.tight_layout();Path(output).parent.mkdir(parents=True,exist_ok=True);fig.savefig(output,dpi=140);plt.close(fig)


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--build',type=Path,required=True);p.add_argument('--sources',type=Path,required=True);p.add_argument('--output',type=Path,required=True)
    a=p.parse_args();preview(a.build,a.sources,a.output)
