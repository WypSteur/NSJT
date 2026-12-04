from pathlib import Path
import sys,io,hashlib,numpy as np,json
sys.path.insert(0,str(Path.cwd()/'tools'))
import p40r2_coverage as c
base=Path(r'D:\NotSoJapanToge_Geodata\p40r2\coverage01');out=base.with_name('coverage_repeat01');out.mkdir(exist_ok=False);sink=out/'unmaterialized';files={};oldwrite=Path.write_bytes;oldsave=np.savez_compressed
class Sink:
 def add(self,path,data):
  relative=Path(path).relative_to(sink);expected=base/relative;actual=hashlib.sha256(data).hexdigest();files[str(relative)]={'bytes':len(data),'sha256':actual,'matches':expected.exists()and actual==c.sha(expected)}
s=Sink()
def write(path,data):
 if path.is_relative_to(sink):s.add(path,data);return len(data)
 return oldwrite(path,data)
def save(path,*args,**kwargs):
 if Path(path).is_relative_to(sink):
  memory=io.BytesIO();oldsave(memory,*args,**kwargs);s.add(path,memory.getvalue())
 else:oldsave(path,*args,**kwargs)
Path.write_bytes=write;np.savez_compressed=save
try:r=c.generate(base.parent.parent/'p40r/terrain_seed05',base.parent.parent/'p40r/visibility_successor05',base.parent.parent/'p40/context01/context.json',sink,base.parent.parent/'p40r/seed05_code_receipt_during_build.json')
finally:Path.write_bytes=oldwrite;np.savez_compressed=oldsave
expected={p.name for p in base.iterdir()if p.is_file()};report={'schema':'nsjt-p40r2-boundedcoverage-repeat/1','files':files,'all_match':set(files)==expected and all(v['matches']for v in files.values()),'numerical_generation_executed':True,'duplicate_geometry_tree_written':False,'code_sha256':c.sha(c.__file__),'actual_reference':str(base)}
(out/'receipt.json').write_bytes(c.jb(report));print(json.dumps(report))
