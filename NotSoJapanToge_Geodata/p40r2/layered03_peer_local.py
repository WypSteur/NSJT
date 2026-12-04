import sys,numpy as np,collections,json
sys.path.insert(0,'tools');import p40r2_scenery as s
from p40r_clearance import TerrainIndex,classify_contact
D=s.DATA/'p40r2';out=D/'independent_layered03_local01';out.mkdir();a=np.load(D/'layered_ownership03/unified_geometry.npz');v,t,role=a['vertices'],a['triangles'],a['roles'];ri=np.flatnonzero(role==0);ci=np.flatnonzero(role==1);index=TerrainIndex(v,t[ri]);hits=index.compare_triangles(v[t[ci]],burial_screen=False,include_all_pairs=True);counts=collections.Counter();strong=[]
for i,j in hits['all_contact_pairs']:
 r=classify_contact(v[t[ci[i]]],index.tri[j]);counts[r['classification']]+=1
 if r['classification']in s.CRITICAL:strong.append({'regional_face':int(ri[j]),'collar_face':int(ci[i]),**r})
junction=s.load(D/'layered_ownership03/layer_junctions.json');categories=collections.Counter();examples=[]
for row in junction:
 ids=np.asarray(row['facets']);faces=v[t[ids]];norm=np.cross(faces[:,1]-faces[:,0],faces[:,2]-faces[:,0]);norm/=np.linalg.norm(norm,axis=1)[:,None];roles=role[ids];cn=norm[roles==1];rn=norm[roles==0];cc=abs(cn[0]@cn[1])if len(cn)==2 else None;rr=abs(rn[0]@rn[1])if len(rn)==2 else None
 tag='regional-to-continuous-collar T-junction'if len(ids)==3 and cc is not None and cc>1-1e-6 else'four-face crossing requires ownership qualification'if len(ids)==4 else'multi-face bend junction requires attribution';categories[tag]+=1
 if len(ids)==4:examples.append({**row,'collar_coplanar_normal_cosine':float(cc),'regional_coplanar_normal_cosine':float(rr)})
r={'schema':'nsjt-p40r2-independent-layered-local-contact/1','geometry_sha256':s.sha(D/'layered_ownership03/unified_geometry.npz'),'actual_regional_facets':len(ri),'actual_collar_facets':len(ci),'actual_3D_contact_pairs':len(hits['all_contact_pairs']),'classification_counts':dict(counts),'critical_contact_examples':strong[:20],'critical_contact_pair_count':len(strong),'indexed_junction_categories':dict(categories),'four_face_examples':examples,'degenerate_candidate_pairs':hits['degenerate_candidate_pairs'],'status':'Actual contact geometry screen; explicitTjunction/multilayer ownership not native acceptance','source_changed':False};s.save(out/'review.json',r);print(json.dumps(r))
