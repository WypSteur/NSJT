"""Independent 3D numerical derivative bound, exact anchors, and finite snap targets."""
import argparse,sys
from pathlib import Path
import numpy as np
sys.path.insert(0,str(Path.cwd()/'tools'))
from p40_context import DATA,load,save,sha
from p40r3_composition import finite_distance
from p40r2_scenery import SourceCache

def distances(points,parents):
 values=[]
 for start in range(0,len(points),32):
  pp=np.asarray(points[start:start+32]);query=np.repeat(pp,len(parents),axis=0);ref=np.tile(parents,(len(pp),1,1));d=finite_distance(query,ref).reshape(len(pp),len(parents));values.extend(d.min(1).tolist())
 return np.array(values)
def probes(q):return np.unique(np.r_[q.reshape(-1,3),q.mean(1),q[:,[0,1]].mean(1),q[:,[1,2]].mean(1),q[:,[2,0]].mean(1)],axis=0)
def run(name):
 p=DATA/'p40r6'/name;a=np.load(p/'geometry.npz');raw=np.load(p/'unconformed_geometry.npz');base=np.load(DATA/'p40r3/source_collision_owner01/geometry.npz');new=np.array(load(p/'rim.json')['final_new_face_indices']);old=np.array(load(p/'unconformed_rim.json')['new_face_indices']);v=a['vertices'];q=v[a['triangles'][new]];oq=raw['vertices'][raw['triangles'][old]];points=probes(q);opoints=probes(oq);d=distances(points,oq);od=distances(opoints,q);n=len(base['vertices']);count=min(len(v),len(raw['vertices']));delta=np.linalg.norm(v[:count]-raw['vertices'][:count],axis=1);moved=np.flatnonzero(delta>0);anchorchange=moved[moved<n];targetchanged=moved[moved>=n];contacts=load(p/'unconformed_rim_contacts.json');cache=SourceCache()
 try:planes=np.array([cache.get(r['source_consumer'])['triangles'][r['source_face']]for r in contacts['critical_contacts']if r['kind']=='active_source'])
 finally:cache.close()
 targetdist=distances(v[targetchanged],planes)if len(targetchanged)else np.array([])
 report={'schema':'nsjt-p40r6-independent-3d-generated-rim-reconstruction/1','geometry_sha256':sha(p/'geometry.npz'),'raw_ribbon_sha256':sha(p/'unconformed_geometry.npz'),'code_sha256':sha(Path(__file__)),'exact_anchor_prefix_count':n,'changed_anchor_indices':anchorchange.tolist(),'maximum_initial_target_vertex_move_m':float(delta.max(initial=0)),'initial_target_vertices_moved':len(targetchanged),'moved_target_maximum_distance_to_actual_finite_source_facet_m':float(targetdist.max(initial=0)),'forward_samples':len(points),'reverse_samples':len(opoints),'maximum_final_rim_sample_distance_to_actual_raw_ribbon_union_m':float(d.max(initial=0)),'maximum_raw_ribbon_sample_distance_to_actual_final_rim_union_m':float(od.max(initial=0)),'sampled_3d_derivative_within_1e_7_m':bool(max(d.max(initial=0),od.max(initial=0))<=1e-7),'limits':'Finite vertices, all edge midpoints and facet centroids of both actual unions. Production per-parent planar Hausdorff/area evidence and independent global topology/support are separate; this sample screen alone is not a continuous Hausdorff proof','native_acceptance':'Unknown'};save(DATA/'p40r6/independent01'/(name+'_3d_band01.json'),report);print(report)
if __name__=='__main__':run(sys.argv[1])
