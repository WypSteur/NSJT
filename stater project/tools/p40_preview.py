"""Actual-artifact offline landscape previews, never native rendering evidence."""
from __future__ import annotations
import argparse,json,hashlib
from pathlib import Path
import numpy as np
import shapely
from shapely.geometry import shape,Point
from p40_terrain import TerrainSampler,load,jb,sha


def generate(output,terrain,context,environment=None,audit=None):
    output=Path(output);terrain=Path(terrain)
    if output.exists():raise ValueError('Fresh preview output required')
    output.mkdir(parents=True)
    import matplotlib
    matplotlib.use('Agg')
    import matplotlib.pyplot as plt
    from matplotlib.collections import PolyCollection
    from PIL import Image
    a=np.load(terrain/'regional_geometry.npz');v=a['vertices'];t=a['triangles'];land=a['landuse'];manifest=load(terrain/'manifest.json')
    candidate=load(context['candidate_path']);road=np.asarray([f['position']for f in candidate['frames']]);distance=np.asarray([f['distance_m']for f in candidate['frames']])
    q=np.load(context['boundary_npz']);source=q['source_triangles'];pgeo=load(context['protected_geojson']);ground=shape(next(f['geometry']for f in pgeo['features']if f['properties']['role']=='source_ground'))
    sampler=TerrainSampler(terrain);domain=sampler.coverage
    output_files=[];plant_rows=[];parcel_rows=[]
    if environment:
        env=Path(environment)
        if (env/'generated_placement_ledger.json').exists():plant_rows=load(env/'generated_placement_ledger.json')
        if (env/'agricultural_parcels.geojson').exists():parcel_rows=load(env/'agricultural_parcels.geojson')['features']
    def save(fig,name):
        fig.text(.01,.005,'OFFLINE actual geometry preview; colors illustrative; native rendering/contact/visibility UNKNOWN.',fontsize=8)
        fig.tight_layout(rect=(0,.025,1,.97));fig.savefig(output/name,dpi=145);plt.close(fig);output_files.append(name)
    def outline(ax,g,color,label=None):
        parts=list(g.geoms)if hasattr(g,'geoms')else[g]
        for i,p in enumerate(parts):
            if p.geom_type!='Polygon':continue
            x,y=p.exterior.xy;ax.plot(x,y,color=color,lw=.5,label=label if i==0 else None)
    def base(title):
        fig,ax=plt.subplots(figsize=(13,8));ax.set_aspect('equal');ax.set(xlabel='Gameplay world X (m)',ylabel='Gameplay world Y (m)',title=title);ax.grid(alpha=.15);return fig,ax
    def roadplot(ax):ax.plot(road[:,0],road[:,1],color='black',lw=1,label='Frozen 7.5 km road')
    def sourcefill(ax):
        for p in (list(ground.geoms)if hasattr(ground,'geoms')else[ground]):
            if p.geom_type=='Polygon':ax.fill(*p.exterior.xy,color='#778568',alpha=.45,zorder=0)
    def environmentplot(ax):
        for row in parcel_rows:
            p=shape(row['geometry'])
            if p.geom_type=='Polygon':ax.fill(*p.exterior.xy,color='#c0ae69',edgecolor='#8a805c',linewidth=.2,alpha=.55)
        if plant_rows:
            p=np.asarray([r['position']for r in plant_rows]);ax.scatter(p[:,0],p[:,1],s=.4,c='#2d633f',alpha=.6,label='New generated vegetation')
    colors={100:'#688b3a',200:'#c0b778',500:'#255d38',600:'#658260',700:'#c3a881',900:'#879786',1000:'#768587',1100:'#637fb2',1600:'#becbaf'}
    face_land=land[t[:,0]];face_colors=[colors.get(int(code),'#b9be98')for code in face_land]
    fig,ax=base('Complete pilot plan: protected sources + generated regional terrain')
    sourcefill(ax);ax.add_collection(PolyCollection(v[t,:2],facecolors=face_colors,edgecolors='none',antialiaseds=False,alpha=.85));environmentplot(ax);outline(ax,ground,'#3d4145','Protected original ground');roadplot(ax);ax.autoscale();ax.legend(loc='upper left');save(fig,'01_world_plan.png')
    fig,ax=base('Generated gameplay elevation: adapted GSI reference, not literal DEM altitude')
    artist=ax.tripcolor(v[:,0],v[:,1],t,v[:,2],shading='flat',cmap='terrain');fig.colorbar(artist,ax=ax,label='Generated world Z (m)');roadplot(ax);save(fig,'02_elevation.png')
    fig,ax=base('Preservation boundary: original ground excluded, new terrain surrounds it')
    sourcefill(ax);ax.add_collection(PolyCollection(v[t,:2],facecolors='#c3b17e',edgecolors='none',antialiaseds=False));outline(ax,ground,'#245a86','Protected source ground');outline(ax,domain,'#974125','New terrain domain');roadplot(ax);ax.autoscale();ax.legend(loc='upper left');save(fig,'03_protected_vs_generated.png')
    fig,ax=base('MLIT-derived broad zoning; local parcels are procedural design')
    ax.add_collection(PolyCollection(v[t,:2],facecolors=face_colors,edgecolors='none',antialiaseds=False));environmentplot(ax);roadplot(ax);ax.autoscale()
    save(fig,'04_landuse_zoning.png')
    fig,ax=plt.subplots(figsize=(13,5));ax.plot(distance/1000,road[:,2],color='#555',label='Unchanged road deck');
    for lo,hi,name,col in [(0,.15,'Mountain departure','#466c42'),(.15,.32,'Foothills','#8eac65'),(.32,.66,'Rural valley','#c3b66c'),(.66,.83,'Rolling approach','#8eac65'),(.83,1,'Mountain arrival','#466c42')]:
        ax.axvspan(distance[-1]/1000*lo,distance[-1]/1000*hi,color=col,alpha=.25);ax.text(distance[-1]/1000*(lo+hi)/2,road[:,2].min()-10,name,ha='center',fontsize=8)
    ax.set(xlabel='Actual horizontal road chainage (km)',ylabel='World road Z (m)',title='Frozen driving profile with declared landscape context bands');ax.legend();ax.grid(alpha=.2);save(fig,'05_road_profile_contexts.png')
    fig,ax=base('Conforming chunk distribution: 512 m chunks, invariant shared edge lattice')
    outline(ax,domain,'#a5a5a5');roadplot(ax)
    for chunk in manifest['chunks']:
        x0,y0,x1,y1=chunk['bounds_xy'];ax.add_patch(plt.Rectangle((x0,y0),x1-x0,y1-y0,facecolor={16.:'#55a868',32.:'#ddaf57',64.:'#8f9aba'}.get(chunk['spacing_m'],'gray'),edgecolor='black',lw=.25,alpha=.3))
    ax.autoscale();save(fig,'06_chunks_resolution.png')
    # These are declared approximate cameras, not recovered screenshot poses.
    centroids=v[t].mean(axis=1);scent=source.mean(axis=1);camera_rows=[]
    foundation_path=Path(context['landscape_path']);foundation_path=foundation_path/'terrain_geometry.npz'if foundation_path.is_dir()else foundation_path
    foundation=np.load(foundation_path);fv=foundation['vertices'];ft=foundation['triangles']
    deck=np.load(Path(context['candidate_path']).with_name('geometry.npz'));dv=deck['vertices'];dt=deck['triangles']
    def project_mesh(tris,cols,eye,forward,right,up):
        relative=tris-eye;cam=np.stack((relative@right,relative@up,relative@forward),axis=2);polys=[];colors_out=[];depth=[]
        for tr,col in zip(cam,cols):
            if np.max(tr[:,2])<=1:continue
            if np.min(tr[:,2])<=1:
                clipped=[]
                for aa,bb in zip(tr,np.roll(tr,-1,axis=0)):
                    if aa[2]>=1:clipped.append(aa)
                    if (aa[2]>=1)!=(bb[2]>=1):clipped.append(aa+(bb-aa)*(1-aa[2])/(bb[2]-aa[2]))
                tr=np.asarray(clipped)
                if len(tr)<3:continue
            screen=tr[:,:2]/tr[:,2,None]/np.tan(np.radians(85/2));screen[:,1]*=16/9
            if np.all(screen[:,0]<-1)or np.all(screen[:,0]>1)or np.all(screen[:,1]<-1)or np.all(screen[:,1]>1):continue
            polys.append(screen);colors_out.append(col);depth.append(np.mean(tr[:,2]))
        order=np.argsort(depth)[::-1];return [polys[j]for j in order],[colors_out[j]for j in order]
    for index,u in enumerate([.18,.50,.82]):
        i=int(round(u*(len(road)-1)));eye=road[i]+[0,0,1.5];direction=road[min(i+20,len(road)-1),:2]-road[max(i-20,0),:2];heading=float(np.degrees(np.arctan2(direction[1],direction[0])))
        near=np.linalg.norm(centroids[:,:2]-eye[:2],axis=1)<4000;sn=np.linalg.norm(scent[:,:2]-eye[:2],axis=1)<5000
        target=road[min(i+65,len(road)-1)]+[0,0,1.5];forward=target-eye;forward/=np.linalg.norm(forward);right=np.cross(forward,[0,0,1]);right/=np.linalg.norm(right);up=np.cross(right,forward)
        alltris=np.r_[v[t[near]],source[sn],fv[ft],dv[dt]];cols=np.r_[np.asarray(face_colors)[near],np.full(sn.sum(),'#667b56'),np.full(len(ft),'#b2a173'),np.full(len(dt),'#777777')]
        polygons,pcolors=project_mesh(alltris,cols,eye,forward,right,up)
        fig,ax=plt.subplots(figsize=(14,7.875));ax.set_facecolor('#b8d5eb');ax.add_collection(PolyCollection(polygons,facecolors=pcolors,edgecolors='none',antialiaseds=False));ax.set(xlim=(-1,1),ylim=(-1,1),title=f'Approximate driver perspective {index+1}: actual meshes, illustrative surface colors');ax.set_aspect('equal');ax.set_xticks([]);ax.set_yticks([])
        if plant_rows:
            plants=np.asarray([row['position']for row in plant_rows]);rel=plants-eye;dep=rel@forward;keep=(dep>1)&(np.linalg.norm(rel[:,:2],axis=1)<1250);screen=np.c_[rel[keep]@right,rel[keep]@up]/dep[keep,None]/np.tan(np.radians(85/2));screen[:,1]*=16/9;ax.scatter(screen[:,0],screen[:,1],s=1,c='#285c31',alpha=.6)
        save(fig,f'07_driver_approx_{index+1}.png');camera_rows.append({'road_frame':i,'road_chainage_m':float(distance[i]),'declared_eye_xyz_m':eye.tolist(),'heading_degrees':heading,'horizontal_FOV_degrees':85,'aspect_ratio':'16:9','classification':'Approximate offline perspective projection, not a native driver camera or matched screenshot; flat illustrative colors and vegetation root markers'})
    if audit:
        defects=load(audit)['defects'];row=next(d for d in defects if Path(d['screenshot']).exists())
        fig,axes=plt.subplots(1,2,figsize=(16,6));axes[0].imshow(Image.open(row['screenshot']));axes[0].axis('off');axes[0].set_title('BEFORE: retained actual P3.5R2 native screenshot')
        axes[1].imshow(Image.open(output/'07_driver_approx_1.png'));axes[1].axis('off');axes[1].set_title('AFTER DESIGN: actual generated mesh, approximate unrelated camera')
        fig.suptitle('Not a matched native before/after: old camera pose unavailable');save(fig,'08_before_after_design.png')
    # Conservative footprint exposure rays: no assertion of terrain occlusion.
    covered=shapely.union_all([domain,ground,shape(next(f['geometry']for f in pgeo['features']if f['properties']['role']=='frozen_landscape03')),shape(next(f['geometry']for f in pgeo['features']if f['properties']['role']=='road_lane'))])
    rows=[]
    for u in [0,.1,.25,.5,.75,.9,1]:
        i=int(round(u*(len(road)-1)));p=road[i]
        for angle in range(0,360,15):
            rayd=np.arange(50,4001,50);xy=p[:2]+rayd[:,None]*np.array([np.cos(np.radians(angle)),np.sin(np.radians(angle))]);inside=shapely.covers(covered,shapely.points(xy));missing=np.flatnonzero(~inside)
            rows.append({'road_frame':i,'chainage_m':float(distance[i]),'azimuth_world_degrees':angle,'first_uncovered_sample_m':None if not len(missing)else int(rayd[missing[0]]),'maximum_covered_sampling_distance_m':4000,'interpretation':'Conservative XY coverage only; source/terrain relief may occlude or expose boundary; native Unknown'})
    visibility={'schema':'nsjt-p40-driver-coverage-risk/1','sample_step_m':50,'rows':rows,'rays':len(rows),'rays_with_possible_uncovered_footprint_within_4km':sum(x['first_uncovered_sample_m']is not None for x in rows),'classification':'Remaining possible horizon/void exposure, not proof every boundary is visible','camera_previews':camera_rows}
    (output/'driver_coverage_risks.json').write_bytes(jb(visibility));
    result={'schema':'nsjt-p40-offline-previews/1','terrain_sha256':sha(terrain/'regional_geometry.npz'),'files':{n:sha(output/n)for n in output_files},'native_equivalence':'Unknown','visibility':visibility['classification'],'source_triangles':len(source),'new_terrain_triangles':len(t),'procedural_parcels':len(parcel_rows),'new_vegetation_preview_markers':len(plant_rows),'vegetation_preview_policy':'Markers show actual placement roots, not native tree shape rendering','generator_sha256':sha(__file__)}
    (output/'manifest.json').write_bytes(jb(result));return result


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--output',type=Path,required=True);p.add_argument('--terrain',type=Path,required=True);p.add_argument('--context',type=Path,required=True);p.add_argument('--environment',type=Path);p.add_argument('--audit',type=Path);a=p.parse_args();print(json.dumps(generate(a.output,a.terrain,load(a.context),a.environment,a.audit)))
