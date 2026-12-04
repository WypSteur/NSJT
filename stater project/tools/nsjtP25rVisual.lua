-- P25R manual observation only. No scene/material/camera/vehicle setters.
-- __EXPECTED__ is inserted deterministically by p25r_runtime.py before pinning.
local M = {}
local expected = {["candidates"]={"p24_akina_6f6a419683fdd1244e0d","p24_akina_886c6b19f04e8e0228e6","p24_akina_a524cbacb557fcaef81d","p24_akina_7f37eabb4c364f82a5ea","p24_akina_1d7d35eeb1278d11d1dd","p24_akina_f30961b32e39cd7c9bca","p25_akagi_4a0bdf9057c672588e51","p25_akagi_cfbc5dfdfb9c98384f2f","p25_akagi_5a34553bf89f1fb0dd18","p25_akagi_321f6994404ee59082ec","p25_akagi_e4cfef29c8d848859d0c"},["cloudGroup"]="p25_akagi_c311f6c0187efd790aa4"}
local checked, stopped, finished = false, false, false
local used = {}
local allowed = {map_overview=true, map_close=true, scene_akina=true, scene_akagi=true}
local function stop(message)
  stopped=true
  log('E','P25R','P25R_STOP|'..message)
end
local function read(fn)
  local ok,value=pcall(fn)
  if not ok then return {status='Unknown',error=tostring(value)} end
  if value==nil then return {status='Unknown',reason='getter returned nil'} end
  return value
end
local function scalar(obj,field)
  return read(function() return obj:getField(field,0) end)
end
local function vector(v)
  local r={v.x,v.y,v.z}
  for _,n in ipairs(r) do
    if type(n)~='number' or n~=n or math.abs(n)==math.huge then error('non-finite native vector') end
  end
  return r
end
local function observation(label)
  local r={schema='nsjt-p25r-visual-1',label=label,mission=getMissionFilename(),candidates={},metrics={}}
  r.forestCount=#(scenetree.findClassObjects('Forest') or {})
  r.terrainCount=#(scenetree.findClassObjects('TerrainBlock') or {})
  r.cloudGroupFound=scenetree.findObject(expected.cloudGroup)~=nil
  r.camera=read(function()
    local p=core_camera.getPosition(); local q=core_camera.getQuat()
    return {position=vector(p),rotation={q.x,q.y,q.z,q.w},fovDeg=core_camera.getFovDeg(),
      activeName=core_camera.getActiveCamName(),globalName=core_camera.getActiveGlobalCameraName()}
  end)
  r.bigMapActive=read(function() return freeroam_bigMapMode.bigMapActive() end)
  r.bigMapOrtho=read(function() return freeroam_bigMapMode.isUsingOrthoCamera() end)
  local info=scenetree.findObject('theLevelInfo')
  r.environment=info and {visibleDistance=scalar(info,'visibleDistance'),fogDensity=scalar(info,'fogDensity'),
    bigMapLevelBorderVisible=scalar(info,'bigMapLevelBorderVisible')} or false
  for _,name in ipairs(expected.candidates) do
    local obj=scenetree.findObject(name)
    local row={found=obj~=nil}
    if obj then
      row.hidden=read(function() return obj:isHidden() end)
      row.position=read(function() return vector(obj:getPosition()) end)
      row.bounds=read(function()
        local b=obj:getWorldBox()
        return {min=vector(b.minExtents),max=vector(b.maxExtents)}
      end)
      for _,field in ipairs({'shapeName','isRenderEnabled','useInstanceRenderData','collisionType','scale','rotationMatrix'}) do
        row[field]=scalar(obj,field)
      end
    end
    r.candidates[name]=row
  end
  for _,key in ipairs({'fps::instantaneous','fps::avg','fps::cpuTime','fps::gpuTime'}) do
    r.metrics[key]=read(function()
      local n=tonumber(VariableRegistry.get('$'..key,-1))
      if not n or n<0 then return {status='Unknown',reason='native metric unavailable'} end
      return n
    end)
  end
  r.gpuMemory=read(function()
    local m=Engine.Render.getMemoryInfo()
    if not m or not m.valid then return {status='Unknown',reason='native memory information invalid'} end
    return {valid=m.valid,availableBytes=m.availableBytes,dedicatedBytes=m.dedicatedBytes,
      sharedBytes=m.sharedBytes,budgetBytes=m.budgetBytes,isDedicatedMemory=m.isDedicatedMemory,
      scope='Native adapter snapshot; not per-map or per-process VRAM ownership'}
  end)
  r.settings={}
  for _,key in ipairs({'vsync','fpsLimitEnabled','fpsLimitBackgroundEnabled'}) do
    r.settings[key]=read(function() return settings.getValue(key) end)
  end
  r.metricScope='Single manual snapshot while console is open; not sustained FPS or percentile benchmark'
  return r
end
local function emit(r) log('I','P25R','P25R_OBSERVATION|'..jsonEncode(r)) end
local function precheck()
  if checked or stopped or finished then return stop('consumed precheck; no retry') end
  checked=true
  local r=observation('precheck');emit(r)
  if r.mission~='/levels/not_so_japan_toge/main.level.json' or r.forestCount~=1 or r.terrainCount~=2 or not r.cloudGroupFound then
    return stop('mission/owner/group contract mismatch')
  end
  for name,row in pairs(r.candidates) do if not row.found then return stop('candidate missing '..name) end end
  log('I','P25R','P25R_PRECHECK_PASSED - observe map first; no driving baseline')
end
local function capture(label)
  if not checked or stopped or finished or not allowed[label] or used[label] then return stop('invalid/duplicate visual label') end
  if getMissionFilename()~='/levels/not_so_japan_toge/main.level.json' then return stop('mission changed') end
  if label~='map_overview' and not used.map_overview then return stop('map overview must be first') end
  if string.sub(label,1,6)=='scene_' and not used.map_close then return stop('close map observation required before 3D') end
  local r=observation(label)
  -- Unknown getters remain Unknown; no camera mode is changed to force a pass.
  if string.sub(label,1,4)=='map_' and r.bigMapActive==false then return stop('map label while map inactive') end
  if string.sub(label,1,6)=='scene_' and r.bigMapActive==true then return stop('3D label while map active') end
  used[label]=true;emit(r)
  log('I','P25R','P25R_VIEW_RECORDED|'..label..' - close console and save a local screenshot of this view')
end
local function finish()
  if not checked or stopped or finished then return stop('finish outside observation gate') end
  if getMissionFilename()~='/levels/not_so_japan_toge/main.level.json' then return stop('mission changed before finish') end
  finished=true
  local r=observation('final');r.viewsRecorded=used;emit(r)
  log('I','P25R','P25R_CAPTURE_COMPLETE - you may quit normally; missing views stay Unknown')
end
M.precheck=precheck;M.capture=capture;M.finish=finish
return M
