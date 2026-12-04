"""Generate the project's conservative single-world freeroam controller.

Only explicit scene/material lookups and diagnostics are enabled. Original CK
Lua is read for provenance and behavior disposition, never copied or executed.
"""
import hashlib
import json
from pathlib import Path
import re
import zipfile

from p24_scene import SOURCE, PILOTS, sha

VERSION = 'p24-world-controller-1'
SOURCE_BASE = 'levels/gameproject_akina_day_dry/'
DISABLED = {
    'weather': 'Weather presets require canonical gradient, precipitation/audio and sky contracts plus native evidence',
    'wet': 'Wet transition requires source-exact scoped roughness/ground restoration and native collision evidence',
    'timeOfDay': 'Dynamic day/night requires scoped lights, emissive instances and both cubemap adapters plus native evidence',
    'emission': 'Delayed CK startup and dynamic instance/material emission behavior is not yet adapted',
    'bigmap': 'Source exported/bigmap visibility substitution requires native interaction evidence',
    'editorTools': 'Source authoring, persistence, generators and global postprocess tools are provenance only',
    'racesAndCheckpoints': 'Info advertises races but packaged checkpoint/race contracts are not established',
}


def lua_value(value):
    """Serialize data only; JSON strings plus explicit Lua UTF-8 preserve names."""
    if value is None:
        return 'nil'
    if isinstance(value, bool):
        return 'true' if value else 'false'
    if isinstance(value, str):
        # JSON string escaping is valid Lua for the source names used here;
        # reject control characters whose JSON escape syntax differs from Lua.
        if any(ord(c) < 32 for c in value):
            raise ValueError('Controller names must not contain control characters')
        return json.dumps(value, ensure_ascii=False)
    if isinstance(value, (float, int)):
        return json.dumps(value, allow_nan=False)
    if isinstance(value, list):
        return '{' + ','.join(lua_value(v) for v in value) + '}'
    if isinstance(value, dict):
        return '{' + ','.join('[' + lua_value(k) + ']=' + lua_value(v) for k, v in sorted(value.items())) + '}'
    raise ValueError('Unsupported controller data type')


def _source_contract(source_archive):
    if sha(source_archive) != PILOTS['akina'][1]:
        raise ValueError('Controller source archive differs from immutable Akina pin')
    with zipfile.ZipFile(source_archive) as archive:
        payload = archive.read(SOURCE_BASE + 'mainlevel.lua')
        text = payload.decode('utf-8-sig').replace('\r\r\n', '\n').replace('\r\n', '\n')
        emissions = json.loads(archive.read(SOURCE_BASE + 'main.emission_data.json'))
        wet = json.loads(archive.read(SOURCE_BASE + 'main.wetmat_data.json'))
        info = json.loads(archive.read(SOURCE_BASE + 'info.json'))
        gameplay = [n for n in archive.namelist() if not n.endswith('/') and
                    any(token in n.lower() for token in ('.race', '.scenario', '.waypoint', '/missions/', 'checkpoint'))]
    functions = []
    for line, source in enumerate(text.splitlines(), 1):
        match = re.match(r'local function (\w+)\(', source)
        if match:
            functions.append({'function': match[1], 'source_line': line})
    exported = re.findall(r'^M\.(\w+)\s*=\s*(\w+)', text, re.M)
    for index, row in enumerate(functions):
        row['source_end_line'] = functions[index + 1]['source_line'] - 1 if index + 1 < len(functions) else len(text.splitlines())
        row['disposition'] = ('project-owned read-only initialization adapter' if row['function'] == 'onClientStartMission'
                              else 'provenance retained; original implementation not executed')
        row['runtime_equivalence'] = 'Unknown'
    return {'controller_member': SOURCE_BASE + 'mainlevel.lua',
            'controller_sha256': hashlib.sha256(payload).hexdigest(),
            'functions': functions, 'exports': [{'callback': a, 'function': b} for a, b in exported],
            'emission_records': emissions, 'wet_material_records': wet,
            'source_info_features': info.get('features'), 'packaged_gameplay_members': gameplay}


def compile_controller(scene_report, material_names, level='not_so_japan_toge', *, source_archive=None):
    """Return deterministic ``{'files': dict[str,bytes], 'report': dict}``.

    Inputs are exact source scene-name and source material-name adapters. Only
    source-scoped generated names are inspected; there is no global scan, JSON
    material reload, material mutation, environment mutation or temp-file cache.
    Missing required names remain explicit blockers in a complete ledger.
    """
    if not re.fullmatch(r'[A-Za-z0-9_]+', level):
        raise ValueError('Unsafe authored level identifier')
    material_names = dict(material_names)
    scene_names = dict(scene_report.get('source_name_to_generated', {}))
    if not all(isinstance(k, str) and isinstance(v, str) and v for k, v in material_names.items()):
        raise ValueError('Material adapters require nonempty string names')
    contract = _source_contract(Path(source_archive or SOURCE))
    blockers = []
    required_scene = ['MissionGroup', 'PlayerDropPoints', 'theLevelInfo', 'theForest', 'theTerrain',
        'sunsky', 'tod', 'Level_objects', 'lights', 'exported', 'bigmap', 'thunder',
        'thndr', 'thndr_rain', 'Rain_Sound', 'Precipitation_1', 'spawn_default', 'spawn_parking']
    for old in required_scene:
        if not scene_names.get(old):
            blockers.append({'code': 'CONTROLLER_SCENE_ADAPTER_MISSING', 'source_name': old})
    scoped_material_rows = []
    for old, roughness, ground in contract['wet_material_records']:
        target = material_names.get(old)
        if not target:
            blockers.append({'code': 'CONTROLLER_WET_MATERIAL_ADAPTER_MISSING', 'source_name': old})
        scoped_material_rows.append({'source_name': old, 'generated_name': target,
            'source_roughnessFactor_layer0': roughness, 'source_groundType_layer0': ground,
            'omitted_or_empty_groundType_not_replaced': True})
    emission_rows = []
    for old, factor, layer in contract['emission_records']:
        target = material_names.get(old)
        if not target:
            blockers.append({'code': 'CONTROLLER_EMISSION_ADAPTER_MISSING', 'source_name': old})
        emission_rows.append({'source_name': old, 'generated_name': target,
            'source_emissiveFactor': factor, 'layer': layer,
            'startup_zero_after_10_seconds': 'not executed; explicit unsupported behavior'})
    optional = [{'operation': name, 'status': 'Blocked / Unknown runtime', 'reason': reason,
                 'automatic_execution': False} for name, reason in DISABLED.items()]
    context = {'schema': VERSION, 'level': level, 'stage': 'akina',
        'source_stage': PILOTS['akina'][0], 'source_archive_sha256': PILOTS['akina'][1],
        'world_translation_m': [0, 0, 0], 'world_yaw_degrees': 0, 'world_scale': 1,
        'scene_names': scene_names, 'material_names': material_names,
        'initial_state': 'source serialized dry environment; no runtime mutations',
        'disabled_operations': DISABLED}
    lua = '''-- Project-owned P2.4 single-world controller. Generated; source CK Lua is never executed.
local M = {}
local context = CONTEXT
local loaded = false

-- This diagnostic reads only explicit authored-world adapters.
local function inspect()
  local result = {level=context.level, stage=context.stage, loaded=loaded,
    runtimeCompatibility="Unknown", mutationsEnabled=false, objects={}, materials={}}
  for sourceName, generatedName in pairs(context.scene_names) do
    local object = scenetree.findObject(generatedName)
    result.objects[sourceName] = {generatedName=generatedName, found=object ~= nil}
  end
  for sourceName, generatedName in pairs(context.material_names) do
    local material = scenetree.findObject(generatedName)
    local row = {generatedName=generatedName, found=material ~= nil}
    if material and material:getClassName() == "Material" then
      row.groundType = material:getField("groundType", 0)
      row.roughnessFactor = material:getField("roughnessFactor", 0)
    end
    result.materials[sourceName] = row
  end
  return result
end

local function onClientStartMission()
  loaded = true
  log("I", "nsjtP24World", jsonEncode(inspect()))
end

local function onClientEndMission()
  loaded = false
end

local function requestOperation(operation)
  return false, context.disabled_operations[operation] or "Unsupported world-controller operation"
end

M.onClientStartMission = onClientStartMission
M.onClientEndMission = onClientEndMission
M.getStatus = inspect
M.requestOperation = requestOperation
return M
'''.replace('CONTEXT', lua_value(context))
    files = {'levels/' + level + '/mainLevel.lua': lua.encode('utf-8')}
    behavior = [
        {'contract': 'initial dry scene/material physics', 'disposition': 'source serialized scene and canonical material fields retained without runtime mutation',
         'status': 'Verified by static preservation tests; native equivalence Unknown'},
        {'contract': 'spawns and AI driving route', 'disposition': 'scene compiler retains both spawns, mapped info metadata and every AI node/width',
         'status': 'Static adapter present; native AI/gameplay behavior Unknown'},
        {'contract': 'source environment settings', 'disposition': 'one Akina source sky/LevelInfo/time/weather/audio owner; project controller does not override serialized values',
         'status': 'Static scene preservation; runtime environment behavior Unknown'},
        {'contract': 'dynamic weather, lighting, wetness, UI, editor persistence and map visibility',
         'disposition': 'explicit disabled-operation contracts and complete source function ledger', 'status': 'Blocked; not equivalent'},
        {'contract': 'advertised races/checkpoints/traffic', 'disposition': 'source feature claim and packaged gameplay search retained; AI record preserved; no checkpoint/race API invented',
         'status': 'Unknown; zero matching packaged gameplay members is not proof of feature absence'},
    ]
    report = {'schema': VERSION, 'status': 'Prepared static read-only freeroam controller',
        'runtime_launched': False, 'runtime_ready': False, 'full_source_behavior_equivalent': False,
        'source_controller_executed': False, 'world_controller_count': 1,
        'context': context, 'source_behavior_contract': contract,
        'behavior_ledger': behavior, 'scoped_wet_materials': scoped_material_rows,
        'scoped_emissions': emission_rows, 'disabled_operations': optional, 'blockers': blockers,
        'complete_acceptance_blockers': [{'code': 'SOURCE_DYNAMIC_BEHAVIOR_NOT_ADAPTED', 'operation': r['operation'],
            'reason': r['reason']} for r in optional],
        'cloneOrigin_research': {'source_reference': 'clouds', 'same_stage_target': None,
            'installed_lua_handling_found': False, 'official_documentation_handling_found': False,
            'native_effect': 'Unknown; do not remove, resolve to a different cloud, or call it inert'},
        'verified_api_evidence': {
            'scenetree.findObject(name)': 'installed lua/ge/extensions/core/forest.lua:14',
            'object:getClassName()': 'installed lua/ge/main.lua:212',
            'material:getField(field, layer)': 'installed lua/ge/extensions/editor/materialEditor.lua:232',
            'jsonEncode(value)': 'installed lua/ge/extensions/mcp/tools/editor.lua:71',
            'log(level, tag, message)': 'installed lua/ge/main.lua:212',
            'onClientStartMission/onClientEndMission callbacks': 'installed lua/ge/main.lua:831,845'},
        'dependency_reachability': [
            {'reference': 'cubemap_ckmorning', 'consumer': 'active source CloudLayer testclouds1 cubemap0',
             'controller_registration_found': False, 'disposition': 'Unknown required scene resource; no inertness assumption'},
            {'reference': 'rastMat / akina_sat.color.png / satview author PNG',
             'consumer': 'source satellite TSStatic under bigmap',
             'source_flags': {'hidden': True, 'isRenderEnabled': False, 'collisionType': 'None'},
             'controller_source_lines': [126, 135, 1055, 1058, 1063],
             'disposition': 'retained disabled in read-only freeroam; source bigmap optional operation blocked, no full equivalence'}],
        'unenabled_api_contracts': {'core_environment.setTimeOfDay': 'installed lua/ge/extensions/core/environment.lua:734,2038; no dynamic behavior enabled',
            'setField/reload/reloadCollision': 'source controller uses them; preserving physics requires scoped semantics and separate native evidence'}}
    return {'files': files, 'report': report}
