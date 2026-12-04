-- P2.4R canonical candidate capture v1. Manual, one-shot and read-only.
-- No autorun, editor, findOrCreate, setter, save, material/geometry mutation.
local M = {}
local captured = false
local tag = 'P24R_CANDIDATE'
local expectedMission = '/levels/not_so_japan_toge/main.level.json'
local expectedTerrain = "/levels/not_so_japan_toge/art/canonical/terrain/804147c175a8afa568b0596481f9ac8aad0c3e7030676c0f7705ab109b3dfd0e.ter"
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
local expectedForestTypes = {
  "NSJT_FOREST_TYPE_0594f2486297cd698a1bfeac5bae51b826b7458b88de90da21f3190e11fccf31",
  "NSJT_FOREST_TYPE_2a9d1bfc387db6fe73319629e677e92c8cdad2f2e08514e49f9e4771b6145c54",
  "NSJT_FOREST_TYPE_4245142ffde333ca15a11b69dd9e03c6f10f7036e81e4c0ef67d41d41ab051b6",
  "NSJT_FOREST_TYPE_49658678517c400107bcc90164da63fda0ae09fda1235c9ecf80e663e7ae20ac",
  "NSJT_FOREST_TYPE_4e1ee58a14db6ec6ada0465c8ee69acb66e1947fc82464d12117fba5af343bbe",
  "NSJT_FOREST_TYPE_5691f226acc04b6dec582c6cd9e259c52f672ce1ddfd8f9682d58f8493277f32",
  "NSJT_FOREST_TYPE_5e1f6015d41c0257986c9249b981b049ead4706748047a75fc742c357f90208a",
  "NSJT_FOREST_TYPE_5e2fabdb03eeb903f9eb3f5f1486b0e65248642d5e0094b1c6c1ef799890a9e3",
  "NSJT_FOREST_TYPE_66903a78814c07cb32a62b0bdc320caa93e4bd70f5440018cfb5fbbb06e7bf42",
  "NSJT_FOREST_TYPE_71cb7a5aec95d09a27cbd07f6fc94d71c61b69715ccc7d4ed466c8c82ea5d23e",
  "NSJT_FOREST_TYPE_71d76bbd48af822565c0feb6f300004aa29077cdf394af151679018cd72400f2",
  "NSJT_FOREST_TYPE_730401a92499013c42ae9246be9b66e8bbd94dba60a975f7b4a7a4c557619a0d",
  "NSJT_FOREST_TYPE_86f7ad5e57e34890881ddec3f386273b4a6dfdef948c1b9f148ece3d8bb74a9a",
  "NSJT_FOREST_TYPE_b8b91cb54c3a875d1209afc077d6a963cbfb2c5b350e81ea525e5fcf08a400af",
  "NSJT_FOREST_TYPE_c8974fe0b12d50e2b3ffb47fa6210945d53813698190c2f536e1867d3c666188",
  "NSJT_FOREST_TYPE_dd590c77eb7cc88bdbf3a8d86349fa1874836ee6598b6d89345b42a717ea68fa",
  "NSJT_FOREST_TYPE_e366ea6e0398eff92fe4095ea0ff307794c7dbae1a1ea692d6acb7afb114edf8",
  "NSJT_FOREST_TYPE_f1d5d356614f1c383925a3499d7111d9877d2ed96da784f22e0f5cbb265cca0a",
  "NSJT_FOREST_TYPE_f5fc084609afcbd28a870f904181b25053c30eec96514454581b66e70f297405",
  "NSJT_FOREST_TYPE_fac443883f8a3aabf19edc09ec4c5f401b765154a9bb0f280e73fbca1fd37627",
}
local expectedSpawns = {'p24_akina_9201b54c2117dea49c7c', 'p24_akina_27288423006793eedb93'}
-- Exact release01 scene.source_name_to_generated.theForest value.
local mappedForestName = 'theForest'
local function identity(name)
  local obj = scenetree.findObject(name)
  if not obj then return {name=name, found=false} end
  return {name=name, found=true, id=call(obj,'getId'), className=call(obj,'getClassName')}
end
local function capture()
  if captured then log('E',tag,'REFUSED duplicate capture'); return end
  captured = true
  local mission = getMissionFilename()
  if mission ~= expectedMission then log('E',tag,'REFUSED unexpected mission '..tostring(mission)); return end
  local terrains = scenetree.findClassObjects('TerrainBlock') or {}
  if #terrains ~= 1 then log('E',tag,'REFUSED expected exactly one TerrainBlock'); return end
  local terrain = scenetree.findObject(terrains[1])
  if not terrain then log('E',tag,'REFUSED missing TerrainBlock'); return end
  local terrainFile = call(terrain,'getField','terrainFile',0)
  if terrainFile ~= expectedTerrain then log('E',tag,'REFUSED unexpected terrainFile '..tostring(terrainFile)); return end
  local count = call(terrain,'getMaterialCount')
  if type(count)~='number' or count~=1 then log('E',tag,'REFUSED expected one terrain material'); return end
  local result = {schema='p24r-canonical-capture-1', mission=mission, observationOnly=true,
    terrainContactVerified=false, forestPlacementCountVerified=false,
    terrain={id=call(terrain,'getId'),name=call(terrain,'getName'),terrainFile=terrainFile,
      materialCount=count,squareSize=call(terrain,'getSquareSize'),maxHeight=call(terrain,'getField','maxHeight',0)},
    selectedMaterials={},materialsVector={},spawns={},forestTypes={},forestManager=identity(mappedForestName)}
  for i=0,count-1 do
    local ok,obj=pcall(function() return terrain:getMaterial(i) end)
    local row={nativeZeroBasedIndex=i,materialName=call(terrain,'getMaterialName',i)}
    if ok and obj then row.material=materialRecord(obj)
    else row.status='Unknown';row.error=tostring(obj) end
    result.selectedMaterials[#result.selectedMaterials+1]=row
  end
  local ok,materials=pcall(function() return terrain:getMaterials() end)
  if ok and type(materials)=='table' then
    for i,obj in ipairs(materials) do result.materialsVector[#result.materialsVector+1]={luaOneBasedIndex=i,material=materialRecord(obj)} end
  else result.materialsVectorStatus='Unknown';result.materialsVectorError=tostring(materials) end
  local forestIds=scenetree.findClassObjects('Forest') or {}
  result.forestManagerClassCount=#forestIds
  for _,name in ipairs(expectedForestTypes) do
    local row=identity(name)
    local obj=scenetree.findObject(name)
    if obj then row.internalName=call(obj,'getInternalName');row.shapeFile=call(obj,'getField','shapeFile',0) end
    result.forestTypes[#result.forestTypes+1]=row
  end
  for _,name in ipairs(expectedSpawns) do
    local row=identity(name)
    local obj=scenetree.findObject(name)
    if obj then row.position=call(obj,'getField','position',0) end
    result.spawns[#result.spawns+1]=row
  end
  log('I',tag,jsonEncode(result))
  log('I',tag,'P24R_CANDIDATE_CAPTURE_COMPLETE — you may quit normally')
end
M.capture=capture
return M
