"""Read-only actual source base/side-crease diagnostics at two degree-two extrema."""
import sys,json
from pathlib import Path
import numpy as np
ROOT=Path(r'C:\Users\WypSteur\Desktop\Not so Japan Toge\beamng-japan-codex-starter');sys.path.insert(0,str(ROOT/'tools'))
from p40_context import DATA,load,save,sha
from p40r2_scenery import SourceCache
from p40r6_joint import curtain_section
from p40r3_composition import finite_distance
p=DATA/'p40r6/joint05';graph=load(DATA/'p40r6/independent01/curtain_extrema_endpoint_graph01.json');comps=load(DATA/'p40r4/infrastructure03/components.json');pairs=load(p/'contacts.json')['pairs'];rows=[];seen=set();cache=SourceCache()
try:
 for witness in graph:
  if witness['aggregate_unique_segment_degree']!=2:continue
  point=np.array(witness['point']);key=tuple(point)
  if key in seen:continue
  seen.add(key);c=next(c for c in comps if c['id']==witness['component']);obj=cache.get(c['consumer']);source=obj['triangles'][c['source_facets']];relevant=[r for r in pairs if r['consumer']==c['consumer']and r['source_facet']in c['source_facets']and r['generated_collision_enabled']and r['attribution']=='Unresolved new contact extent'];branches=[]
  for neighbor in witness['neighbors']:
   neighbor=np.array(neighbor);d=neighbor-point;unit=d/np.linalg.norm(d);tangent=d[:2]/np.linalg.norm(d[:2]);direction=np.array([-tangent[1],tangent[0]]);matching=[]
   for r in relevant:
    seg=np.array(r['contact']['witnesses']);delta=seg[-1]-seg[0];den=delta@delta;uu=np.clip((point-seg[0])@delta/den,0,1);vv=np.clip((neighbor-seg[0])@delta/den,0,1)
    if max(np.linalg.norm(point-seg[0]-uu*delta),np.linalg.norm(neighbor-seg[0]-vv*delta))>1e-6:continue
    tri=obj['triangles'][r['source_facet']];n=np.cross(tri[1]-tri[0],tri[2]-tri[0]);n/=np.linalg.norm(n);matching.append({'source_facet':r['source_facet'],'source_normal':n.tolist(),'source_triangle':tri.tolist(),'generated_face':r['generated_face'],'contact_classification':r['classification']})
   sections=[]
   for fraction in [0.,1e-3,.01,.1,.5]:
    pp=point+fraction*d;sections.append({'fraction_toward_neighbor':fraction,'point':pp.tolist(),'section':curtain_section(source,pp,direction)})
   branches.append({'contact_neighbor':neighbor.tolist(),'outgoing_direction':unit.tolist(),'matching_actual_source_contacts':matching,'perpendicular_finite_sections':sections})
  near=[]
  distances=finite_distance(np.repeat(point[None],len(source),axis=0),source)
  for j in np.flatnonzero(distances<=1e-6):
   tri=source[j];n=np.cross(tri[1]-tri[0],tri[2]-tri[0]);n/=np.linalg.norm(n);near.append({'source_facet':int(c['source_facets'][j]),'normal':n.tolist(),'triangle':tri.tolist(),'distance_to_point_m':float(distances[j])})
  angle=float(np.degrees(np.arccos(np.clip(np.dot(np.array(branches[0]['outgoing_direction']),np.array(branches[1]['outgoing_direction'])),-1,1))))
  rows.append({'component':c['id'],'point':point.tolist(),'aggregate_contact_degree':2,'standing_boundary_distance_m':witness['boundary_distance_m'],'source_collisionType':obj['record'].get('collisionType'),'outgoing_branch_angle_degrees':angle,'source_facets_incident_at_point':near,'branches':branches})
finally:cache.close()
r={'schema':'nsjt-p40r6-independent-interior-extrema-geometry/1','geometry_sha256':sha(p/'geometry.npz'),'code_sha256':sha(Path(__file__)),'rows':rows,'scope':'Actual source normals/contact directions/finite sections; no inferred global solid or physical acceptance from pair counts'};save(DATA/'p40r6/independent01/curtain_interior_extrema_geometry01.json',r)
for r in rows:
 print(r['component'],r['point'],'angle',r['outgoing_branch_angle_degrees'],'incident normals',[(q['source_facet'],q['normal'])for q in r['source_facets_incident_at_point']])
 for b in r['branches']:print(' branch',[(q['source_facet'],q['source_normal'])for q in b['matching_actual_source_contacts']],[(x['fraction_toward_neighbor'],x['section'].get('buried_extent_m'),x['section'].get('exposed_extent_m'))for x in b['perpendicular_finite_sections']])
