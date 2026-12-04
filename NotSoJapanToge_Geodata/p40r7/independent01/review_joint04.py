"""Actual combined topology, finite free-edge support and serializer partitions."""
import json,sys,hashlib,collections,xml.etree.ElementTree as ET
from pathlib import Path
import numpy as np,shapely
sys.path.insert(0,str(Path.cwd()/'tools'))
from p40r_clearance import TerrainIndex
from p40_build import terrain_dae
from p30_backend import NS
from finite_math import interval,union
D=Path(r'D:\NotSoJapanToge_Geodata');O=D/'p40r7/independent01';J=D/'p40r7/joint04'
def load(p):return json.loads(p.read_text())
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
a=np.load(J/'geometry.npz');raw=np.load(D/'p40r6/joint12/unconformed_geometry.npz');base=np.load(D/'p40r3/source_collision_owner01/geometry.npz');v,t=a['vertices'],a['triangles'];rim=load(J/'rim.json');new=np.array(rim['final_new_face_indices']);newset=set(new);used=np.unique(t[new]);n=len(base['triangles']);q=v[t[new]]
e=np.sort(np.r_[t[:,[0,1]],t[:,[1,2]],t[:,[2,0]]],axis=1);ee,cc=np.unique(e,axis=0,return_counts=True);counts={tuple(edge):int(count)for edge,count in zip(ee,cc)};ne=np.unique(np.sort(np.r_[t[new, :2],t[new, 1:],t[new][:,[2,0]]],axis=1),axis=0);free=np.array([edge for edge in ne if counts[tuple(edge)]==1],int);nonmanifold=[edge.tolist()for edge in ne if counts[tuple(edge)]>2]
s=np.load(D/'p40/context01/boundaries.npz')['source_triangles'];ledger=load(D/'p40/context01/source_boundary_ledger.json');bounds={r['id']:r for r in load(D/'p40/context01/source_scene_bounds.json')};offset=0;physical=[]
for row in ledger:
 count=row['triangles'];r=bounds[row['id']]
 if r.get('collisionType')=='Visible Mesh Final'and r.get('hidden')is not True:physical.append(s[offset:offset+count])
 offset+=count
assert offset==len(s)
retained=np.setdiff1d(np.flatnonzero(a['collision_enabled']),new);frozen=np.load(D/'p33/engineering03/haruna_akagi_3_7500_3301/geometry.npz')
layers=[('actual_catalog_physical_source',np.concatenate(physical)),('frozen_physical_road',frozen['vertices'][frozen['triangles']]),('retained_physical_generated',v[t[retained]])]
indices=[(label,TerrainIndex(qq.reshape(-1,3),np.arange(qq.size//3).reshape(-1,3)))for label,qq in layers];freerows=[]
for edge in free:
 seg=v[edge];hits={};box=np.array([seg.min(0)-1e-7,seg.max(0)+1e-7])
 for label,index in indices:
  hits[label]=union([iv for j in index.bounds_candidates(box)if(iv:=interval(seg,index.tri[j]))])
 freerows.append({'edge':edge.tolist(),'segment_m':seg.tolist(),'length_m':float(np.linalg.norm(seg[1]-seg[0])),'coverage':hits,'complete_finite_coverage':union([iv for rows in hits.values()for iv in rows])==[[0.,1.]]})
# Full indexed mesh broadphase; inspect only vertices of the changed rim.
tree=shapely.STRtree(shapely.linestrings(v[ee,:2]));tj=[]
for ident in used:
 p=v[ident]
 for j in tree.query(shapely.Point(p[:2]),predicate='dwithin',distance=1e-7):
  edge=ee[j]
  if ident in edge:continue
  aa,bb=v[edge];delta=bb-aa;length=np.linalg.norm(delta)
  if length<=2e-7:continue
  u=float((p-aa)@delta/(length*length));distance=float(np.linalg.norm(p-aa-u*delta))
  if u*length>1e-7 and (1-u)*length>1e-7 and distance<=1e-7:tj.append({'rim_vertex':int(ident),'edge':edge.tolist(),'parameter':u,'distance_m':distance,'edge_incidence':int(cc[j])})
# Actual emission boundaries are owner + role/material + physical flag. Original
# chunks use the same gradient/role material labels as the current compiler.
normal=np.cross(v[t[:,1]]-v[t[:,0]],v[t[:,2]]-v[t[:,0]]);gradient=np.linalg.norm(normal[:,:2],axis=1)/np.maximum(abs(normal[:,2]),1e-20);kind=np.where(gradient>1.15,'rock',np.where(gradient>.65,'soil','grass'));kind=np.where(a['roles']==2,'grass',kind);kind=np.where(a['roles']==4,'rock',kind)
keys=[(int(a['owners'][i]),str(kind[i]),bool(a['collision_enabled'][i]))for i in range(len(t))];relevant=set(keys[i]for i in new);relevant.update(keys[i]for i in range(n)if len(set(t[i])&set(used)))
partition=[];reconstructions=collections.defaultdict(list)
for key in sorted(relevant):
 ids=np.array([i for i,k in enumerate(keys)if k==key]);u,iv=np.unique(t[ids],return_inverse=True);f=iv.reshape(-1,3);origin=v[u].mean(0);local=v[u]-origin;qlocal=local.astype(np.float32).astype(float);norm=np.cross(local[f[:,1]]-local[f[:,0]],local[f[:,2]]-local[f[:,0]]);qn=np.cross(qlocal[f[:,1]]-qlocal[f[:,0]],qlocal[f[:,2]]-qlocal[f[:,0]]);worldf32=(local.astype(np.float32)+origin.astype(np.float32)).astype(float);wn=np.cross(worldf32[f[:,1]]-worldf32[f[:,0]],worldf32[f[:,2]]-worldf32[f[:,0]])
 try:
  dae,actualorigin=terrain_dae(v[u],f,'QA',f'qa_{len(partition)}');root=ET.fromstring(dae);node=next(n for n in root.iter('{'+NS+'}float_array')if 'position' in n.get('id',''));parsed=np.fromstring(node.text,sep=' ').reshape(-1,3);serialized={'accepted':True,'exact_local_roundtrip':bool(np.array_equal(parsed,local))}
 except ValueError as ex:serialized={'accepted':False,'reason':str(ex)}
 for ident,point in zip(u,qlocal+origin):
  if ident in used:reconstructions[int(ident)].append((key,point))
 partition.append({'key':key,'facets':len(f),'used_vertices':len(u),'origin_m':origin.tolist(),'minimum_twice_area_m2':float(np.linalg.norm(norm,axis=1).min()),'actual_serializer':serialized,'local_float32_collapsed_faces':int((np.linalg.norm(qn,axis=1)<1e-10).sum()),'local_float32_reversed_faces':int((np.einsum('ij,ij->i',norm,qn)<=0).sum()),'local_float32_maximum_vertex_error_m':float(np.linalg.norm(qlocal-local,axis=1).max()),'conditional_world_float32_collapsed_faces':int((np.linalg.norm(wn,axis=1)<1e-10).sum())})
seams=[{'vertex':ident,'partition_count':len(rows),'maximum_local_f32_reconstruction_gap_m':max(float(np.linalg.norm(x[1]-y[1]))for x in rows for y in rows)}for ident,rows in reconstructions.items()if len(rows)>1]
protected=rim['protected_intersection_edges'];missing=[edge for edge in protected if tuple(sorted(edge))not in counts]
contour=load(J/'root_function.json')['actual_joined_contour'];points=np.array([r['segment_m']for r in contour['contacts']]);pts,iv=np.unique(points.reshape(-1,3),axis=0,return_inverse=True);ce=set(tuple(sorted(e))for e in iv.reshape(-1,2));deg=collections.Counter(i for edge in ce for i in edge)
result={'schema':'nsjt-p40r7-independent-actual-joint-review/1','review_script_sha256':sha(__file__),'finite_math_sha256':sha(Path(__file__).with_name('finite_math.py')),'geometry_sha256':sha(J/'geometry.npz'),'frozen_execution_sha256':sha(J/'execution_version.py'),'raw_input_vertex_prefix_exact':bool(np.array_equal(v[:len(raw['vertices'])],raw['vertices'])),'retained_input_face_prefix_exact':bool(np.array_equal(t[:n],base['triangles'])),'retained_input_collision_prefix_exact':bool(np.array_equal(a['collision_enabled'][:n],base['collision_enabled'])),'rim_facets':len(new),'rim_role_ids':np.unique(a['roles'][new]).tolist(),'rim_owner_ids':np.unique(a['owners'][new]).tolist(),'minimum_rim_twice_area_m2':float(np.linalg.norm(np.cross(q[:,1]-q[:,0],q[:,2]-q[:,0]),axis=1).min()),'global_rim_nonmanifold_edges':nonmanifold,'actual_global_rim_free_edges':len(free),'unsupported_global_rim_free_edges':sum(not r['complete_finite_coverage']for r in freerows),'free_edges':freerows,'global_rim_T_joint_candidates':tj,'protected_intersection_edges':len(protected),'protected_edges_missing_in_actual_mesh':missing,'export_partitions':partition,'shared_partition_vertices':len(seams),'maximum_local_float32_partition_seam_gap_m':max((r['maximum_local_f32_reconstruction_gap_m']for r in seams),default=0),'partition_seams':seams,'actual_root_report_exact_contact_graph':{'segments':len(ce),'vertices':len(pts),'non_degree_two_vertices':{str(i):d for i,d in deg.items()if d!=2},'scope':'Independent exact topology on reported actual finite contacts; not full independent root-source triangle intersection replay'},'native_precision':'Unknown. Partition local F32 and optional world-F32 arithmetic are conditional stress only. Native/physical seam equality is not established by double identity.','qualified':False}
(O/'joint04_replay01.json').write_text(json.dumps(result,indent=2)+'\n');print({k:v for k,v in result.items()if k not in('free_edges','partition_seams','export_partitions','global_rim_T_joint_candidates')});print('T_joint_candidates',len(tj));print(json.dumps(partition,indent=2))
