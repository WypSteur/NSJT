"""Offline successor landscape views from real triangles; no game/editor API."""
from pathlib import Path
import argparse,json
import numpy as np
import shapely
from shapely.geometry import shape,mapping,GeometryCollection
from p40_context import DATA,CANDIDATE,load,save,sha
from p40_preview import generate as regional_previews

def slice_triangles(triangles,y,xmin,xmax):
    t=np.asarray(triangles);keep=(t[:,:,1].min(1)<=y)&(t[:,:,1].max(1)>=y)&(t[:,:,0].max(1)>=xmin)&(t[:,:,0].min(1)<=xmax);out=[]
    for tri in t[keep]:
        points=[]
        for a,b in zip(tri,np.roll(tri,-1,axis=0)):
            if abs(a[1]-y)<1e-8:points.append(a[[0,2]])
            if (a[1]-y)*(b[1]-y)<0:points.append((a+(b-a)*(y-a[1])/(b[1]-a[1]))[[0,2]])
        points=np.unique(np.round(points,8),axis=0)if points else np.empty((0,2))
        if len(points)>=2:
            distance=np.sum((points[:,None,:]-points[None,:,:])**2,axis=2);i,j=np.unravel_index(distance.argmax(),distance.shape);out.append(points[[i,j]])
    return out

def generate(output,terrain,context_path,boundary_dir,environment=None):
    output=Path(output);terrain=Path(terrain);boundary_dir=Path(boundary_dir);context=load(context_path)
    if output.exists():raise ValueError('Fresh preview output required')
    output.mkdir(parents=True)
    # Reuse actual regional plots while explicitly removing the superseded
    # foundation from the successor composition shown by the old plot helper.
    empty=output/'superseded_foundation_empty.npz';np.savez_compressed(empty,vertices=np.empty((0,3)),triangles=np.empty((0,3),int))
    geo=load(context['protected_geojson'])
    for f in geo['features']:
        if f['properties']['role']=='frozen_landscape03':f['geometry']=mapping(GeometryCollection())
    save(output/'preview_protection.geojson',geo);preview_context=dict(context,landscape_path=str(empty),protected_geojson=str(output/'preview_protection.geojson'))
    regional_previews(output/'regional',terrain,preview_context,environment,DATA/'p40/audit01/defects.json')
    import matplotlib
    matplotlib.use('Agg')
    import matplotlib.pyplot as plt
    from matplotlib.collections import LineCollection
    q=np.load(context['boundary_npz']);source=q['source_triangles'];a=np.load(terrain/'regional_geometry.npz');new=a['vertices'][a['triangles']]
    b=np.load(DATA/'p40/terrain02/regional_geometry.npz');old=b['vertices'][b['triangles']]
    f=np.load(DATA/'p33/landscape03/terrain_geometry.npz');foundation=f['vertices'][f['triangles']]
    deck=np.load(CANDIDATE.with_name('geometry.npz'));road=deck['vertices'][deck['triangles']]
    regions=load(boundary_dir/'conflict_regions.json');files={}
    for i,region in enumerate(regions['groups']):
        bounds=np.asarray(region['bounds_xyz_m']);center=bounds.mean(0);xmin,xmax=center[0]-180,center[0]+180;y=center[1]
        fig,ax=plt.subplots(figsize=(12,5))
        for triangles,color,label,style in [(source,'#315a38','Protected actual source facets','solid'),(old,'#a4a4b7','P4.0 generated terrain','dotted'),(foundation,'#a4773e','Superseded generated foundation','dashed'),(new,'#c34722','Successor generated terrain','solid'),(road,'black','Unchanged physical road','solid')]:
            lines=slice_triangles(triangles,y,xmin,xmax)
            if lines:ax.add_collection(LineCollection(lines,colors=color,linewidths=1.1,label=label,linestyles=style))
        ax.autoscale();ax.set_xlim(xmin,xmax);ax.set(xlabel='World X (m)',ylabel='World Z (m)',title=region['id']+' — actual vertical Y='+format(y,'.3f')+' m slice');ax.legend(fontsize=8);ax.grid(alpha=.2)
        fig.text(.01,.01,'OFFLINE geometry comparison; clipping plane may not pass through each conflict sample. No native rendering/contact acceptance.',fontsize=8);fig.tight_layout(rect=(0,.03,1,1));name=f'boundary_section_{i+1}.png';fig.savefig(output/name,dpi=145);plt.close(fig);files[name]=sha(output/name)
    fig,ax=plt.subplots(figsize=(12,6));source_footprint=shape(next(f['geometry']for f in geo['features']if f['properties']['role']=='source_ground'));domain=shape(load(terrain/'domain.geojson'))
    for g,color,label in [(source_footprint,'#315a38','Protected source footprint'),(domain,'#d58b42','Successor generated extent')]:
        parts=list(g.geoms)if hasattr(g,'geoms')else[g]
        for j,p in enumerate(parts):
            if p.geom_type=='Polygon':ax.plot(*np.asarray(p.exterior.coords).T,color=color,lw=.5,label=label if j==0 else None)
    points=np.array([r['point_world_xyz_m']for r in regions['samples']]);ax.scatter(points[:,0],points[:,1],c='red',s=14,label='21 historical sampled conflicts (5 regions)');ax.set_aspect('equal');ax.legend(fontsize=8);ax.set_title('Historical boundary samples and actual successor ownership domain');name='boundary_conflicts_ownership.png';fig.tight_layout();fig.savefig(output/name,dpi=145);plt.close(fig);files[name]=sha(output/name)
    report={'schema':'nsjt-p40r-offline-previews/1','terrain_sha256':sha(terrain/'regional_geometry.npz'),'files':files,'regional_previews':str(output/'regional/manifest.json'),'native_rendering':'Unknown','source_geometry_changed':False,'superseded_foundation_in_successor_preview':False}
    save(output/'manifest.json',report);return report

def lateral_views(output,terrain,context_path):
    """Finite actual-triangle lateral perspectives, no native camera claim."""
    import matplotlib
    matplotlib.use('Agg')
    import matplotlib.pyplot as plt
    from matplotlib.collections import PolyCollection
    output=Path(output)
    if output.exists():raise ValueError('Fresh lateral preview directory required')
    output.mkdir(parents=True);context=load(context_path);a=np.load(Path(terrain)/'regional_geometry.npz');source=np.load(context['boundary_npz'])['source_triangles'];deck=np.load(CANDIDATE.with_name('geometry.npz'));tri=np.r_[a['vertices'][a['triangles']],source,deck['vertices'][deck['triangles']]];centers=tri.mean(1)
    colors=np.r_[np.full(len(a['triangles']),'#b2a57c'),np.full(len(source),'#647d55'),np.full(len(deck['triangles']),'#606060')];frames=load(CANDIDATE)['frames'];rows=[]
    for fraction,angle in [(.18,-70),(.5,70),(.82,-70)]:
        i=round(fraction*(len(frames)-1));eye=np.array(frames[i]['position'])+[0,0,1.5];tangent=np.array(frames[min(i+10,len(frames)-1)]['position'])-np.array(frames[max(i-10,0)]['position']);az=np.arctan2(tangent[1],tangent[0])+np.deg2rad(angle);forward=np.array([np.cos(az),np.sin(az),-.03]);forward/=np.linalg.norm(forward);right=np.cross(forward,[0,0,1]);right/=np.linalg.norm(right);up=np.cross(right,forward)
        selected=np.linalg.norm(centers[:,:2]-eye[:2],axis=1)<6000;rel=tri[selected]-eye;camera=np.stack((rel@right,rel@up,rel@forward),axis=2);cols=colors[selected];polys=[];pcols=[];depth=[]
        for face,col in zip(camera,cols):
            if face[:,2].max()<1:continue
            if face[:,2].min()<1:
                clipped=[]
                for p,q in zip(face,np.roll(face,-1,axis=0)):
                    if p[2]>=1:clipped.append(p)
                    if (p[2]>=1)!=(q[2]>=1):clipped.append(p+(q-p)*(1-p[2])/(q[2]-p[2]))
                face=np.array(clipped)
            if len(face)<3:continue
            screen=face[:,:2]/face[:,2,None]/np.tan(np.deg2rad(85/2));screen[:,1]*=16/9
            if np.all(screen[:,0]<-1)or np.all(screen[:,0]>1)or np.all(screen[:,1]<-1)or np.all(screen[:,1]>1):continue
            polys.append(screen);pcols.append(col);depth.append(face[:,2].mean())
        order=np.argsort(depth)[::-1];fig,ax=plt.subplots(figsize=(12,6.75));ax.set_facecolor('#b9d8ec');ax.add_collection(PolyCollection([polys[j]for j in order],facecolors=[pcols[j]for j in order],edgecolors='none',antialiaseds=False));ax.set(xlim=(-1,1),ylim=(-1,1),title=f'Offline lateral view: {frames[i]["distance_m"]/1000:.2f} km / {angle:+} degrees');ax.set_aspect('equal');ax.set_xticks([]);ax.set_yticks([]);fig.text(.01,.01,'Actual source/generated/road triangles, flat illustrative colors. Approximate camera; no native visual/contact acceptance.',fontsize=8);fig.tight_layout();name=f'lateral_{i}_{angle}.png';fig.savefig(output/name,dpi=130);plt.close(fig);rows.append({'file':name,'sha256':sha(output/name),'eye_xyz':eye.tolist(),'yaw_relative_to_road_degrees':angle,'horizontal_fov_degrees':85,'aspect_ratio':'16:9','depth_sort_limit':'Painter triangle mean depth; intersections/vegetation/texture/sky not native-rendered'})
    save(output/'manifest.json',{'terrain_sha256':sha(Path(terrain)/'regional_geometry.npz'),'views':rows});return rows

if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--output',type=Path,required=True);p.add_argument('--terrain',type=Path,required=True);p.add_argument('--context',type=Path,required=True);p.add_argument('--boundaries',type=Path,required=True);p.add_argument('--environment',type=Path);a=p.parse_args();print(json.dumps(generate(a.output,a.terrain,a.context,a.boundaries,a.environment)))
