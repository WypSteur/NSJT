import sys,collections,json
sys.path.insert(0,'tools');import p40r2_scenery as s
D=s.DATA/'p40r2';regions=s.load(D/'scenery_fit01/regions.json');cache=s.SourceCache();rows=[]
for region in regions:
 if not region['critical_generated_faces']:continue
 if region['kind']=='original_scene':
  source=cache.scene[region['consumer']]['record'];declaration=source.get('collisionType','<omitted>');role='explicit_noncolliding_visual_candidate'if declaration=='None'else'explicit_source_collision_candidate'if declaration=='Visible Mesh Final'else'original_collision_default_unverified'
  maximum=None
 else:
  declaration='Forest source node '+str(region['source_node_path']);collision=any(str(x).lower().startswith('colmesh')for x in region['source_node_path']);role='declared_forest_collision_node_candidate'if collision else'forest_render_detail_candidate'
  data=[r for r in s.load(s.PAIRS)if r['source']==region['consumer']and r['generated_face']in set(region['critical_generated_faces'])];maximum=max((r.get('maximum_contact_height_along_original_local_up_m',0.)for r in data),default=0.)
 rows.append({'region':region['id'],'consumer':region['consumer'],'kind':region['kind'],'source_node_path':region['source_node_path'],'source_collision_declaration':declaration,'priority_class':role,'physical_ground_or_root_semantics':'Unknown untilsourcequalified; no auto-waiver','maximum_witness_local_up_height_m':maximum,'critical_generated_faces':len(region['critical_generated_faces']),'source_facets':len(region['critical_source_facets'])})
cache.close();out=D/'scenery_region_priority02';out.mkdir();s.save(out/'regions.json',rows);r={'schema':'nsjt-p40r2-source-contact-region-priority/1','original_pair_report_sha256':s.sha(s.PAIRS),'connected_regions':len(regions),'critical_regions':len(rows),'critical_consumers':len({r['consumer']for r in rows}),'priority_counts':dict(collections.Counter(r['priority_class']for r in rows)),'status':'Evidence-priority only; no contact acceptance, source changes or collider exclusions'};s.save(out/'result.json',r);print(json.dumps(r))
