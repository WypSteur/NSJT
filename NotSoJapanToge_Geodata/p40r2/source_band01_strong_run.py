import sys,numpy as np,json
sys.path.insert(0,'tools');import p40r2_scenery as s
D=s.DATA;folder=D/'p40r2/source_band01';out=D/'p40r2/source_band01_strong_consumer_review01';out.mkdir();a=np.load(folder/'geometry.npz');source=s.SourceCache()
try:
 after=s.recheck_consumers(a['vertices'],a['triangles'],s.STRONG,source);before=s.load(D/'p40r2/scenery_collision_owner08/actual_collision_recheck.json')['before_all_generated']
 r={'schema':'nsjt-p40r2-rejected-sourceband-strong-consumer-diagnostic/1','geometry_sha256':s.sha(folder/'geometry.npz'),'accepted_source_world_sha256':s.BASE_SHA,'status':'Diagnostic only; rejected harmonicgeometry is not activated','same_original_source_control':str(D/'p40r2/scenery_collision_owner08/same_facet_source_controls.json'),'seed05_reference':str(D/'p40r2/scenery_fit01/result.json'),'after':after,'scope':'Same3source consumers actualall-detail geometry. Not fullsource clearance; sourceband slope/control failure remains decisive. Source unchanged.'};s.save(out/'review.json',r);print(json.dumps(r))
finally:source.close()
