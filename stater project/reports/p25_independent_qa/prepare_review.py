"""Freeze independent P25 QA baseline and retained bounds; writes own folder only."""
import collections
import hashlib
import json
from pathlib import Path
import zipfile

ROOT=Path(__file__).resolve().parents[2]
OUT=Path(__file__).parent
ACCEPTED=ROOT/'build/p24r_akina/release03'
PREP=ROOT/'build/p22/preparation02/pair'
INSTALL=Path(r'D:\SteamLibrary\steamapps\common\BeamNG.drive')
def sha(path):
    with Path(path).open('rb') as stream:return hashlib.file_digest(stream,'sha256').hexdigest()
def load(path):return json.loads(Path(path).read_text(encoding='utf-8-sig'))

destination=OUT/'baseline.local.json'
if destination.exists():raise SystemExit('Existing QA baseline retained; no overwrite')
pair=load(PREP/'manifest.json');catalog=load(ROOT/'reports/p1/pilot_geometry_catalog.json')
akina=next(x for x in pair['stages'] if x['pilot']=='akina');akagi=next(x for x in pair['stages'] if x['pilot']=='akagi')
assert (akagi['stats']['scene_records'],akagi['stats']['scene_classes']['TSStatic'],akagi['stats']['dae_members'],akagi['stats']['forest_placements'])==(1401,1354,611,25313)
assert pair['counts']['scene_records']==2448 and pair['counts']['forest_placements']==69337
assert akina['stats']['scene_classes']['TSStatic']+akagi['stats']['scene_classes']['TSStatic']==2362
source=ROOT.parent/'Initial D The Arcade Map Ports/gameproject_akagi.zip'
omitted=collections.Counter();omitted_refs=[];terrain=[]
with zipfile.ZipFile(source) as archive:
    for member in archive.namelist():
        if not member.endswith('items.level.json'):continue
        for line_number,line in enumerate(archive.read(member).decode('utf-8-sig').splitlines(),1):
            if not line.strip():continue
            record=json.loads(line)
            if 'position' not in record:
                omitted[record['class']]+=1
                omitted_refs.append({'source':member+':'+str(line_number),'class':record['class'],'collisionType':record.get('collisionType'),'isRenderEnabled':record.get('isRenderEnabled')})
            if record['class']=='TerrainBlock':terrain.append(record)
assert omitted['TSStatic']==571
result={
 'status':'Independent static QA baseline; no P25 candidate or runtime acceptance yet',
 'accepted_akina_release':str(ACCEPTED),
 'accepted_package_sha256':sha(ACCEPTED/'not_so_japan_toge.zip'),
 'accepted_registry_sha256':sha(ACCEPTED/'registry.json'),
 'accepted_runtime_payloads':[{'path':p.relative_to(ACCEPTED/'runtime_tree').as_posix(),'sha256':sha(p)} for p in sorted((ACCEPTED/'runtime_tree').rglob('*')) if p.is_file()],
 'retained_pair_manifest_sha256':sha(PREP/'manifest.json'),
 'source_akagi_sha256':sha(source),
 'source_counts':{'akina':akina['stats'],'akagi':akagi['stats'],'combined_scene_source_records':2448,'combined_TSStatic_source_records':2362,'combined_source_DAE_members':1355,'combined_forest_placements':69337,'combined_forest_types':35},
 'omitted_akagi_position_by_class':dict(omitted),'omitted_position_references':omitted_refs,
 'akagi_source_terrain_records':terrain,
 'retained_catalog_bounds':{stage['stage_id']:stage['bounds'] for stage in catalog['stages']},
 'proposed_technical_placement':{'akina':{'translation':[0,0,0],'yaw_degrees':0,'scale':1},'akagi':{'translation':[4760.9279,0,0],'yaw_degrees':0,'scale':1}},
 'conditional_translated_bounds':{stage['pilot']:stage['transformed_geometry_bounds'] for stage in pair['stages']},
 'bounds_limitations':'Retained P1/P22 geometry bounds assume omitted source position=0/rotation=I/scale1; not installed default semantics or proof of native culling/contact. Technical placement only, no artistic approval.',
 'installed_evidence':[{'path':str(INSTALL/member),'sha256':sha(INSTALL/member),'relevant_lines':lines} for member,lines in [('lua/ge/extensions/core/terrain.lua','9-18,21-39'),('lua/ge/extensions/core/forest.lua','9-18'),('lua/ge/extensions/editor/terrainEditor.lua','1046-1133')]],
 'proposed_native_default_gate':{'witness':'Clearly labelled generated TSStatic source-equivalent instance retaining source position omission; preferably originally collisionNone; no source changes','read_only_assertions':['witness native getPosition=[0,0,0]','translated original counterpart native getPosition=[4760.9279,0,0] with documented float32 display tolerance','representative explicitly positioned source object native position=source+translation'],'acceptance':'Must execute before driving acceptance; fail and stop on mismatch. Does not verify all instances/contact.'},
 'qa_plan':[
  'Each2448 original scene source ID receives generated object or explicit ownership/provenance disposition; no silent source loss.',
  'Every2362 source TSStatic retains canonical shape, native collision field omission/value, relative transform, material slots and scale.',
  'Compare all69337 forest placement records by source member/line and deterministic type mapping; no placement deduplication.',
  'Registry existing IDs/output paths/runtime names/semantics/dependencies stay stable; new source_aliases may append only for proven equivalent resources.',
  'Accepted Akina runtime resources remain byte-identical except reviewed generated scene ownership, combined controller, forest bridge and UI metadata changes with exact manifests.',
  'One mission, project-owned environment/controller and Forest manager; additional terrain ownership/material lookup must be explicit and supported.',
  'Full dependency closure, no source-ZIP runtime dependency, duplicate-name/UUID/reference checks, source integrity and deterministic repeated builds.',
  'Static source preservation, default-semantics hypotheses, runtime registration, effective binding, visual/contact and exact physics acceptance remain separate.'
 ],
 'limitations':['No game launch/staging/profile or source edits.','No source-default native verification or final layout acceptance yet.','Current installed multi-Terrain editor enumeration does not establish spatially correct core_terrain helper selection or collision behavior.']
}
destination.write_text(json.dumps(result,indent=2,ensure_ascii=False)+'\n',encoding='utf-8')
print(json.dumps({'baseline':str(destination),'akagi_position_omissions':dict(omitted),'source_counts':{k:v for k,v in result['source_counts'].items() if k not in ['akina','akagi']},'accepted_runtime_files':len(result['accepted_runtime_payloads'])},indent=2))
