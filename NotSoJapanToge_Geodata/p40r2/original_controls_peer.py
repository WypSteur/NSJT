import sys,numpy as np,collections,json
sys.path.insert(0,'tools');import p40r2_scenery as s
from p40r_clearance import TerrainIndex,classify_contact
D=s.DATA;src=np.load(D/'p40/context01/boundaries.npz')['source_triangles'];idx=TerrainIndex(src.reshape(-1,3),np.arange(len(src)*3).reshape(-1,3));cache=s.SourceCache();out=D/'p40r2/scenery_original_controls01';out.mkdir();results=[]
for key in s.STRONG:
 a=cache.get(key);found=idx.compare_triangles(a['triangles'],burial_screen=False,include_all_pairs=True);counts=collections.Counter();upper=[];examples=[]
 for si,gi in found['all_contact_pairs']:
  r=classify_contact(a['triangles'][si],idx.tri[gi]);counts[r['classification']]+=1
  if key==s.STRONG[-1]and r.get('witnesses'):
   h=(np.asarray(r['witnesses'])-a['record']['pos'])@np.linalg.inv(np.asarray(a['record']['rotationMatrix']).reshape(3,3));upper.append(float(h[:,2].max()))
  if len(examples)<12:examples.append({'consumer_facet':si,'original_ground_facet':gi,**r})
 results.append({'consumer':key,'actual_original_ground_pairs':len(found['all_contact_pairs']),'classification_counts':dict(counts),'original_forest_max_local_up_height_m':max(upper)if upper else None,'examples':examples})
s.save(out/'review.json',{'schema':'nsjt-p40r2-original-ground-contact-control/1','original_geometry_sha256':s.sha(D/'p40/context01/boundaries.npz'),'results':results,'status':'Observed source geometry control only; not blanket waiver of new generated contact'});print(json.dumps(results));cache.close()
