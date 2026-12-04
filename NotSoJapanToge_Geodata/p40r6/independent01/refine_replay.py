import json,pathlib
p=pathlib.Path(r'D:\NotSoJapanToge_Geodata\p40r6\independent01\review_joint05.py');s=p.read_text();s=s.replace("source_policy=[{'consumer'", "other_support=np.concatenate([cache.get(c)['triangles']for c in sorted(set(rr['source_cap_facets'])|set(r['source_consumer']for r in root['source_soil_ownership']))]);source_policy=[{'consumer'")
s=s.replace("polys=shapely.polygons(q[:,:,:2]);", "supporttree=shapely.STRtree(shapely.polygons(other_support[:,:,:2]));polys=shapely.polygons(q[:,:,:2]);")
s=s.replace("if not a['collision_enabled'][j] or abs(normal[j,2])<=1e-12:continue", "if not a['collision_enabled'][j] or j in set(rimids) or abs(normal[j,2])<=1e-12:continue")
s=s.replace("intervals=[r for tri in support if(r:=interval(seg,tri))]", "near=supporttree.query(shapely.LineString(seg[:,:2]),predicate='dwithin',distance=1e-7);intervals=[r for tri in other_support[near]if(r:=interval(seg,tri))]")
s=s.replace("joint05_finite_replay01.json", "joint05_finite_replay02.json")
p.write_text(s)
