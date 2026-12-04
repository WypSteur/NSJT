-- Manual read-only P3.1R corrected-LOD inspection. No placement, scene setter or editor path.
local M = {}
local expected = {["diagnostic_placement_scope"]={},["instances"]={{["__parent"]="p30_connections_conn_5e0e1e56d7608c906504",["canSave"]=true,["class"]="TSStatic",["collisionType"]="Visible Mesh Final",["decalType"]="None",["isRenderEnabled"]=true,["name"]="p30_conn_5e0e1e56d7608c906504_deck",["persistentId"]="518e71d9-7b3c-51aa-adc9-d2eaf6ab967f",["position"]={2074.29,2126.02,668.01685},["scale"]={1,1,1},["shapeName"]="/levels/not_so_japan_toge/art/generated/connectors/conn_5e0e1e56d7608c906504/deck.dae",["useInstanceRenderData"]=true},{["__parent"]="p30_connections_conn_5e0e1e56d7608c906504",["canSave"]=true,["class"]="TSStatic",["collisionType"]="None",["decalType"]="None",["isRenderEnabled"]=true,["name"]="p30_conn_5e0e1e56d7608c906504_viaduct_support",["persistentId"]="1a6979e1-53b4-5853-b27b-677a3f5038d9",["position"]={2074.29,2126.02,668.01685},["scale"]={1,1,1},["shapeName"]="/levels/not_so_japan_toge/art/generated/connectors/conn_5e0e1e56d7608c906504/viaduct_support.dae",["useInstanceRenderData"]=true}},["materials"]={"NSJT_P30_ASPHALT_V1","NSJT_P30_EARTH_V1","NSJT_P30_CONCRETE_V1"},["mission"]="/levels/not_so_japan_toge/main.level.json",["native_contact"]="Unknown",["parking_spawn"]="p24_akina_27288423006793eedb93",["vehicle"]="stock Cherrier Ardente S 410Q Frisson (DCT)"} -- P31R_CONTRACT
local started, stopped, finished = false, false, false
local function read(fn)
  local ok,v=pcall(fn)
  if not ok then return {status='Unknown',error=tostring(v)} end
  if v==nil then return {status='Unknown',reason='getter returned nil'} end
  return v
end
local function field(obj,key) return read(function() return obj:getField(key,0) end) end
local function vector(p) return {p.x,p.y,p.z} end
local function stop(reason) stopped=true;log('E','P31R','P31R_STOP|'..reason);return false end
local function observe(label)
  local r={schema='nsjt-p31r-observation-1',label=label,mission=getMissionFilename(),objects={},materials={}}
  r.forestCount=#(scenetree.findClassObjects('Forest') or {})
  r.terrainCount=#(scenetree.findClassObjects('TerrainBlock') or {})
  r.camera=read(function() return {position=vector(core_camera.getPosition()),fovDeg=core_camera.getFovDeg(),activeName=core_camera.getActiveCamName()} end)
  r.vehicle=read(function()
    local veh=be:getPlayerVehicle(0)
    if not veh then return {status='Unknown',reason='player 0 vehicle unavailable'} end
    return {position=read(function() return vector(veh:getPosition()) end),
      id=read(function() return veh:getID() end),
      jbeam=read(function() return veh:getJBeamFilename() end),partConfig=field(veh,'partConfig'),
      expectedSelection=expected.vehicle,
      selectionAcceptance='Unknown until recorded model/config and human selection are reviewed; no automatic stock-config pass'}
  end)
  for _,e in ipairs(expected.instances or {}) do
    local obj=scenetree.findObject(e.name);local row={found=obj~=nil}
    if obj then
      row.renderEnabledMethod=read(function() return obj:isRenderEnabled() end);row.hidden=field(obj,'hidden')
      row.shapeName=field(obj,'shapeName');row.collisionType=field(obj,'collisionType');row.isRenderEnabled=field(obj,'isRenderEnabled')
      row.position=read(function() return vector(obj:getPosition()) end)
      row.bounds=read(function() local b=obj:getWorldBox();return {min=vector(b.minExtents),max=vector(b.maxExtents)} end)
    end
    r.objects[e.name]=row
  end
  for _,name in ipairs(expected.materials or {}) do
    local obj=scenetree.findObject(name)
    r.materials[name]=obj and {mapTo=field(obj,'mapTo'),groundType=field(obj,'groundType'),fileName=read(function() return obj:getFileName() end)} or false
  end
  r.scope='Read-only object/field observations; not proof of material draw binding, tire support or continuous crossing'
  log('I','P31R','P31R_OBSERVATION|'..jsonEncode(r));return r
end
local function start()
  if started or stopped or finished then return stop('consumed start; no retry') end
  started=true
  if not expected.mission then return stop('unpinned diagnostic contract') end
  local r=observe('start')
  if r.mission~=expected.mission or r.forestCount~=1 or r.terrainCount~=2 then return stop('mission/owner mismatch') end
  for _,e in ipairs(expected.instances) do
    local o=r.objects[e.name]
    if not o.found or o.shapeName~=e.shapeName or o.collisionType~=e.collisionType then return stop('connector object contract '..e.name) end
  end
  for _,name in ipairs(expected.materials) do
    if not r.materials[name] or r.materials[name].mapTo~=name then return stop('material registration '..name) end
  end
  log('I','P31R','P31R_START_PASSED - registration only: visually confirm roadway before driving; stop if invisible or contact/appearance fails')
end
local function capture(label)
  if not started or stopped or finished then return stop('capture outside active gate') end
  if label~='junctionA' and label~='mid' and label~='junctionB' and label~='map' then return stop('unknown optional label') end
  if getMissionFilename()~=expected.mission then return stop('mission changed') end
  observe(label)
end
local function finish()
  if not started or stopped or finished then return stop('finish outside active gate') end
  if getMissionFilename()~=expected.mission then return stop('mission changed') end
  finished=true;observe('final')
  log('I','P31R','P31R_CAPTURE_COMPLETE - you may quit normally; report actual driving and missing observations separately')
end
M.start=start;M.capture=capture;M.finish=finish
return M
