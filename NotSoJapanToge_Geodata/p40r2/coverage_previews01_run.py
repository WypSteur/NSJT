from pathlib import Path
import sys,json,numpy as np,shapely
from shapely.geometry import shape
sys.path.insert(0,str(Path.cwd()/'tools'))
from p40_context import load,save,sha,DATA
D=DATA/'p40r2';out=D/'coverage_previews01';out.mkdir(exist_ok=False)
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
old=shape(load(DATA/'p40r/terrain_seed05/domain.geojson'));new=shape(load(D/'coverage01/domain.geojson'));request=shape(load(D/'coverage01/request_cells.geojson'));witness=load(D/'coverage01/missing_witnesses.json');ctx=load(DATA/'p40/context01/context.json');road=np.array([r['position']for r in load(ctx['candidate_path'])['frames']]);a=np.load(D/'coverage01/geometry.npz');oldreport=load(DATA/'p40r/visibility_successor05/report.json');newreport=load(D/'coverage_visibility01/report.json')
def outline(ax,g,col,label,lw=.6):
 parts=list(g.geoms)if hasattr(g,'geoms')else[g]
 for i,p in enumerate(parts):
  if p.geom_type=='Polygon':ax.plot(*p.exterior.xy,color=col,lw=lw,label=label if i==0 else None)
fig,axs=plt.subplots(1,2,figsize=(14,7))
for ax,title,mode in zip(axs,['BEFORE:9expectedlandtargets outsideactualfootprint','AFTER:boundedactualpatchgeometry, nativeviewUnknown'],[0,1]):
 outline(ax,old,'#a49d80','Prioractualgenerateddomain');ax.plot(road[:,0],road[:,1],color='black',lw=1,label='Unchanged7.5kmphysicalroad')
 if mode:
  for p in (list(new.geoms)if hasattr(new,'geoms')else[new]):ax.fill(*p.exterior.xy,color='#8cb77a',alpha=.8)
  outline(ax,new,'#426739','Newactualgeneratedpatch')
 points=np.array([r['expected_xyz']for r in witness]);ax.scatter(points[:,0],points[:,1],color='#2a6e31'if mode else'#bd3939',s=18,label='9frozenexpectedlandwitnesses');ax.set_aspect('equal');ax.set(xlim=(-11400,1600),ylim=(-4800,6500),xlabel='WorldX(m)',ylabel='WorldY(m)',title=title);ax.legend(fontsize=7)
fig.text(.01,.01,'OFFLINEactualtriangles/coverage, identical64camera model. 9→0uncoveredexpectedtargets; no native visual/contactacceptance. Source/OptionBunchanged.',fontsize=8);fig.tight_layout(rect=(0,.03,1,1));fig.savefig(out/'01_bounded_coverage_before_after.png',dpi=145);plt.close(fig)
fig,axs=plt.subplots(1,2,figsize=(14,6))
for ax,bounds,title in zip(axs,[(-6750,4700,-6050,6200),(-3150,-4500,-2450,-3000)],['Northernboundedpatch','Southernboundedpatch/cache-supportedmargin']):
 ax.tripcolor(a['vertices'][:,0],a['vertices'][:,1],a['triangles'],a['vertices'][:,2],shading='flat',cmap='terrain');outline(ax,old,'#7d7562','Priorboundary',1.);outline(ax,request,'#6666bb','Nominated512mcells',.5);pts=np.array([r['expected_xyz']for r in witness]);ax.scatter(pts[:,0],pts[:,1],color='#b52d29',s=15);ax.set_aspect('equal');ax.set(xlim=(bounds[0],bounds[2]),ylim=(bounds[1],bounds[3]),xlabel='WorldX(m)',ylabel='WorldY(m)',title=title);ax.legend(fontsize=7)
fig.text(.01,.01,'GenerateddesignZfromretainedGSIreference, not literalmeasuredaltitude. 32,768m²unavailableoutermarginclipped; all9mandatorytargetsretained. NoextraDEMdownload.',fontsize=8);fig.tight_layout(rect=(0,.03,1,1));fig.savefig(out/'02_actual_patch_elevations.png',dpi=145);plt.close(fig)
save(out/'manifest.json',{'schema':'nsjt-p40r2-boundedcoverage-previews/1','files':{p.name:sha(p)for p in out.glob('*.png')},'actual_coverage_geometry_sha256':sha(D/'coverage01/geometry.npz'),'unchanged_camera_count':newreport['camera_count'],'unchanged_rays':newreport['ray_count'],'before':oldreport['ground_probe_counts'],'after':newreport['ground_probe_counts'],'generator_script_sha256':sha(__file__),'native':'Unknown'});print(str(out))
