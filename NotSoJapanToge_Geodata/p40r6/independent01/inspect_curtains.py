import json,pathlib,collections
p=pathlib.Path(r'D:\NotSoJapanToge_Geodata\p40r6\joint05_curtain_review03\components.json')
r=json.loads(p.read_text()); print(type(r),len(r));print(r[0].keys());
for c in r:
 ex=[q for q in c['section_checks']if q.get('finite_section_extremum_endpoint')];print(c['component'],c['pairs'],'rows',len(c['section_checks']),'exceptions',len(ex));
 for q in ex: print({k:q.get(k)for k in('source_facet','contact_parameter','point','buried_extent_m','exposed_extent_m','finite_shell_boundary_endpoint','boundary_distance_m')})
