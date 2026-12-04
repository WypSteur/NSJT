from pathlib import Path
import json,zipfile,sys,hashlib,math
import numpy as np
sys.path.insert(0,'tools')
import p34_fixture
out=Path('reports/p34_qa01');old=Path('D:/NotSoJapanToge_Geodata/p34/fixture02');new=old.parent/'fixture03'
with zipfile.ZipFile(old/'nsjt_p34_terrain.zip') as a,zipfile.ZipFile(new/'nsjt_p34_terrain.zip') as b:
 x={n:a.read(n) for n in a.namelist()};y={n:b.read(n) for n in b.namelist()};assert x.keys()==y.keys()
 changed=[n for n in x if x[n]!=y[n]];assert changed==['levels/not_so_japan_toge/main/MissionGroup/PlayerDropPoints/items.level.json']
 previous=json.loads(x[changed[0]]);current=json.loads(y[changed[0]]);assert {k:v for k,v in previous.items() if k!='position'}=={k:v for k,v in current.items() if k!='position'}
 c=json.loads((new/'contract.json').read_text());distances=[float(np.linalg.norm(np.asarray(current['position'])[:2]-q['world_xyz_m'][:2])) for t in c['terrains'] for q in t['probes']];assert min(distances)>=90
 m=json.loads((new/'manifest.json').read_text());assert m['files']=={n:hashlib.sha256(v).hexdigest() for n,v in y.items()}
 assert m['inputs']==json.loads((old/'manifest.json').read_text())['inputs'];assert m['source_payloads']==json.loads((old/'manifest.json').read_text())['source_payloads']
repeat=p34_fixture.build(out/'repeat_fixture03');assert all((new/n).read_bytes()==(out/'repeat_fixture03'/n).read_bytes() for n in ['manifest.json','contract.json','nsjt_p34_terrain.zip'])
result={'status':'Verified by independent fixture03 delta/repeat checks','changed_member':changed,'only_changed_record_field':'SpawnSphere.position','previous_spawn':previous['position'],'new_spawn':current['position'],'minimum_spawn_to_probe_xy_m':min(distances),'all16_spawn_probe_xy_distances_m':distances,'source_payload_and_input_manifests_unchanged':True,'fresh_three_file_repeat_byte_identical':True,'package_sha256':m['package_sha256'],'package_bytes':m['package_bytes']}
assert m['package_sha256']=='a21106817e6729684eff288b0fb211553fd8b3c8dce8d53731ba1756284d5bfa' and m['package_bytes']==119636
(out/'fixture03_addendum.local.json').write_text(json.dumps(result,indent=2)+'\n');print(json.dumps(result))
