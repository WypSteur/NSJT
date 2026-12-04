"""Independent offline analysis of frozen P35I native transform evidence."""
from pathlib import Path
import sys, json, hashlib, collections, math, zipfile
import numpy as np

ROOT=Path(r'C:\Users\WypSteur\Desktop\Not so Japan Toge\beamng-japan-codex-starter')
OUT=Path(__file__).parent
SESSION=Path(r'D:\NotSoJapanToge_RuntimeEvidence\p35i_runtime01\session_integrated01')
RELEASE=Path(r'D:\NotSoJapanToge_Geodata\p35i\release01')
CANDIDATE=Path(r'D:\NotSoJapanToge_Geodata\p33\engineering03\haruna_akagi_3_7500_3301\candidate.json')
sources={'akina':Path(r'D:\Initial D The Arcade Map Ports\gameproject_akina_day_dry.zip'),'akagi':Path(r'D:\Initial D The Arcade Map Ports\gameproject_akagi.zip')}
inputs=[SESSION/'diagnostic_collection/result.json',SESSION/'runtime/beamng.log',RELEASE/'runtime_contract.json',RELEASE/'source_disposition.json',CANDIDATE,*sources.values(), ROOT/'tools/p32_stage.py',ROOT/'tools/p35_world.py',ROOT/'tools/nsjtP35Integrated.lua',ROOT/'tools/p35i_contract.py',ROOT/'tools/p35i_collect.py',ROOT/'tools/nsjtP25Diagnostic2.lua',ROOT/'tools/nsjtP31r406Connector.lua']
def sha(p):return hashlib.file_digest(p.open('rb'),'sha256').hexdigest()
before={str(p):sha(p) for p in inputs}
def load(p):return json.loads(p.read_text(encoding='utf-8-sig'))
native=load(inputs[0]);contract=load(RELEASE/'runtime_contract.json');ledger=load(RELEASE/'source_disposition.json');candidate=load(CANDIDATE)
objects={r['id']:r for r in native['observations'] if r['kind']=='object'}
expected={r['id']:r for r in contract['objects']}
stats=collections.defaultdict(list); rows=[]
for name,c in expected.items():
 a=objects[name];t=a['transform'];cls=c['class']
 if 'position' in c:stats['position_error_m'].append(float(np.max(np.abs(np.array(t['position'])-c['position']))))
 if 'scale' in c:stats['scale_error'].append(float(np.max(np.abs(np.array(t['scale'])-c['scale']))))
 if 'rotationMatrix' not in c:continue
 serialized=np.array(c['rotationMatrix']).reshape(3,3);columns=np.array(t['columns'][:3]);world=columns.T
 chunkerror=float(np.max(np.abs(columns-serialized))); transposeerror=float(np.max(np.abs(columns-serialized.T)))
 rows.append({'id':name,'class':cls,'chunk_error':chunkerror,'expected_world_basis_error':transposeerror,'world_basis_observed':world.tolist(),'serialized':serialized.tolist()})
 stats['chunk_error'].append(chunkerror);stats['expected_world_basis_error'].append(transposeerror)
summary={'native_exit':native['native_exit'],'objects':len(objects),'matrix_objects':len(rows),'classes':dict(collections.Counter(r['class'] for r in rows)),
 'all_match_serialized_chunks_2e5':all(r['chunk_error']<=2e-5 for r in rows),'expected_world_mismatches_2e5':sum(r['expected_world_basis_error']>2e-5 for r in rows),
 'max_errors':{k:max(v) for k,v in stats.items()},'counterexample':rows[0],'source_qualified_stats':{},'junctions':{},'formula':'Native M = reshape(serialized,3,3).T; desired M_new=R_yaw @ M_source; serialized_new=reshape((R_yaw @ reshape(source,3,3).T).T)=reshape(source,3,3) @ R_yaw.T',
 'limits':['Native forest instance bases were not enumerated; forest serialization convention remains unverified by this session.','Screenshot tree identity is unknown. Relative stage road and transformed tree-position discrepancy is consistent with the visible intrusion, not individual tree attribution.','Old P25/P31 helpers do not inspect source-object matrix columns; prior successful yaw0 tests did not establish nonzero-yaw serialization.','A source nonidentity matrix must be preserved in native-column semantics; transposing the previously emitted R @ source is generally incorrect.']}
source_index={}
for stage,p in sources.items():
 with zipfile.ZipFile(p) as z:
  source_index[stage]={n+':'+str(i):json.loads(line) for n in z.namelist() if n.endswith('items.level.json') for i,line in enumerate(z.read(n).splitlines(),1) if line.strip()}
for stage in sources:
 selected=[r for r in ledger if r['stage']==stage and r['class']=='TSStatic' and r['generated_name'] in objects]
 asym=0;idmat=0;source_errors=[];examples=[];native_rigid_errors=[]
 yaw=math.radians(candidate['placements'][stage]['yaw_degrees']);co,si=math.cos(yaw),math.sin(yaw);R=np.array([[co,-si,0],[si,co,0],[0,0,1]])
 for item in selected:
  src=source_index[stage][item['source']];S=np.array(src.get('rotationMatrix',np.eye(3).ravel())).reshape(3,3)
  asymmetric=bool(np.max(np.abs(S-S.T))>2e-5);asym+=asymmetric;idmat+=bool(np.max(np.abs(S-np.eye(3)))<=2e-5)
  old=np.array(expected[item['generated_name']]['rotationMatrix']).reshape(3,3)
  corrected=S@R.T;desired=R@S.T
  actual=np.array(objects[item['generated_name']]['transform']['columns'][:3]).T
  native_rigid_errors.append(float(np.max(np.abs(actual-desired))))
  if not np.allclose(corrected.T,desired,rtol=0,atol=1e-12):raise AssertionError('Algebra failed')
  source_errors.append(float(np.max(np.abs(old-R@S))))
  if asymmetric and len(examples)<3:examples.append({'id':item['generated_name'],'source':item['source'],'source_matrix_chunks':S.tolist(),'corrected_serialized_chunks':corrected.tolist(),'naive_transpose_previous_error':float(np.max(np.abs(old.T-corrected)))})
 summary['source_qualified_stats'][stage]={'active_source_TSStatics':len(selected),'source_identity_matrix_2e5':idmat,'source_asymmetric_matrix_2e5':asym,'old_output_R_times_source_max_error':max(source_errors),'actual_vs_source_preserving_rigid_max_error':max(native_rigid_errors),'actual_vs_source_preserving_rigid_mismatches_2e5':sum(e>2e-5 for e in native_rigid_errors),'source_yaw_degrees':math.degrees(yaw),'examples':examples,'opposite_yaw_displacement_per_1000m_m':2000*abs(math.sin(yaw))}
for end,port in candidate['source_ports'].items():
 s='akina' if end=='start' else 'akagi';c=port['source_consumer'];src=source_index[s][c['scene_member']+':'+str(c['scene_line'])]
 summary['junctions'][end]={'stage':s,'consumer':c,'source_position':src.get('position'),'source_rotationMatrix':src.get('rotationMatrix'),'source_scale':src.get('scale'),'source_matrix_exact_identity':src.get('rotationMatrix')==np.eye(3).ravel().tolist(),'effective_identity_from_P34_TSStatic_witness':src.get('rotationMatrix') is None}
summary['unchanged_inputs']={str(p):sha(p)==before[str(p)] for p in inputs}
if not all(summary['unchanged_inputs'].values()):raise AssertionError('Frozen input drift')
(OUT/'result.json').write_text(json.dumps(summary,indent=2,sort_keys=True)+'\n')
(OUT/'matrix_comparison.json').write_text(json.dumps(rows,indent=2,sort_keys=True)+'\n')
(OUT/'input_hashes.json').write_text(json.dumps(before,indent=2,sort_keys=True)+'\n')
print(json.dumps({k:summary[k] for k in ('objects','matrix_objects','classes','all_match_serialized_chunks_2e5','expected_world_mismatches_2e5','max_errors','source_qualified_stats','junctions')},indent=2))
