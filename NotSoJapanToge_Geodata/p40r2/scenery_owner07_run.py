import sys,numpy as np,json
sys.path.insert(0,'tools');import p40r2_scenery as s
from p40_terrain import boundary_edges
D=s.DATA;out=D/'p40r2/scenery_collision_owner07';out.mkdir();a=np.load(D/'p40r/terrain_seed05/regional_geometry.npz');v,t=a['vertices'],a['triangles'];m=s.load(D/'p40r/terrain_seed05/manifest.json');enabled=np.zeros(len(t),bool)
for ch in m['chunks']:first,last=ch['triangle_range'];enabled[first:last]=ch['collisionType']!='None'
source=s.SourceCache()
try:
 result=s.coplanar_collision_ownership(v,t,source,[s.STRONG[1]],enabled)
 np.savez_compressed(out/'geometry.npz',**{k:result[k]for k in ['vertices','triangles','collision_enabled','parent_triangle']},collision_owner=np.asarray(result['collision_owner']))
 s.save(out/'collision_ownership.json',result['report']);before=boundary_edges(v,t);after=boundary_edges(result['vertices'],result['triangles']);print('boundary_counts',len(before),len(after))
 oldarea=sum(np.linalg.norm(np.cross(v[t[:,1]]-v[t[:,0]],v[t[:,2]]-v[t[:,0]]),axis=1));newv,newt=result['vertices'],result['triangles'];newarea=sum(np.linalg.norm(np.cross(newv[newt[:,1]]-newv[newt[:,0]],newv[newt[:,2]]-newv[newt[:,0]]),axis=1));print('surfacearea_difference',newarea-oldarea)
 # Actual collider query only active generated collision; render coverage retained.
 beforeq=s.recheck_consumers(v,t,[s.STRONG[1]],source);afterq=s.recheck_consumers(newv,newt[result['collision_enabled']],[s.STRONG[1]],source)
 s.save(out/'actual_collision_recheck.json',{'before_all_generated':beforeq,'after_active_generated_collision':afterq,'old_boundary_edges':len(before),'new_boundary_edges':len(after),'surface_3d_double_area_difference_m2':float(newarea-oldarea),'source_payload_changed':False})
 print(json.dumps(result['report']));print(json.dumps(afterq))
 controls=s.native_source_controls(s.STRONG,source);s.save(out/'same_facet_source_controls.json',controls);print(json.dumps([{k:v for k,v in r.items()if k!='matches'}for r in controls]))
finally:source.close()
