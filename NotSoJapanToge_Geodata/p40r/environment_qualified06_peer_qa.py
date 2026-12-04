import sys,numpy as np,json,zipfile,collections
from pathlib import Path
sys.path.insert(0,'tools');import p40r_clearance as c
D=c.DATA;old=D/'p40r/environment_seed05';new=D/'p40r/environment_qualified06';out=D/'p40r/independent_environment_qualified06_01';out.mkdir();report=c.load(new/'top_geometry_qualification.json');defs=c.load(old/'generated_managedItemData.json');index=c.TerrainIndex.from_npz(D/'p40r/terrain_seed05/regional_geometry.npz');check=[];rejected=[];retained=0;allrows={};idmap={}
for n in ['agricultural_parcels.geojson','catalog.json','config.json','generated_managedItemData.json','land_use_zones.geojson']:
 assert(old/n).read_bytes()==(new/n).read_bytes(),n
check.append('Non-Forest environment definitions, zones/parcels/config byte-identical')
with zipfile.ZipFile(c.BASE)as z:
 for key,definition in defs.items():
  src=(old/'forest'/(key+'.forest4.json')).read_bytes().splitlines();dst=(new/'forest'/(key+'.forest4.json')).read_bytes().splitlines();i=0
  local,_=c.payload_triangles(z.read(definition['shapeFile'].lstrip('/')));flat=local.reshape(-1,3);threshold=flat[:,2].max()-max(np.ptp(flat[:,2])*.01,1e-6);tops=list(flat[flat[:,2]>=threshold])
  for face in local:
   for p,q in zip(face,np.roll(face,-1,axis=0)):
    if min(p[2],q[2])>=threshold:tops.append((p+q)*.5)
  top=np.unique(tops,axis=0)
  for ordinal,line in enumerate(src,1):
   row=json.loads(line);allrows[(key,ordinal)]=row
   world=top@np.asarray(row['rotationMatrix']).reshape(3,3)*row['scale']+row['pos'];surfaces=index.sample(world);delta=max((height-p[2]for p,hits in zip(world,surfaces)for _,height in hits),default=-np.inf)
   mustreject=delta>.03
   if mustreject:rejected.append({'type':key,'previous_record_index':ordinal,'max_independent_burial_m':float(delta)})
   else:
    assert i<len(dst)and line==dst[i],(key,ordinal,'retained raw row differs or reordered');i+=1;retained+=1;idmap[(key,ordinal)]=i
  assert i==len(dst),(key,'extra output rows')
expected={(r['type'],r['previous_record_index'])for r in report['rejected_generated_only']};actual={(r['type'],r['previous_record_index'])for r in rejected};assert expected==actual and len(expected)==13 and retained==4351
check.append('Independent actual triangle top-vertex/edge geometry test reproduces exact13 rejected identities')
check.append('All4351 retained Forest serialized records are ordered byte-identical subset, no metadata/rotation/position/scale changes')
ledger=c.load(new/'generated_placement_ledger.json');prior={(r['type'],r['record_index']):r for r in c.load(old/'generated_placement_ledger.json')}
for row in ledger:
 oldrow=prior[(row['type'],row['previous_record_index'])];expectedrow=dict(oldrow,previous_record_index=oldrow['record_index'],record_index=idmap[(row['type'],row['previous_record_index'])]);assert row==expectedrow
check.append('Every retained placement ledger field preserved except explicit previous-index/current-index link')
original=c.load(D/'p40r/clearance_seed05_01/result.json');assert original['terrain_sha256']==c.sha(D/'p40r/terrain_seed05/regional_geometry.npz')and c.sha(c.BASE)==c.BASE_SHA
check.append('Unchanged exact terrain and original world source allow reuse of fullsource scope')
previous=c.load(D/'p40r/clearance_vegetation_seed05_01/contacts.json');upper_before=[r for r in previous if r.get('proposed_contact_zone')=='upper_geometry_candidate'];upper_remaining=[r for r in upper_before if (r['generated'].split('.forest4.json:')[0],int(r['generated'].split('.forest4.json:')[1]))not in actual]
manifest=c.load(new/'manifest.json');assert all(c.sha(new/n)==r['sha256']for n,r in manifest['files'].items())
r={'schema':'nsjt-p40r-independent-generated-top-filter/1','qualified_manifest_sha256':c.sha(new/'manifest.json'),'terrain_sha256':original['terrain_sha256'],'reference_manifest_sha256':c.sha(old/'manifest.json'),'filter_code_sha256':c.sha('tools/p40r_environment.py'),'status':'Passed bounded top-geometry filter and exact subset preservation','checks':check,'before':4364,'after':retained,'rejected':rejected,'previous_upper_geometry_candidates':len(upper_before),'remaining_previous_upper_geometry_candidates':len(upper_remaining),'newplant_to_source_and_deck_clearance':'No new intersections can be introduced by removal-only exact row subset; reuse previous fullgeometry4734narrow-pair clear result. No terrain changed.','code_review':'Reads accepted original shape geometry, transforms native instance matrices/scales; new output only. Exact input files hash verified. Highest1% local-Z vertices and horizontal-top-edge midpoints,0.03m tolerance are explicit finite screen. Missing terrain at samples not clearance proof; lower body/card-interior/alpha/wind/LOD remain unqualified.','native_readiness':'Blocked; this does not resolve34other upper-bin intersections or regional source-terrain gates','source_modified':False,'game_launched':False};c.save(out/'review.json',r);print(json.dumps(r))
