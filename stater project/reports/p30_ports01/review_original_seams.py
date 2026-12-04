import json,sys,zipfile
from pathlib import Path
import numpy as np
sys.path.insert(0,'tools')
import p30_ports as p
c=json.loads(Path('reports/p30_ports01/catalog.json').read_text());report=[]
for sid,portid,lines in [('gameproject_akina_day_dry','nsjt.port.akina.end.v1',[732,792]),('gameproject_akagi','nsjt.port.akagi.start.v1',[856,1084,1144])]:
 port=next(a for a in c['ports'] if a['id']==portid);origin=np.array(port['local']['position_m']);t=np.array(port['local']['outward_tangent_unit']);n=np.array(port['local']['surface_normal_unit']);l=np.cross(n,t);basis=np.array([t,l,n]).T
 edge=(np.array(port['local']['edge_polyline_m'])-origin)@basis
 with zipfile.ZipFile(p.ROOT.parent/'Initial D The Arcade Map Ports'/f'{sid}.zip') as z:
  records=p.load_scene_records(z);names={x.lower():x for x in z.namelist()}
  for line in lines:
   r=next(r for r in records if r['_line']==line and '/exported/' in r['_member'])
   member=names[r['shapeName'].lstrip('/').lower()];tri,refs=p.geometry_triangles(p.parse_dae(z.read(member)),r);local=(tri-origin)@basis
   broad=np.all(local.max(axis=1)>[-2,-port['local']['width_m']/2-.5,-.5],axis=1)&np.all(local.min(axis=1)<[5,port['local']['width_m']/2+.5,.5],axis=1)
   ts=local[broad];ref=[refs[i] for i in np.flatnonzero(broad)]
   rec={'stage':sid,'line':line,'member':member,'collisionType':r.get('collisionType','<omitted>'),'boundary_chain_local':edge.tolist(),'near_triangles':[]}
   for q,rr in zip(ts,ref):
    beyond=q[:,0]-np.interp(q[:,1],edge[:,1],edge[:,0])
    elev=q[:,2]-np.interp(q[:,1],edge[:,1],edge[:,2])
    rec['near_triangles'].append({'ref':rr,'local_vertices':q.tolist(),'vertex_outward_delta_from_piecewise_boundary_m':beyond.tolist(),'vertex_height_above_piecewise_boundary_m':elev.tolist()})
   report.append(rec)
   print(sid,line,'count',len(ts),'maxoutward',max([max(q['vertex_outward_delta_from_piecewise_boundary_m']) for q in rec['near_triangles']],default=None),'maxz',max([max(q['vertex_height_above_piecewise_boundary_m']) for q in rec['near_triangles']],default=None))
Path('reports/p30_ports01/original_seam_surfaces.local.json').write_text(json.dumps(report,indent=2)+'\n')
