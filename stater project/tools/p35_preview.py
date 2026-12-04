"""Small offline plan-view preview; not a native rendering/contact observation."""
import argparse
import json
from pathlib import Path
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.patches import Polygon
import numpy as np
from p35_world import DATA, CANDIDATE, PLANAR, load, lines


def build(output, integrated=DATA/'p35/integrated03'):
    output=Path(output)
    if output.exists():raise ValueError('Fresh preview file required')
    manifest=load(integrated/'manifest.json')
    candidate=load(CANDIDATE/'candidate.json')
    planar=load(PLANAR/'manifest.json')
    fig,axes=plt.subplots(1,2,figsize=(12,6),layout='constrained')
    world,profile=axes
    colors={'akina':'#087e8b','akagi':'#a44700'}
    for stage,row in planar['stages'].items():
        corners=np.array(row['verification']['corners_world_m'])
        world.add_patch(Polygon(corners[:,:2],color=colors[stage],alpha=.16))
        center=corners.mean(0)
        world.text(center[0],center[1],stage+' proposed plane',ha='center',fontsize=9)
    for file in (integrated/'overlay').rglob('items.level.json'):
        for row in lines(file.read_bytes()):
            if row['class']=='DecalRoad':
                nodes=np.array(row['nodes'])
                world.plot(nodes[:,0],nodes[:,1],color='#69716f',linewidth=.8)
            elif row['class']=='SpawnSphere':
                world.scatter(*row['position'][:2],marker='x',c='black',s=25)
    frames=candidate['frames'];points=np.array([r['position'] for r in frames])
    world.plot(points[:,0],points[:,1],color='#c50052',linewidth=2,label='Selected P33 road')
    world.set_aspect('equal');world.autoscale_view();world.set(xlabel='World X (m)',ylabel='World Y (m)',title='Static geometry: planes, source AI paths, spawns')
    world.legend(loc='lower right');world.grid(alpha=.2)
    profile.plot([r['distance_m'] for r in frames],points[:,2],color='#c50052',label='Road centerline')
    for stage,row in planar['stages'].items():
        profile.axhline(row['verification']['corners_world_m'][0][2],color=colors[stage],linestyle='--',label=stage+' proposed plane Z')
    profile.set(xlabel='Road distance (m)',ylabel='World Z (m)',title='Generated road and source-plane elevation context')
    profile.grid(alpha=.2);profile.legend()
    fig.suptitle('P3.5 experimental plan — no native visual/contact acceptance',fontsize=13)
    output.parent.mkdir(parents=True,exist_ok=True);fig.savefig(output,dpi=150);plt.close(fig)
    return {'preview':str(output),'level':manifest['level'],'runtime_accepted':False}


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--output',type=Path,required=True);a=p.parse_args()
    print(json.dumps(build(a.output)))
