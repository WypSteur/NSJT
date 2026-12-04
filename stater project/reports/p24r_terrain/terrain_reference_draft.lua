-- P2.4R draft: manual one-shot read-only terrain reference query.
-- REQUIRES renewed approval before this file is copied into any game profile.
-- No editor modules are loaded, no mutation/creation/save API is called.
local M = {}
local captured = false
local tag = 'NSJT_P24R_TERRAIN_REFERENCE'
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
    id=call(obj,'getId'), name=call(obj,'getName'),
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
  if #names > 256 then log('E',tag,'REFUSED unexpected TerrainMaterial inventory size');return end
  table.sort(names)
  for _, name in ipairs(names) do
    local obj = scenetree.findObject(name)
    if obj then table.insert(result.registeredDefinitions,materialRecord(obj)) end
  end
  log('I',tag,jsonEncode(result))
end
M.capture = capture
return M
