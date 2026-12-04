"""One read-only world controller with two explicit immutable source contexts."""
import hashlib
import json
import re
import zipfile
from p24_controller import lua_value, DISABLED


def compile_controller(akina_scene, akagi_scene, material_contexts, source_archive):
    with zipfile.ZipFile(source_archive) as z:
        base='levels/gameproject_akagi/'
        payload=z.read(base+'mainlevel.lua')
        text=payload.decode('utf-8-sig')
        source_contract={'source_member':base+'mainlevel.lua',
            'sha256':hashlib.sha256(payload).hexdigest(),'original_executed':False,
            'functions':re.findall(r'local function (\w+)\(',text),
            'exports':re.findall(r'^M\.(\w+)\s*=\s*(\w+)',text,re.M),
            'wet_material_records':json.loads(z.read(base+'main.wetmat_data.json')),
            'emission_metadata_member_present':base+'main.emission_data.json' in z.namelist(),
            'emission_records':json.loads(z.read(base+'main.emission_data.json')) if base+'main.emission_data.json' in z.namelist() else None}
    contexts={stage:{'scene':scene['source_name_to_generated'],
                     'materials':material_contexts[stage]}
              for stage,scene in [('akina',akina_scene),('akagi',akagi_scene)]}
    lua='''-- Project-owned single-world dry-freeroam controller; no CK execution.
local M = {}
local contexts = %s
local function onClientStartMission()
  local report = {mission=getMissionFilename(), stages={}}
  for stage, context in pairs(contexts) do
    local r = {scene={}, materials={}}
    for source, target in pairs(context.scene) do
      local obj = scenetree.findObject(target)
      r.scene[source] = {target=target, present=obj ~= nil}
    end
    for source, target in pairs(context.materials) do
      local obj = scenetree.findObject(target)
      r.materials[source] = {target=target, present=obj ~= nil}
    end
    report.stages[stage] = r
  end
  log('I', 'nsjtP25World', 'P25_WORLD_CONTEXT|' .. jsonEncode(report))
end
M.onClientStartMission = onClientStartMission
return M
''' % lua_value(contexts)
    return {'files':{'levels/not_so_japan_toge/mainLevel.lua':lua.encode('utf-8')},
        'report':{'schema':'nsjt-p25-world-controller-1','owners':1,
            'contexts':contexts,'akagi_source_contract':source_contract,
            'enabled':['Read-only source-qualified scene/material presence diagnostics'],
            'disabled_optional_behaviors':DISABLED,
            'terrain_helper_calls':False,'source_controllers_executed':False,
            'source_behavior_equivalence':'Unknown; no original CK dynamic behavior is enabled',
            'runtime_verified':False,'blockers':[]}}
