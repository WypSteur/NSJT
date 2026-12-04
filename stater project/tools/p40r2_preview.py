"""Diagnostic plots from serialized geometry, never artistic/native previews."""
from pathlib import Path
import argparse,json
import numpy as np
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.collections import PolyCollection
from p40_context import load,save,sha

def preview(geometry,reference,coverage,output):
    geometry=Path(geometry);reference=Path(reference);coverage=Path(coverage);output=Path(output)
    if output.exists():raise ValueError('Fresh geometry preview required')
    a=np.load(geometry);v,t,r=a['vertices'],a['triangles'],a['roles'];old=np.load(reference);extra=np.load(coverage);output.mkdir(parents=True)
    fig,ax=plt.subplots(figsize=(12,8));colors={0:'#abbb8d',1:'#284e9a',2:'#d45247',3:'#e6b24f'}
    # Context is a deterministic subset of unmodified actual facet centers;
    # ownership surfaces are shown completely, not inferred from a spline.
    q=old['vertices'][old['triangles'][::20]].mean(1);ax.scatter(q[:,0],q[:,1],s=.3,c='#aeb5ab',label='Previous regional facets (1/20 centers)')
    for role in (1,2,3):
        faces=t[r==role]
        if len(faces):ax.add_collection(PolyCollection(v[faces,:2],facecolors=colors[role],edgecolors='none',label={1:'Qualified 3D collars',2:'Changed seam controls: NOT qualified',3:'Coverage additions'}[role]))
    ax.add_collection(PolyCollection(extra['vertices'][extra['triangles'],:2],facecolors='#e6b24f',edgecolors='none',alpha=.8,label='Six coverage cells: separate component'))
    ax.autoscale();ax.set_aspect('equal');ax.set(xlabel='World X (m)',ylabel='World Y (m)',title='P4.0R2 actual geometry ownership — offline diagnostic');ax.legend(loc='best');fig.tight_layout();fig.savefig(output/'ownership_overview.png',dpi=150);plt.close(fig)
    if 'parent_triangle'in a.files:
        ids=np.flatnonzero(r==2);delta=[];xyz=[]
        for i in ids:
            parent=int(a['parent_triangle'][i])
            if parent<0 or parent>=len(old['triangles']):continue
            base=old['vertices'][old['triangles'][parent]];p=v[t[i]];uv=np.linalg.solve((base[1:,:2]-base[0,:2]).T,(p[:,:2]-base[0,:2]).T).T;z=base[0,2]+uv@(base[1:,2]-base[0,2]);delta.extend(p[:,2]-z);xyz.extend(p)
        if delta:
            delta=np.array(delta);xyz=np.array(xyz);i=int(np.argmax(abs(delta)));center=xyz[i,:2];near=np.linalg.norm(xyz[:,:2]-center,axis=1)<120
            fig,axes=plt.subplots(1,2,figsize=(13,5));s=axes[0].scatter(xyz[near,0],xyz[near,1],c=delta[near],s=5,cmap='coolwarm');fig.colorbar(s,ax=axes[0],label='Generated Z change (m)');axes[0].set_aspect('equal');axes[0].set_title('Largest seam change: geometry remains unqualified')
            axes[1].hist(delta,bins=60,color='#d45247');axes[1].set(xlabel='Generated Z change from parent plane (m)',ylabel='Control vertex occurrences',title='Actual changed seam controls; not source edits');fig.tight_layout();fig.savefig(output/'transition_controls.png',dpi=150);plt.close(fig)
    result={'schema':'nsjt-p40r2-actual-geometry-preview/1','input_hashes':{str(p):sha(p)for p in(geometry,reference,coverage)},'images':{p.name:sha(p)for p in output.glob('*.png')},'native_image':False,'qualification':'Diagnostic representation only; geometry gates remain separate'};save(output/'manifest.json',result);return result

if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--geometry',required=True,type=Path);p.add_argument('--reference',required=True,type=Path);p.add_argument('--coverage',required=True,type=Path);p.add_argument('--output',required=True,type=Path);a=p.parse_args();print(json.dumps(preview(a.geometry,a.reference,a.coverage,a.output)))
