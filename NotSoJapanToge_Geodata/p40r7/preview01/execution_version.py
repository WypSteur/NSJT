"""Offline views of the actual finite nomination and shared 3D construction."""
from pathlib import Path
import argparse, shutil
import numpy as np
import shapely
from shapely.geometry import shape
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.collections import LineCollection
from mpl_toolkits.mplot3d.art3d import Poly3DCollection
from p40_context import DATA, load, save, sha


def build(nomination, boundary, joint, output):
    nomination, boundary, joint, output = map(Path, (nomination, boundary, joint, output))
    if output.exists():
        raise ValueError('Fresh offline preview output required')
    output.mkdir(parents=True)
    shutil.copyfile(__file__, output/'execution_version.py')
    inputs = [nomination/'authored_omitted_nomination.geojson',
              nomination/'authored_scope.geojson', boundary/'boundary.json',
              joint/'geometry.npz', joint/'rim.json', joint/'report.json']
    pins = {str(p):sha(p) for p in inputs}
    domain = shape(load(inputs[0])); scope = shape(load(inputs[1]))
    rows = load(inputs[2])['rows']
    colors = {'Unique finite physical height branch':'#303a46',
              'Generated neighbor; releasable shared interface':'#27955b',
              'Authored landscape perimeter':'#7850aa',
              'Unsupported finite boundary':'#d73935',
              'Multiple finite physical sheets; branch selection required':'#ed9a16'}
    fig, ax = plt.subplots(figsize=(12, 7), constrained_layout=True)
    for polygon in shapely.get_parts(domain):
        x,y = polygon.exterior.xy
        ax.fill(x,y,color='#c4def2',alpha=.6)
        for hole in polygon.interiors:
            x,y = hole.xy; ax.fill(x,y,color='white')
    for status, color in colors.items():
        segments=[r['xy_m'] for r in rows if r['ownership']==status]
        if segments:
            ax.add_collection(LineCollection(segments, colors=color, linewidths=1., label=status))
    for polygon in shapely.get_parts(scope):
        x,y=polygon.exterior.xy; ax.plot(x,y,color='#bbb',linestyle='--',linewidth=.6)
    ax.set_aspect('equal'); ax.autoscale(); ax.set_xlabel('World X (m)'); ax.set_ylabel('World Y (m)')
    ax.set_title('Complete authored-scope nomination — 994,927.576 m²\nOffline evidence; required 3D soil branches remain unqualified')
    ax.legend(loc='lower left',fontsize=8); ax.grid(alpha=.2)
    fig.savefig(output/'semantic_domain.png',dpi=150); plt.close(fig)

    a=np.load(joint/'geometry.npz'); vertices=a['vertices']; faces=a['triangles']
    selected=np.asarray(load(joint/'rim.json')['final_new_face_indices'],int)
    rim=vertices[faces[selected]]; origin=rim.reshape(-1,3).mean(0)
    lower=rim.min((0,1))-np.array([2.,2.,.5]); upper=rim.max((0,1))+np.array([2.,2.,.5])
    allq=vertices[faces]; near=np.all(allq.max(1)>=lower,axis=1)&np.all(allq.min(1)<=upper,axis=1)
    near[selected]=False
    fig=plt.figure(figsize=(12,7),layout='constrained'); ax=fig.add_subplot(111,projection='3d')
    ax.add_collection3d(Poly3DCollection(allq[near]-origin,facecolor='#9aaf8b',edgecolor='#4d6142',linewidth=.12,alpha=.3))
    ax.add_collection3d(Poly3DCollection(rim-origin,facecolor='#e5b24d',edgecolor='#74551f',linewidth=.25,alpha=.9))
    ax.auto_scale_xyz(*(rim-origin).reshape(-1,3).T); ax.set_box_aspect((2.,1.,.65))
    ax.set_xlabel('X offset (m)'); ax.set_ylabel('Y offset (m)'); ax.set_zlabel('Z offset (m)')
    ax.set_title('Actual shared finite root/infrastructure rim — 603 facets\nExport/local-float32 checks passed; complete end closure requires independent qualification')
    fig.text(.01,.01,'World offset: '+', '.join(f'{v:.6f}' for v in origin)+' m',fontsize=8)
    fig.savefig(output/'shared_rim.png',dpi=150); plt.close(fig)
    if any(sha(p)!=pin for p,pin in pins.items()):
        raise ValueError('Frozen preview inputs changed during execution')
    report={'schema':'nsjt-p40r7-offline-preview/1','input_hashes':pins,
            'execution_sha256':sha(output/'execution_version.py'),
            'images':{p.name:sha(p) for p in output.glob('*.png')},
            'native_rendering':False,'qualification_changed':False}
    save(output/'report.json',report)
    return report


if __name__=='__main__':
    p=argparse.ArgumentParser(); p.add_argument('--nomination',required=True)
    p.add_argument('--boundary',required=True); p.add_argument('--joint',required=True)
    p.add_argument('--output',required=True); a=p.parse_args()
    build(a.nomination,a.boundary,a.joint,a.output)
