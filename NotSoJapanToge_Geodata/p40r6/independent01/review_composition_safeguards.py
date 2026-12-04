import sys,json
from pathlib import Path
import numpy as np
sys.path.insert(0,str(Path.cwd()/'tools'))
from p40_context import DATA,save,sha
from p40r6_composition import compose_generated
base={'vertices':np.array([[0,0,0],[1,0,0],[0,1,0]],float),'triangles':np.array([[0,1,2]]),'owners':np.array([0]),'roles':np.array([0]),'parent_triangle':np.array([0]),'collision_enabled':np.array([True])}
a={k:v.copy()for k,v in base.items()};a['vertices']=np.r_[a['vertices'],[[1,1,0]]];a['triangles']=np.r_[a['triangles'],[[0,3,2]]]
for k in('owners','roles','parent_triangle','collision_enabled'):a[k]=np.r_[a[k],a[k]]
b={k:v.copy()for k,v in base.items()};b['vertices'][0,2]=.1
rows=[]
for labels in [('uniqueA','uniqueB'),('duplicate','duplicate')]:
 try:
  result,_=compose_generated(base,[(labels[0],a),(labels[1],b)]);rows.append({'labels':labels,'rejected':False,'original_independent_face_xyz':a['vertices'][a['triangles'][-1]].tolist(),'result_new_face_xyz':result['vertices'][result['triangles'][-1]].tolist()})
 except ValueError as e:rows.append({'labels':labels,'rejected':True,'reason':str(e)})
c={k:v.copy()for k,v in base.items()};c['parent_triangle'][0]=999;result,_=compose_generated(base,[('lineage_edit',c)]);rows.append({'retained_parent_triangle_edit':999,'output_parent_triangle':result['parent_triangle'].tolist(),'rejected':False})
save(DATA/'p40r6/independent01/composition_safeguard_adversaries01.json',{'code_sha256':sha(Path.cwd()/'tools/p40r6_composition.py'),'rows':rows});print(json.dumps(rows,indent=2))
