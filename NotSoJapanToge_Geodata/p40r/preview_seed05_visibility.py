from pathlib import Path
import sys,json,collections
import numpy as np
import shapely
from shapely.geometry import shape,Point
ROOT=Path(r'C:\Users\WypSteur\Desktop\Not so Japan Toge\beamng-japan-codex-starter');sys.path.insert(0,str(ROOT/'tools'))
from p40r_visibility import load,sha,jb
D=Path(r'D:\NotSoJapanToge_Geodata\p40r');V=D/'visibility_successor05';out=D/'visibility_preview05';out.mkdir(exist_ok=False)
report=load(V/'report.json');probes=load(V/'expected_ground_probes.json');rays=load(V/'rays.json');boundary=load(V/'visible_boundaries.json');old=load(D/'visibility_successor04/report.json')
context=load(r'D:\NotSoJapanToge_Geodata\p40\context01\context.json');candidate=load(context['candidate_path']);road=np.array([f['position']for f in candidate['frames']]);pgeo=load(context['protected_geojson']);domain=shape(load(D/'terrain_seed05/domain.geojson'));source=shape(next(f['geometry']for f in pgeo['features']if f['properties']['role']=='source_ground'));lane=shape(next(f['geometry']for f in pgeo['features']if f['properties']['role']=='road_lane'));plane=np.load(D/'inputs01/source_planes.npz')['triangles'];planes=shapely.union_all(shapely.polygons(plane[:,:,:2]))
owner_counts=collections.defaultdict(collections.Counter);risks=[]
for p in probes:
 if 'expected_xyz'not in p:continue
 point=Point(p['expected_xyz'][:2]);owners=[name for name,g in [('generated',domain),('source_ground_XY',source),('OptionB_XY',planes),('protected_road_XY',lane)]if g.covers(point)]
 owner='+'.join(owners)if owners else'outside_all';owner_counts[p['status']][owner]+=1
 if p['status']not in('expected_ground_occluded','expected_ground_realized_by_actual_visible_surface'):
  risks.append(dict(p,coverage_owners=owners))
summary={'schema':'nsjt-p40r-seed05-risk-attribution/1','old04_counts':old['ground_probe_counts'],'actual05_counts':report['ground_probe_counts'],'counts_by_XY_owner':{k:dict(v)for k,v in owner_counts.items()},'risk_probes':risks,'generated_underside_ray_hits':report['visible_generated_underside_ray_hits'],'limitations':['XY owner attribution is not proof of actual 3Dsurface compatibility','SameexpectedXYZ probes may change because intendedDEMdesign smoothing changed; do not call delta a controlledvisualbenchmark','SourceallselectedLODlayer remains conditional on nativeLODselection','Historicalgeneratedfoundation excluded from bothsuccessor04and05']}
(out/'risk_attribution.json').write_bytes(jb(summary))
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
colors={'uncovered_expected_ground_visible':'#d62728','actual_surface_visible_beyond_expected_target':'#9467bd','expected_skyline_unrealized_inside_footprint':'#ff7f0e'}
def outline(ax,g,col,label):
 parts=list(g.geoms)if hasattr(g,'geoms')else[g]
 for i,p in enumerate(parts):
  if p.geom_type=='Polygon':ax.plot(*p.exterior.xy,color=col,lw=.5,label=label if i==0 else None)
fig,ax=plt.subplots(figsize=(13,9));outline(ax,domain,'#9b8c62','Actual successor generated domain');outline(ax,source,'#477b4c','Protected source ground XY');outline(ax,planes,'#648dad','Protected finite OptionB XY');ax.plot(road[:,0],road[:,1],color='black',lw=1,label='Unchanged physical road')
for status,color in colors.items():
 pts=np.array([p['expected_xyz']for p in probes if p.get('status')==status]);ax.scatter(pts[:,0],pts[:,1],s=12,alpha=.7,color=color,label=f'{status} ({len(pts)})')
ax.set_aspect('equal');ax.set(xlabel='WorldX(m)',ylabel='WorldY(m)',title='Seed05 actual 3D ray risks: no historical foundation');ax.legend(fontsize=8,loc='upper left');fig.text(.01,.01,'OFFLINE finite camera model; same-XY actual triangle + tolerance + LOS required. Source LOD selection/native rendering Unknown.',fontsize=8);fig.tight_layout(rect=(0,.03,1,1));fig.savefig(out/'01_visibility_risks.png',dpi=145);plt.close(fig)
fig,ax=plt.subplots(figsize=(13,8));outline(ax,domain,'#9b8c62','Actual generated domain');ax.plot(road[:,0],road[:,1],color='black',lw=1,label='Unchanged physical road');by={p['sample_index']:p for p in boundary['visible_samples']};pts=np.array([p['world_xyz']for p in by.values()]);ax.scatter(pts[:,0],pts[:,1],s=9,color='#ae3840',label=f'{len(pts)}distinct visible boundary samples');ax.set_aspect('equal');ax.set(xlabel='WorldX(m)',ylabel='WorldY(m)',title='Seed05 finite generated boundary line-of-sight');ax.legend(fontsize=8);fig.text(.01,.01,'Visible boundary is an observation, not automatically a hole. Intentional source/terrain ownership and seam geometry require separate checks.',fontsize=8);fig.tight_layout(rect=(0,.03,1,1));fig.savefig(out/'02_visible_boundaries.png',dpi=145);plt.close(fig)
files={f.name:sha(f)for f in out.glob('*.png')};(out/'manifest.json').write_bytes(jb({'schema':'nsjt-p40r-visibility-previews/1','files':files,'actual_terrain_sha256':sha(D/'terrain_seed05/regional_geometry.npz'),'inputs':{str(V/f):sha(V/f)for f in('report.json','rays.json','expected_ground_probes.json','visible_boundaries.json')},'native':'Unknown','generator_script':str(Path(__file__)),'generator_sha256':sha(__file__)}));print(json.dumps({'counts_by_XY_owner':summary['counts_by_XY_owner'],'distinct_visible_boundaries':len(by),'files':files}))
