import sys,numpy as np,shapely,re
from pathlib import Path
sys.path.insert(0,'tools');import p40r_clearance as c
D=c.DATA;out=D/'p40r/clearance_seed05_strong_examples02';out.mkdir();pairs=c.load(D/'p40r/clearance_seed05_attribution01/pairs.json');candidate=c.load(D/'p33/engineering03/haruna_akagi_3_7500_3301/candidate.json');frames=candidate['frames'];lane=shapely.Polygon([r['cross_section'][0][:2]for r in frames]+[r['cross_section'][-1][:2]for r in frames[::-1]]);context_tri=np.load(D/'p40/context01/boundaries.npz')['source_triangles'];ledger=c.load(D/'p40/context01/source_boundary_ledger.json');offset=0;roads=[]
for row in ledger:
 if any(re.search(r'_road[a-z]?_',Path(n).name,re.I)for n in row['source_names']):roads.append(context_tri[offset:offset+row['triangles']])
 offset+=row['triangles']
road_surface=shapely.union_all(shapely.polygons(np.concatenate(roads)[:,:,:2]));selected=[]
ids=['p24_akina_2ad2b3a425b128266a0d','p24_akina_e4e9712cbb408139ee92','levels/not_so_japan_toge/forest/NSJT_FOREST_TYPE_2a9d1bfc387db6fe73319629e677e92c8cdad2f2e08514e49f9e4771b6145c54.forest4.json:230']
contacts={r['id']:r for r in c.load(D/'p40r/clearance_seed05_01/contacts.json')}
for ident in ids:
 subset=[r for r in pairs if r['source']==ident and r['classification']in ['transverse interior/interior crossing','coplanar positive-area overlap']]
 if not subset:continue
 if ident==ids[1]:row=next(r for r in subset if r['classification']=='coplanar positive-area overlap')
 elif ident==ids[2]:row=max(subset,key=lambda r:r.get('maximum_contact_height_along_original_local_up_m',0)*float(np.max(np.linalg.norm(np.asarray(r['witnesses'])[:,None]-np.asarray(r['witnesses'])[None,:],axis=2))))
 else:row=max(subset,key=lambda r:min(r.get('midpoint_distance_from_triangle_edges_m',[0,0])))
 points=np.asarray(row['witnesses']);center=points.mean(0);source=c.load(D/'p35r/integrated_geometry_qa02/source_scene_geometry.json')['records'];ref=next((x for x in source if x['id']==ident),None);full={**row,'witness_center_xyz':center.tolist(),'distance_to_frozen_connector_lane_xy_m':float(shapely.Point(center[:2]).distance(lane)),'distance_to_actual_original_road_projection_xy_m':float(shapely.Point(center[:2]).distance(road_surface)),'collision_configuration':contacts[ident].get('collision_type'),'source_qualified_provenance':ref,'suggested_smallest_generated_only_action':'Locally trim/fit generatedterrain using actualsourcefacets whilepreservingsource object+collision; verify noopenlandscapegap. Thisisproposal, notperformedfix.'};selected.append(full)
r={'schema':'nsjt-p40r-source-clearance-strong-examples/1','terrain_sha256':c.sha(D/'p40r/terrain_seed05/regional_geometry.npz'),'examples':selected,'interpretation':'Actual significant surface overlap/crossing candidates, not a blanket judgement on1050pairs. Originalroots/sourcebaseembedding and activeLOD remain separate dispositions. No source modifications.'};c.save(out/'review.json',r);print(c.json.dumps(r))

