-- Manual bounded terrain/default inspection. No source setters or editor.
local M = {}
local captured = false
local path = '/levels/not_so_japan_toge/p34_contract.json'
local function vector(v) return {v.x,v.y,v.z} end
local function attempt(fn)
  local ok,value=pcall(fn)
  if not ok then return {status='Unknown',error=tostring(value)} end
  if value==nil then return {status='Unknown',reason='nil return'} end
  return value
end
local function transform(o)
  return attempt(function()
    local t=o:getTransform(); local columns={}
    for i=0,3 do columns[#columns+1]=vector(t:getColumn(i)) end
    return {position=vector(o:getPosition()),columns=columns,scale=vector(o:getScale())}
  end)
end
local function material(o)
  return attempt(function() return {name=o:getName(),id=o:getId(),internalName=o:getInternalName(),
    definition=o:getFileName(),diffuseMap=o:getDiffuseMap(),normalMap=o:getNormalMap(),groundmodelName=o:getGroundmodelName()} end)
end
function M.capture()
  if captured then log('E','P34','P34_STOP|duplicate capture');return end
  captured=true
  local contract=jsonReadFile(path)
  if getMissionFilename()~='/levels/not_so_japan_toge/main.level.json' or not contract or contract.schema~='nsjt-p34-terrain-contract/1' then
    log('E','P34','P34_STOP|wrong diagnostic mission/contract');return
  end
  local names=scenetree.findClassObjects('TerrainBlock') or {}
  if #names~=4 then log('E','P34','P34_STOP|expected exactly four TerrainBlocks');return end
  local missing=false
  for _,c in ipairs(contract.terrains) do
    local o=scenetree.findObject(c.name)
    if not o then log('E','P34','P34_STOP|missing '..c.name);return end
    local row={kind='terrain',name=c.name,stage=c.stage,variant=c.kind,transform=transform(o),probes={},
      terrainFile=attempt(function() return o:getField('terrainFile',0) end),materialOrientation='Unknown: uniform source layers'}
    row.bounds=attempt(function() local b=o:getWorldBox();return {center=vector(b:getCenter()),extents=vector(b:getExtents())} end)
    row.materials=attempt(function() local out={};for _,m in pairs(o:getMaterials()) do out[#out+1]=material(m) end;return out end)
    for _,q in ipairs(c.probes) do
      local v=vec3(q.world_xyz_m[1],q.world_xyz_m[2],q.world_xyz_m[3])
      local result={label=q.label,world_xyz_m=q.world_xyz_m,expected_hit=q.expected_hit,expected_plane_z_m=q.expected_plane_z_m,
        directHeight=attempt(function() return o:getHeight(v) end),
        directNormal=attempt(function() return vector(o:getNormal(v,true,true)) end)}
      result.staticRay=attempt(function()
        local a=q.ray_start_m;local distance=castRayStatic(vec3(a[1],a[2],a[3]),vec3(0,0,-1),q.ray_length_m)
        local valid=type(distance)=='number' and distance==distance and distance~=math.huge and distance~=-math.huge and distance>=0
        return {distance_m=valid and distance or tostring(distance),classification=not valid and 'Unknown' or distance<q.ray_length_m and 'nearer_hit' or 'no_nearer_hit',
          hitObject='Unknown: distance-only API',groundMaterial='Unknown: not a ground query'}
      end)
      row.probes[#row.probes+1]=result
    end
    log('I','P34','P34_OBSERVATION|'..jsonEncode(row))
  end
  for _,w in ipairs(contract.witnesses) do
    local o=scenetree.findObject(w.name)
    local row={kind='default_witness',name=w.name,class=w.class,sourceOmitted=w.omitted,found=o~=nil}
    if o then row.transform=transform(o) else missing=true end
    log('I','P34','P34_OBSERVATION|'..jsonEncode(row))
  end
  if missing then log('E','P34','P34_STOP|missing default witness');return end
  log('I','P34','P34_CAPTURE_COMPLETE|Measurements collected, NOT acceptance; save optional screenshots and quit normally')
end
-- Explicit camera-only diagnostic action, NOT a read-only getter or vehicle move.
function M.view(name)
  local contract=jsonReadFile(path)
  if getMissionFilename()~='/levels/not_so_japan_toge/main.level.json' or not contract then return end
  for _,c in ipairs(contract.terrains) do
    if c.name==name then
      local p=c.probes[2].world_xyz_m
      local q=quatFromDir(vec3(0,0,-1),vec3(0,1,0))
      commands.setFreeCamera()
      core_camera.setPosRot(0,p[1],p[2],p[3]+40,q.x,q.y,q.z,q.w)
      log('I','P34','P34_VIEW|'..jsonEncode({terrain=name,position={p[1],p[2],p[3]+40},orientation={q.x,q.y,q.z,q.w},
        action='Explicit camera-only positioning; no vehicle/source change'}))
      return
    end
  end
  log('E','P34','P34_VIEW_REFUSED|unknown target')
end
return M
