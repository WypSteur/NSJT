"""Prepare/verify the two P2.5 native gates. This Python module NEVER launches.

Only a separately approved human-operated PowerShell wrapper may stage/start.
"""
import argparse
import json
from pathlib import Path
import re
import sys
import zipfile
from p21_probe import dump,sha
from p21_runtime import load,assert_plain,fingerprints,check_retention,read_runtime_log
from p21_0405_runtime import VERSION,EXE_SHA256,validate_discovery,check_engine_records
from p21b_runtime import assert_protected,prior_bootstrap
from p2_runtime import protected_snapshot
from p24_controller import lua_value
from p24r_selector_runtime import source_check,classify_mission_load
from p25_build import ROOT,BASE,read,verify_tree
from p25_release import validate_manifest,verify_qa

PREP=ROOT/'reports/p25_preparation02'
EVIDENCE=ROOT/'reports/p25_runtime02'
PLAN=EVIDENCE/'plan.local.json'
BUILD=ROOT/'build/p25_combined/release03'
LOGGER=ROOT/'tools/nsjtP25Diagnostic2.lua'
EXE=Path(r'D:\SteamLibrary\steamapps\common\BeamNG.drive\Bin64\BeamNG.drive.x64.exe')
PHASES=('Bootstrap','Candidate')


def target_profile():return Path.home()/'BeamNG_P25/combined01'


def diagnostic_contracts():
    from p25_scene import records_from_files
    files={r['path']:(BUILD/'engineering_tree'/r['path']).read_bytes() for r in read(BUILD/'manifest.json')['files'] if r['path'].endswith('items.level.json')}
    rows=records_from_files(files);byname={r['name']:r for r in rows}
    akagi=read(BUILD/'manifests/akagi_scene.json')
    witness=read(BUILD/'manifests/native_default_witness.json')
    terrain_materials={}
    for p in (BUILD/'engineering_tree'/BASE/'art/terrain').glob('*.materials.json'):
        terrain_materials.update(read(p))
    terrains={r['name']:{'file':r['terrainFile']} for r in rows if r['class']=='TerrainBlock'}
    from p24_forest_terrain import parse_terrain
    for name,contract in terrains.items():
        material_name=parse_terrain((BUILD/'engineering_tree'/contract['file'].lstrip('/')).read_bytes())['material_names'][0]
        matches=[v for v in terrain_materials.values() if v['internalName']==material_name]
        if len(matches)!=1:raise ValueError('Native terrain contract requires unique internalName')
        contract.update(material=matches[0]['name'],internalName=material_name,diffuseMap=matches[0]['diffuseMap'])
    forest=read(BUILD/'engineering_tree'/BASE/'art/forest/managedItemData.json')
    native_mats=read(BUILD/'manifests/material_identities.json')['definitions']
    explicit=next(r['generated'] for r in akagi['objects'] if r['active_record'] and r['class']=='TSStatic' and not r['proposed_omitted_origin_translation'] and 'position' in r['generated'])
    positions={'p25_omitted_position_witness':[0,0,0],witness['counterpart']:witness['expected_counterpart_position'],explicit['name']:explicit['position']}
    spawns={'akina_parking':'p24_akina_27288423006793eedb93',
            'akagi_default':akagi['source_name_to_generated']['spawn_default'],
            'akagi_himeyuri':akagi['source_name_to_generated']['spawn_himeyuri']}
    return {'terrains':terrains,'forestTypes':{k:v['shapeFile'] for k,v in forest.items()},
        'materialNames':sorted(native_mats),'sceneNames':[r['name'] for r in rows],
        'positions':positions,'placements':spawns,'allSpawns':[r['name'] for r in rows if r['class']=='SpawnSphere'],
        'toleranceMeters':0.002,'worldController':'Project-owned read-only P25 controller; placement helper is NOT packaged in level'}


def write_logger():
    contract=diagnostic_contracts()
    # APIs are the P24R proven getters, installed spawn.lua's exported
    # safeTeleport, and its own SpawnSphere quaternion convention (lines969–1001).
    text='''-- P2.5 manually invoked diagnostic helper, NOT a production transition system.
-- precheck/capture are read-only. place is an explicit, separately approved
-- near-source-spawn diagnostic placement, max once per whitelisted target.
local M = {}
local expected = %s
local passed, checked, captured, stopped = false, false, false, false
local used = {}
local function fail(message) stopped=true;passed=false;log('E','P25','P25_STOP|'..message);return false end
local function call(obj, method, ...)
  local args={...}
  local ok,value=pcall(function() return obj[method](obj,unpack(args)) end)
  if not ok then return {status='Unknown',error=tostring(value),method=method} end
  if value==nil then return {status='Unknown',method=method} end
  if type(value)=='string' or type(value)=='number' or type(value)=='boolean' then return value end
  return tostring(value)
end
local function position(obj)
  local ok,p=pcall(function() return obj:getPosition() end)
  if not ok or not p then return nil end
  return {p.x,p.y,p.z}
end
local function observe()
  local result={schema='nsjt-p25-native-1',mission=getMissionFilename(),terrains={},forestTypes={},materials={},spawns={},positions={},missingSceneNames={}}
  result.terrainClassCount=#(scenetree.findClassObjects('TerrainBlock') or {})
  result.forestClassCount=#(scenetree.findClassObjects('Forest') or {})
  for name,_ in pairs(expected.terrains) do
    local obj=scenetree.findObject(name)
    local row={found=obj~=nil}
    if obj then
      row.terrainFile=call(obj,'getField','terrainFile',0)
      row.position=position(obj)
      row.squareSize=call(obj,'getSquareSize')
      row.maxHeight=call(obj,'getField','maxHeight',0)
      row.materialCount=call(obj,'getMaterialCount')
      row.materialName=call(obj,'getMaterialName',0)
      local ok,mat=pcall(function() return obj:getMaterial(0) end)
      if ok and mat then row.selected={name=call(mat,'getName'),internalName=call(mat,'getInternalName'),diffuseMap=call(mat,'getDiffuseMap'),groundmodelName=call(mat,'getGroundmodelName'),persistentId=call(mat,'getField','persistentId',0),id=call(mat,'getId')} end
    end
    result.terrains[name]=row
  end
  for name,_ in pairs(expected.positions) do
    local obj=scenetree.findObject(name);result.positions[name]=obj and position(obj) or false
  end
  for name,_ in pairs(expected.forestTypes) do
    local obj=scenetree.findObject(name)
    result.forestTypes[name]=obj and {className=call(obj,'getClassName'),shapeFile=call(obj,'getField','shapeFile',0)} or false
  end
  for _,name in ipairs(expected.materialNames) do
    local obj=scenetree.findObject(name)
    result.materials[name]=obj and {className=call(obj,'getClassName'),mapTo=call(obj,'getField','mapTo',0),groundType=call(obj,'getField','groundType',0),fileName=call(obj,'getFileName'),persistentId=call(obj,'getField','persistentId',0)} or false
  end
  for _,name in ipairs(expected.allSpawns) do
    local obj=scenetree.findObject(name);result.spawns[name]=obj and position(obj) or false
  end
  for _,name in ipairs(expected.sceneNames) do if not scenetree.findObject(name) then result.missingSceneNames[#result.missingSceneNames+1]=name end end
  return result
end
local function precheck()
  if stopped then return fail('stopped session; no retry') end
  if checked then return fail('duplicate precheck; no retry') end
  checked=true
  local r=observe();r.kind='Precheck';log('I','P25','P25_OBSERVATION|'..jsonEncode(r))
  if r.mission~='/levels/not_so_japan_toge/main.level.json' then return fail('unexpected mission') end
  if r.terrainClassCount~=2 or r.forestClassCount~=1 then return fail('terrain/forest owner count') end
  if #r.missingSceneNames~=0 then return fail('missing source scene objects') end
  for name,e in pairs(expected.terrains) do
    local t=r.terrains[name]
    if not t.found or t.terrainFile~=e.file or t.materialCount~=1 or t.materialName~=e.internalName or not t.selected then return fail('terrain attachment '..name) end
    if t.selected.name~=e.material or t.selected.internalName~=e.internalName or t.selected.diffuseMap~=e.diffuseMap or t.selected.groundmodelName~='ASPHALT' then return fail('terrain material '..name) end
  end
  for name,e in pairs(expected.positions) do
    local p=r.positions[name]
    if not p then return fail('native position getter '..name) end
    for i=1,3 do
      if name=='p25_omitted_position_witness' and p[i]~=0 then return fail('native omitted-position default is not exact origin') end
      if math.abs(p[i]-e[i])>expected.toleranceMeters then return fail('native transform assertion '..name) end
    end
  end
  for name,e in pairs(expected.forestTypes) do
    local f=r.forestTypes[name]
    if not f or f.shapeFile~=e then return fail('forest type '..name) end
  end
  for _,name in ipairs(expected.materialNames) do if not r.materials[name] then return fail('material registration '..name) end end
  for _,name in ipairs(expected.allSpawns) do if not r.spawns[name] then return fail('missing spawn '..name) end end
  passed=true;log('I','P25','P25_PRECHECK_PASSED - human inspection may begin')
end
local function place(key)
  if stopped or not passed or captured then return fail('placement outside reviewed diagnostic gate') end
  if getMissionFilename()~='/levels/not_so_japan_toge/main.level.json' then return fail('mission changed before placement') end
  local name=expected.placements[key]
  if not name or used[key] then return fail('unapproved or consumed placement target') end
  used[key]=true
  local obj=scenetree.findObject(name);local veh=be:getPlayerVehicle(0)
  if not obj or not veh or obj:getClassName()~='SpawnSphere' then return fail('missing target/vehicle') end
  log('I','P25','P25_PLACEMENT_REQUEST|'..jsonEncode({key=key,target=name,position=position(obj),before=position(veh)}))
  -- Same SpawnSphere orientation convention as installed spawn.lua options.rot.
  -- No added height, traffic removal, global terrain helper, mission change or loop.
  local ok,err=pcall(function() spawn.safeTeleport(veh,obj:getPosition(),quat(obj:getRotation())*quat(0,0,1,0),true,nil,false,false,true,0,false) end)
  if not ok then return fail('safe placement error '..tostring(err)) end
  log('I','P25','P25_PLACEMENT_REQUEST_COMPLETE - wait for settling; stop on unexpected contact')
end
local function capture()
  if stopped or not passed or captured then return fail('capture outside passed gate or duplicate') end
  if getMissionFilename()~='/levels/not_so_japan_toge/main.level.json' then return fail('mission changed before capture') end
  captured=true
  local r=observe();r.kind='Final';r.diagnosticPlacements=used
  local veh=be:getPlayerVehicle(0)
  if veh then r.vehicle={position=position(veh),jbeam=call(veh,'getJBeamFilename'),partConfig=call(veh,'getField','partConfig',0)} end
  log('I','P25','P25_OBSERVATION|'..jsonEncode(r))
  log('I','P25','P25_CAPTURE_COMPLETE - you may quit normally')
end
M.precheck=precheck;M.place=place;M.capture=capture
return M
''' % lua_value(contract)
    payload=text.encode('utf-8')
    if LOGGER.exists() and LOGGER.read_bytes()!=payload:raise ValueError('Preserve differing diagnostic helper')
    if not LOGGER.exists():LOGGER.write_bytes(payload)
    diagnostic_path=PREP/'diagnostic_contracts.local.json'
    if diagnostic_path.exists() and read(diagnostic_path)!=contract:raise ValueError('Preserve differing diagnostic contracts')
    if not diagnostic_path.exists():dump(diagnostic_path,contract)


def prepare():
    if EVIDENCE.exists() or target_profile().exists():raise ValueError('Fresh preparation/profile only')
    m=read(BUILD/'manifest.json');validate_manifest(m);verify_tree(BUILD)
    pkg=read(BUILD/'package.local.json');verify_qa(pkg['independent_qa'],BUILD)
    if sha(BUILD/pkg['path'])!=pkg['sha256']:raise ValueError('Pinned generated package changed')
    d=read(PREP/'discovery.local.json');validate_discovery(d)
    assert_protected(read(PREP/'protected_reference.local.json'),protected_snapshot(d),d['global_ini'])
    old=read(ROOT/'reports/p24r_selector_runtime01/plan.local.json')
    sources=old['source_archives'];source_check(sources)
    engine=old['engine_code'];check_engine_records(engine)
    engine+=fingerprints([Path(d['installs'][0]['install_root'])/'lua/ge/spawn.lua'])
    retention={r['path']:r for r in old['retention']}
    for p in ['completed_profile_retention.local.json','completed_sessions_retention.local.json']:
        for r in read(ROOT/'reports/p24r_akina_runtime_review'/p):retention[r['path']]=r
    for r in fingerprints([p for p in (BUILD.parent.parent/'p24r_akina/release03').rglob('*') if p.is_file()]):retention[r['path']]=r
    retention=list(retention.values());check_retention(retention)
    dump(PREP/'sources_before.local.json',sources);dump(PREP/'engine_before.local.json',engine);dump(PREP/'retention_before.local.json',retention)
    write_logger()
    paths=list((ROOT/'tools').glob('p25*'))+[LOGGER,ROOT/'tools/p2_discover_runtime.ps1',ROOT/'tools/p2_runtime.py']
    paths+=list((ROOT/'tests').glob('test_p25*'))+[BUILD/'manifest.json',BUILD/'registry.json',Path(pkg['independent_qa']),Path(pkg['repeat_evidence'])]
    paths += [ROOT/'tools'/name for name in ('p21_runtime.py','p21_0405_runtime.py','p21b_runtime.py','p24r_selector_runtime.py','p24_controller.py','p25_release.py')]
    toolchain=fingerprints(sorted(set(p.resolve() for p in paths)))
    dump(PREP/'toolchain_before.local.json',toolchain)
    preparation_records=fingerprints([PREP/name for name in ('discovery.local.json','protected_reference.local.json','sources_before.local.json',
        'engine_before.local.json','retention_before.local.json','diagnostic_contracts.local.json','toolchain_before.local.json')])
    root=target_profile();current=root/'current'
    p={'schema':'nsjt-p25-runtime-1','status':'Prepared; no staging/start authorization',
        'version':VERSION,'executable':str(EXE),'executable_sha256':EXE_SHA256,'cwd':str(EXE.parent),
        'profile':str(root),'effective_userpath':str(current),'argv':['-userpath',str(root),'-nosteam','-notelemetry','-nosubmitcrashreport','-nocmdlistener'],
        'python_executable':sys.executable,'package':{'path':str(BUILD/pkg['path']),'sha256':pkg['sha256'],'size_bytes':pkg['size_bytes'],'destination':str(current/'mods/not_so_japan_toge.zip')},
        'manifest':{'path':str(BUILD/'manifest.json'),'sha256':sha(BUILD/'manifest.json')},
        'logger':{'path':str(LOGGER),'sha256':sha(LOGGER),'destination':str(current/'lua/ge/extensions/nsjtP25Diagnostic2.lua')},
        'preparation_protected_snapshot':str(PREP/'protected_reference.local.json'),'preparation_protected_sha256':sha(PREP/'protected_reference.local.json'),
        'allowed_identical_byte_ini':d['global_ini'],'source_archives':sources,'engine_code':engine,'retention':retention,
        'toolchain':toolchain,'preparation_records':preparation_records,
        'authorization':{k:False for k in PHASES},'launch_budget':{k:0 for k in PHASES},
        'sessions':{k:str(EVIDENCE/('session_'+k.lower()+'01')) for k in PHASES},
        'reviews':{'Bootstrap':{'verified':False,'log_sha256':None,'protected_snapshot':None}},
        'approval_record':None,'approval_record_sha256':None,'original_zip_runtime_dependency':False,
        'diagnostic_placement_scope':['akina_parking','akagi_default','akagi_himeyuri']}
    dump(PLAN,p)
    print(json.dumps({'plan':str(PLAN),'package_sha256':pkg['sha256'],'retained_files':len(retention),'approved':False,'staged_or_launched':False}))


def preflight(plan_path,phase):
    if Path(plan_path).resolve()!=PLAN.resolve() or phase not in PHASES:raise ValueError('Unexpected native gate')
    p=load(plan_path);root=target_profile();current=root/'current'
    if p['schema']!='nsjt-p25-runtime-1' or p['profile']!=str(root) or p['effective_userpath']!=str(current):raise ValueError('Fresh P25 profile only')
    if p['version']!=VERSION or p['executable']!=str(EXE) or p['cwd']!=str(EXE.parent) or p['executable_sha256']!=EXE_SHA256:raise ValueError('Executable context mismatch')
    if p['argv']!=['-userpath',str(root),'-nosteam','-notelemetry','-nosubmitcrashreport','-nocmdlistener']:raise ValueError('Unexpected arguments')
    if p['sessions']!={k:str(EVIDENCE/('session_'+k.lower()+'01')) for k in PHASES}:raise ValueError('Unexpected evidence location')
    if p['package']['path']!=str(BUILD/'not_so_japan_toge.zip') or p['package']['destination']!=str(current/'mods/not_so_japan_toge.zip'):raise ValueError('Unexpected package staging path')
    if p['logger']['path']!=str(LOGGER) or p['logger']['destination']!=str(current/'lua/ge/extensions/nsjtP25Diagnostic2.lua'):raise ValueError('Unexpected diagnostic staging path')
    if p['manifest']['path']!=str(BUILD/'manifest.json') or sha(BUILD/'manifest.json')!=p['manifest']['sha256']:raise ValueError('Manifest pin mismatch')
    if p['preparation_protected_snapshot']!=str(PREP/'protected_reference.local.json') or sha(PREP/'protected_reference.local.json')!=p['preparation_protected_sha256']:raise ValueError('Reviewed baseline mismatch')
    if p['allowed_identical_byte_ini']!=read(PREP/'discovery.local.json')['global_ini']:raise ValueError('Protected exception mismatch')
    if p['python_executable']!=sys.executable or Path(p['sessions'][phase]).exists():raise ValueError('Unexpected interpreter or consumed start')
    for key in ('authorization','launch_budget'):
        if set(p[key])!=set(PHASES):raise ValueError('Unexpected start set')
    if any(type(v) is not bool for v in p['authorization'].values()) or any(type(v) is not int or v not in (0,1) for v in p['launch_budget'].values()):raise ValueError('Invalid approval/budget record')
    if p.get('original_zip_runtime_dependency') is not False or p.get('diagnostic_placement_scope')!=['akina_parking','akagi_default','akagi_himeyuri']:
        raise ValueError('Unreviewed runtime dependency/placement scope')
    verify_preparation_scope(p)
    if p['authorization'][phase]:
        approval=Path(p.get('approval_record') or '')
        if not approval.is_file() or sha(approval)!=p.get('approval_record_sha256'):raise ValueError('New explicit approval record required')
        value=load(approval)
        if value.get('schema')!='nsjt-p25-approval-1' or value.get('approved') is not True or value.get('phases')!=list(PHASES) or value.get('profile')!=p['profile'] or value.get('package_sha256')!=p['package']['sha256'] or value.get('diagnostic_sha256')!=p['logger']['sha256']:
            raise ValueError('Approval is not for this exact two-gate P25 scope')
        if p['launch_budget'][phase]!=1:raise ValueError('No one-start authorization budget')
    for path in [root,current,EXE,Path(p['package']['path']),LOGGER,Path(p['logger']['destination'])]:assert_plain(path)
    validate_manifest(read(BUILD/'manifest.json'))
    if sha(EXE)!=EXE_SHA256 or sha(p['package']['path'])!=p['package']['sha256'] or sha(LOGGER)!=p['logger']['sha256']:raise ValueError('Pinned executable/package/helper changed')
    check_retention(p['toolchain']);check_retention(p['retention']);check_engine_records(p['engine_code']);source_check(p['source_archives'])
    reference=load(p['preparation_protected_snapshot'])
    if phase=='Bootstrap':
        if root.exists():raise ValueError('Bootstrap root already exists; no reuse')
    else:
        prior_bootstrap(p);reference=load(p['reviews']['Bootstrap']['protected_snapshot'])
        mods=current/'mods';assert_plain(mods)
        if not mods.is_dir() or {x.name for x in mods.iterdir()}!={'db.json'} or load(mods/'db.json')['mods']:raise ValueError('Bootstrap mods are not empty')
        if (current/'levels').exists() or (current/'lua').exists():raise ValueError('Unexpected loose override/helper')
    assert_protected(reference,protected_snapshot(load(PREP/'discovery.local.json')),p['allowed_identical_byte_ini'])
    return {'status':'Read-only preflight passed','phase':phase,'authorized':p['authorization'][phase],'launch_budget':p['launch_budget'][phase],'staged_or_launched':False}


def verify_preparation_scope(p):
    names=('discovery.local.json','protected_reference.local.json','sources_before.local.json',
           'engine_before.local.json','retention_before.local.json','diagnostic_contracts.local.json','toolchain_before.local.json')
    rows=p.get('preparation_records',[])
    if len(rows)!=len(names) or {r['path'] for r in rows}!={str(PREP/n) for n in names}:raise ValueError('Exact frozen preparation references required')
    check_retention(rows)
    for key,file in [('source_archives','sources_before.local.json'),('engine_code','engine_before.local.json'),
                     ('retention','retention_before.local.json'),('toolchain','toolchain_before.local.json')]:
        if p.get(key)!=load(PREP/file):raise ValueError('Integrity scope differs from frozen preparation: '+key)
    if len(p['source_archives'])!=13:raise ValueError('All thirteen immutable source archive pins required')
    required=[ROOT/'tools'/name for name in ('p25_runtime.py','p25_native.ps1','nsjtP25Diagnostic2.lua','p2_discover_runtime.ps1','p2_runtime.py')]
    if not {str(x) for x in required}<={r['path'] for r in p['toolchain']}:raise ValueError('Incomplete required native toolchain')


def collect(plan_path,phase):
    p=load(plan_path);session=Path(p['sessions'][phase]);failures=[]
    verify_preparation_scope(p)
    source_check(p['source_archives']);check_retention(p['retention']);check_engine_records(p['engine_code']);check_retention(p['toolchain'])
    assert_protected(load(session/'protected_before.local.json'),load(session/'protected_after.local.json'),p['allowed_identical_byte_ini'])
    text=read_runtime_log(session/'runtime/beamng.log')
    expected='Virtual Filesystem: user path: '+p['effective_userpath']+'\\ (Command line'
    if expected not in text or 'build 302427' not in text or 'd3d12 render initialized' not in text:failures.append('Isolation/build/renderer mismatch')
    observations=[]
    for line in text.splitlines():
        if 'P25_OBSERVATION|' in line:observations.append(json.loads(line.split('P25_OBSERVATION|',1)[1]))
    if phase=='Bootstrap':
        if 'Level loading:' in text or 'Level loaded:' in text:failures.append('Bootstrap loaded a level')
    else:
        failures+=classify_mission_load(text)['mission_failures']
        if 'P25_PRECHECK_PASSED' not in text or 'P25_CAPTURE_COMPLETE' not in text or 'P25_STOP|' in text:failures.append('Required P25 assertions/captures incomplete or failed')
        if [r['kind'] for r in observations]!=['Precheck','Final']:failures.append('Expected exactly one precheck/final observation')
        mods=Path(p['effective_userpath'])/'mods'
        if {x.name for x in mods.iterdir()}!={'db.json','not_so_japan_toge.zip'} or sha(mods/'not_so_japan_toge.zip')!=p['package']['sha256']:failures.append('Active mod set/package mismatch')
        if sha(p['package']['path'])!=p['package']['sha256'] or sha(p['logger']['path'])!=p['logger']['sha256'] or sha(p['logger']['destination'])!=p['logger']['sha256']:
            failures.append('Generated source/staged diagnostic/package integrity mismatch')
        if re.search(r'NoMesh|unable to load shape|failed.*(?:COLLADA|XML)',text,re.I):failures.append('Native mesh import/NoMesh failure; inspect preserved log')
    dump(session/'observations.local.json',observations)
    dump(session/'integrity_closure.local.json',{'test_failures':failures,'source_archives_verified':len(p['source_archives']),
         'retained_files_verified':len(p['retention']),'protected_bytes_verified':True,
         'human_rendering_driving_acceptance':'Unknown until human observations reviewed',
         'native_numerical_physical_equivalence':'Unknown'})
    return {'phase':phase,'test_failures':failures,'observations':len(observations)}


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__);parser.add_argument('command',choices=['prepare','preflight','collect']);parser.add_argument('plan',nargs='?',default=str(PLAN));parser.add_argument('phase',nargs='?',choices=PHASES,default='Bootstrap');a=parser.parse_args()
    if a.command=='prepare':prepare()
    else:print(json.dumps(preflight(a.plan,a.phase) if a.command=='preflight' else collect(a.plan,a.phase)))
