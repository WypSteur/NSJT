from pathlib import Path
import hashlib,json,zipfile,sys
ROOT=Path.cwd(); INSTALL=Path(r'D:\SteamLibrary\steamapps\common\BeamNG.drive')
src=ROOT.parent/'Initial D The Arcade Map Ports/gameproject_akina_day_dry.zip'
out=ROOT/'reports/p24r_terrain'
sha=lambda b:hashlib.sha256(b).hexdigest()
def readproof(path,ranges):
 b=path.read_bytes(); lines=b.decode('utf-8-sig').splitlines()
 return dict(path=str(path),sha256=sha(b),size_bytes=len(b),spans=[dict(start_line=a,end_line=z,text='\n'.join(lines[a-1:z])) for a,z in ranges])
evidence={'schema':'p24r-terrain-readonly-evidence-1','runtime_launched':False,'source_modified':False,'installed_modified':False,'source':{'path':str(src),'sha256':sha(src.read_bytes())}}
with zipfile.ZipFile(src) as z:
 mats='levels/gameproject_akina_day_dry/art/terrain/main.materials.json'; ter='levels/gameproject_akina_day_dry/terrain.ter'; meta='levels/gameproject_akina_day_dry/terrain.terrain.json'
 evidence['terrain_definitions']={'member':mats,'sha256':sha(z.read(mats)),'source_text':z.read(mats).decode(),'objects':json.loads(z.read(mats))}
 sys.path.insert(0,str(ROOT/'tools'))
 from p24_forest_terrain import parse_terrain
 evidence['terrain_binary']={'member':ter,**parse_terrain(z.read(ter))}
 evidence['terrain_metadata']={'member':meta,'sha256':sha(z.read(meta)),'object':json.loads(z.read(meta))}
 evidence['terrain_scene']=[]
 for n in z.namelist():
  if n.endswith('items.level.json'):
   for i,l in enumerate(z.read(n).decode('utf-8-sig').splitlines(),1):
    if l.strip():
     r=json.loads(l)
     if r.get('class')=='TerrainBlock':evidence['terrain_scene'].append({'member':n,'line':i,'object':r})
 evidence['member_existence']={r['diffuseMap']:r['diffuseMap'].lstrip('/') in z.namelist() for r in evidence['terrain_definitions']['objects'].values()}
log=ROOT/'reports/p2/akina/session01/runtime/beamng.log'
evidence['historical_runtime']=readproof(log,[(478,483)])
evidence['historical_runtime']['version_scope']='0.40.4 source-map session; not evidence of 0.40.5 effective material'
spans={
 'lua/ge/server/server.lua':[(199,224)],
 'lua/ge/extensions/editor/terrainEditor.lua':[(674,702),(908,941)],
 'lua/ge/extensions/editor/rallyEditor/drivelineTab.lua':[(630,641)],
 'lua/ge/extensions/core/terrain.lua':[(9,17)],
 'lua/ge/extensions/editor/resourceChecker/resourceUtil.lua':[(964,970)],
 'lua/ge/extensions/editor/terrainMaterialsEditor.lua':[(95,114),(122,132),(344,353)],
 'lua/ge/main.lua':[(9,12),(55,59),(350,358)],
 'lua/common/extensions.lua':[(699,707)],
 'lua/ge/extensions/editor/api/material.lua':[(207,214)]}
evidence['installed_readonly_evidence']=[readproof(INSTALL/p,ranges) for p,ranges in spans.items()]
evidence['conclusion']='Native ASPHALT identity collision proven by original 0.40.4 log. Which definition the TerrainBlock selected, and whether fields merged, remains Unknown. Native reader getMaterial(index) and getter fields can establish effective selected material without editor initialization or mutation.'
(out/'terrain_evidence.json').write_text(json.dumps(evidence,indent=2)+'\n',encoding='utf-8')
print(json.dumps({'file':str(out/'terrain_evidence.json'),'source_hash':evidence['source']['sha256'],'source_diffuse_maps':evidence['member_existence'],'installed_files':len(spans),'terrain':evidence['terrain_binary']},indent=2))
