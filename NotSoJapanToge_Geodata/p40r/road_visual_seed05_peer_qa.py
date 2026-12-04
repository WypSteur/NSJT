import sys,numpy as np,xml.etree.ElementTree as ET,json
from pathlib import Path
sys.path.insert(0,'tools');import p40r_clearance as c
D=c.DATA;root=D/'p40r/canonical_overlay_seed05';road=D/'p40/road_visual01';out=D/'p40r/independent_road_visual_seed05_01';out.mkdir();mapping=c.load(root/'resource_mapping.json');old={r['name']:r for r in c.load(road/'scene_patch.json')};rows={r['name']:r for r in c.load(root/'scene_patch.json')};results=[];ns='{http://www.collada.org/2005/11/COLLADASchema}'
for m in mapping:
 if not m['role'].startswith('road_visual/'):continue
 a=old[m['role'].split('/',1)[1]];b=rows[m['scene']];original=ET.fromstring((road/a['shapeName'].lstrip('/')).read_bytes());new=ET.fromstring((root/'overlay'/m['member']).read_bytes());count=0
 # Numeric array text/index topology is independent of material identities.
 for tag in ['float_array','p','vcount','matrix','translate','rotate','scale']:
  x=[(e.attrib,e.text)for e in original.iter(ns+tag)];y=[(e.attrib,e.text)for e in new.iter(ns+tag)]
  assert x==y,(a['name'],tag);count+=len(x)
 for key in ['position','rotationMatrix','scale','collisionType']:
  assert a.get(key)==b.get(key),(a['name'],key,a.get(key),b.get(key))
 results.append({'source':a['name'],'canonical':b['name'],'numeric_and_topology_elements_identical':count})
r={'schema':'nsjt-p40r-independent-road-visual-preservation/1','original_manifest_sha256':c.sha(road/'manifest.json'),'overlay_manifest_sha256':c.sha(root/'manifest.json'),'scene_count':len(results),'numeric_and_topology_elements_identical':sum(r['numeric_and_topology_elements_identical']for r in results),'status':'Passed','checks':results,'scope':'Every source road_visual01 numeric array text, triangle index text, transform and noncollision setting retained. Material identity-only remapping separately checked by actual material binding closure.'};assert len(results)==101;c.save(out/'review.json',r);print(json.dumps({k:v for k,v in r.items()if k!='checks'}))
