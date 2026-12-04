import sys,numpy as np,json
from pathlib import Path
sys.path.insert(0,str(Path.cwd()/'tools'))
from p40_context import DATA,load,save,sha
from p40r2_scenery import SourceCache
r=load(DATA/'p40r6/independent01/curtain_interior_extrema_geometry01.json');cache=SourceCache();src=cache.get('p24_akina_63fe8432fdcb646ef991')['triangles'];proof=[]
for row in r['rows']:
 ids=[v['source_facet']for v in row['source_facets_incident_at_point']];aa,bb=src[ids];common=np.array([p for p in aa if any(np.array_equal(p,q)for q in bb)]);p=np.array(row['point']);d=common[1]-common[0];u=(p-common[0])@d/(d@d);foot=common[0]+u*d
 proof.append({'component':row['component'],'incident_source_facets':ids,'source_common_edge':common.tolist(),'point':p.tolist(),'point_edge_parameter':float(u),'point_distance_to_actual_shared_edge_m':float(np.linalg.norm(p-foot)),'actual_edge_lower_buried_z_m':float(p[2]-common[:,2].min()),'actual_edge_upper_exposed_z_m':float(common[:,2].max()-p[2]),'standing_normals':[v['normal']for v in row['source_facets_incident_at_point']],'source_shared_edge_is_buried_and_exposed':bool(0<u<1 and np.linalg.norm(p-foot)<1e-6 and p[2]-common[:,2].min()>1e-6 and common[:,2].max()-p[2]>1e-6)})
cache.close();save(DATA/'p40r6/independent01/curtain_interior_crease_edges01.json',{'geometry_sha256':r['geometry_sha256'],'rows':proof,'scope':'Actual unchanged source shared vertical crease, not an endpoint exemption or inferred closed solid'});print(json.dumps(proof,indent=2))
