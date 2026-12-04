-- P2.4R version1: manual one-shot read-only original-source terrain query.
-- REQUIRES renewed approval before this file is copied into any game profile.
-- No editor modules are loaded, no mutation/creation/save API is called.
local M = {}
local captured = false
local tag = 'P24R_REFERENCE'
local expectedMission = '/levels/gameproject_akina_day_dry/main.level.json'
local expectedTerrain = '/levels/gameproject_akina_day_dry/terrain.ter'

local function call(obj, method, ...)
  local args = {...}
  local ok, result = pcall(function() return obj[method](obj, unpack(args)) end)
  if not ok then return {status='Unknown', error=tostring(result), method=method} end
  if result == nil then return {status='Unknown', reason='getter returned nil', method=method} end
  if type(result) == 'string' or type(result) == 'number' or type(result) == 'boolean' then return result end
  return tostring(result)
end
local function materialRecord(obj)
  return {
    id=call(obj,'getId'), name=call(obj,'getName'), className=call(obj,'getClassName'),
    internalName=call(obj,'getInternalName'), fileName=call(obj,'getFileName'),
    persistentId=call(obj,'getField','persistentId',0),
    diffuseMap=call(obj,'getDiffuseMap'), groundmodelName=call(obj,'getGroundmodelName'),
    normalMap=call(obj,'getNormalMap'), detailMap=call(obj,'getDetailMap'), macroMap=call(obj,'getMacroMap'),
    diffuseSize=call(obj,'getDiffuseSize'), detailSize=call(obj,'getDetailSize'),
    detailStrength=call(obj,'getDetailStrength'), detailDistance=call(obj,'getDetailDistance'),
    macroSize=call(obj,'getMacroSize'), macroDistance=call(obj,'getMacroDistance'),
    macroStrength=call(obj,'getMacroStrength'), parallaxScale=call(obj,'getParallaxScale')
  }
end
-- Bounded read-only snippet for root integration into the guarded source logger.
-- Does NOT load the editor, create objects, register tracks, play sounds or write fields.
-- Call only after root's mission/source-terrain guards pass. Not an autorun extension.
local function guardedRead(call)
  local ok, value = pcall(call)
  if ok then return {status='Observed', value=value} end
  return {status='Unknown', reason=tostring(value)}
end

local function keysOnly(metadata)
  local result = {}
  for key, value in pairs(metadata or {}) do
    -- Native reflection metadata can contain userdata; log only scalar provenance.
    local name = type(key) == 'string' and key or nil
    if name then
      local item = {name=name}
      if type(value) == 'table' then
        for _, prop in ipairs({'type', 'groupName', 'elementCount'}) do
          local v = value[prop]
          if type(v) == 'string' or type(v) == 'number' or type(v) == 'boolean' then item[prop]=v end
        end
      end
      result[#result+1] = item
    end
  end
  table.sort(result, function(a,b) return a.name < b.name end)
  return result
end

local function inspectEnvironment()
  local result = {status='Read-only observations, not effective-render proof', clouds={}, airplanes={status='Unknown'}}
  for _, name in ipairs({'clouds1', 'testclouds1', 'CloudLayer_1'}) do
    local row = {sourceName=name}
    local object = scenetree.findObject(name)
    row.found = object ~= nil
    if object then
      row.class = guardedRead(function() return object:getClassName() end)
      if row.class.value == 'CloudLayer' then
        -- Both read interfaces have installed usage; availability remains per-object observed.
        row.staticFields = guardedRead(function() return keysOnly(object:getFields()) end)
        row.editorFields = guardedRead(function() return keysOnly(object:getFieldsForEditor()) end)
        row.dynamicFields = guardedRead(function()
          local names = object:getDynamicFields() or {}
          local copy = {}
          local seen = {}
          for k, v in pairs(names) do
            local n = type(v)=='string' and v or (type(k)=='string' and k or nil)
            if n and not seen[n] then copy[#copy+1]=n;seen[n]=true end
          end
          table.sort(copy)
          return copy
        end)
        row.fields = {}
        for _, field in ipairs({'cubemap0', 'cloneOrigin', 'texture', 'coverage', 'height', 'windSpeed'}) do
          row.fields[field] = guardedRead(function() return object:getField(field, 0) end)
        end
      else
        row.status='Unknown: expected source CloudLayer class mismatch'
      end
    end
    result.clouds[#result.clouds+1] = row
  end
  result.airplanes = guardedRead(function()
    local set = Sim.getSFXTrackSet()
    local count = set:getCount()
    if type(count)~='number' or count<0 or count>20000 or count~=math.floor(count) then
      return {status='Unknown', reason='Track-set count outside bounded enumeration', count=count}
    end
    local matches = {}
    for i=0,count-1 do
      local object = Sim.upcast(set:getObject(i))
      if object and object:getName() == 'event:>Ambient>3D Shared>Airplanes' then
        matches[#matches+1] = {name=object:getName(), class=object:getClassName(),
          id=object:getId(), description=object:getField('description','')}
      end
    end
    return {status=#matches==1 and 'Observed exact registered track' or 'Unknown',
      count=count, exactMatches=matches, provesAudiblePlayback=false, provesEmitterBinding=false}
  end)
  local emitter = scenetree.findObject('SFXEmitter_1')
  result.airplanesEmitter = {found=emitter ~= nil, provesAudiblePlayback=false}
  if emitter then
    result.airplanesEmitter.class = guardedRead(function() return emitter:getClassName() end)
    result.airplanesEmitter.trackField = guardedRead(function() return emitter:getField('track',0) end)
    result.airplanesEmitter.useTrackDescriptionOnly = guardedRead(function() return emitter:getField('useTrackDescriptionOnly',0) end)
  end
  return result
end


local function capture()
  if captured then log('E',tag,'REFUSED duplicate capture'); return end
  captured = true
  local mission = getMissionFilename()
  if mission ~= expectedMission then
    log('E',tag,'REFUSED unexpected mission '..tostring(mission)); return
  end
  local ids = scenetree.findClassObjects('TerrainBlock') or {}
  if #ids ~= 1 then log('E',tag,'REFUSED expected exactly one TerrainBlock'); return end
  local terrain = scenetree.findObject(ids[1])
  if not terrain then log('E',tag,'REFUSED missing TerrainBlock object'); return end
  local terrainFile = call(terrain,'getField','terrainFile',0)
  if terrainFile ~= expectedTerrain then log('E',tag,'REFUSED unexpected terrainFile '..tostring(terrainFile)); return end
  local count = call(terrain,'getMaterialCount')
  if type(count) ~= 'number' or count < 1 or count > 32 then
    log('E',tag,'REFUSED invalid material count'); return
  end
  local result = {
    schema='p24r-terrain-reference-1', mission=mission,
    terrain={id=call(terrain,'getId'),name=call(terrain,'getName'),terrainFile=terrainFile,
      materialCount=count,squareSize=call(terrain,'getSquareSize'),maxHeight=call(terrain,'getField','maxHeight',0)},
    selectedMaterials={}, materialsVector={}, registeredDefinitions={}
  }
  for i=0,count-1 do
    local ok, obj = pcall(function() return terrain:getMaterial(i) end)
    local row = {nativeZeroBasedIndex=i,materialName=call(terrain,'getMaterialName',i)}
    if ok and obj then row.material=materialRecord(obj)
    else row.status='Unknown';row.error=tostring(obj) end
    table.insert(result.selectedMaterials,row)
  end
  local ok, mtls = pcall(function() return terrain:getMaterials() end)
  if ok and type(mtls) == 'table' then
    for k, obj in ipairs(mtls) do
      table.insert(result.materialsVector,{luaOneBasedIndex=k,material=materialRecord(obj)})
    end
  else result.materialsVectorStatus='Unknown';result.materialsVectorError=tostring(mtls) end
  local names = scenetree.findClassObjects('TerrainMaterial') or {}
  if #names > 256 then result.registeredDefinitionsStatus='Unknown: bounded inventory skipped';names={} end
  table.sort(names)
  for _, name in ipairs(names) do
    local obj = scenetree.findObject(name)
    if obj then table.insert(result.registeredDefinitions,materialRecord(obj)) end
  end
  result.environment = inspectEnvironment()
  result.observationOnly = true
  result.terrainContactVerified = false
  log('I',tag,jsonEncode(result))
end
M.capture = capture
return M
