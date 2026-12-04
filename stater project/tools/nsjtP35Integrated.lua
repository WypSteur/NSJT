-- P3.5 integrated inspection: scene reads, bounded camera-only actions, no vehicle moves.
-- Verified installed interfaces: core/camera.lua getters backed by finalCameraData;
-- ge/server/commands.lua setFreeCamera/setGameCamera. No editor/material mutation.
local M = {}
local contractPath = '/lua/ge/extensions/nsjtP35Integrated.contract.json'
local c, started, stopped, finished = nil, false, false, false
local frame, elapsed, sampleElapsed = 0, 0, 0
local pending, seenViews, nextCheckpoint = nil, {}, 1
local initialVehicle, previousPosition, previousTime = nil, nil, nil
local missionChanges, vehicleChanges, jumps = 0, 0, 0
local function vec(v) return {v.x, v.y, v.z} end
local function attempt(fn)
  local ok, value = pcall(fn)
  if not ok then return {status='Unknown',error=tostring(value)} end
  if value == nil then return {status='Unknown',reason='nil return'} end
  return value
end
local function emit(marker, row) log('I','P35I',marker..'|'..jsonEncode(row)) end
local function obs(row) emit('P35I_OBSERVATION',row) end
local function stop(reason)
  stopped=true;pending=nil;emit('P35I_STOP',{reason=reason,frame=frame});return false
end
local function field(o,k) return attempt(function() return o:getField(k,0) end) end
local function transform(o)
  return attempt(function()
    local t=o:getTransform();local cols={}
    for i=0,3 do cols[#cols+1]=vec(t:getColumn(i)) end
    return {position=vec(o:getPosition()),columns=cols,scale=vec(o:getScale())}
  end)
end
local function close(a,b,tol)
  if type(a)~='table' or type(b)~='table' or #a~=#b then return false end
  for i=1,#b do if type(a[i])~='number' or math.abs(a[i]-b[i])>tol then return false end end
  return true
end
local function distance(a,b)
  return math.sqrt((a[1]-b[1])^2+(a[2]-b[2])^2+(a[3]-b[3])^2)
end
local function player()
  return attempt(function()
    local v=be:getPlayerVehicle(0)
    if not v then return {status='Unknown',reason='No player vehicle'} end
    return {id=v:getID(),position=vec(v:getPosition()),jbeam=v:getJBeamFilename(),partConfig=field(v,'partConfig')}
  end)
end
local function snapshot()
  obs({kind='context',id='world',mission=getMissionFilename(),forest_managers=#(scenetree.findClassObjects('Forest') or {}),
    terrain_blocks=#(scenetree.findClassObjects('TerrainBlock') or {}),native_forest_placement_count='Unknown: no invented item enumeration API'})
  local valid=true
  for _,e in ipairs(c.objects) do
    local o=scenetree.findObject(e.id);local r={kind='object',id=e.id,found=o~=nil}
    if o then
      r.class=attempt(function() return o:getClassName() end);r.transform=transform(o)
      if e.shapeName then r.shapeName=field(o,'shapeName') end
      if e.collisionType then r.collisionType=field(o,'collisionType') end
      r.bounds=attempt(function() local b=o:getWorldBox();return {min=vec(b.minExtents),max=vec(b.maxExtents)} end)
      if r.class~=e.class or e.position and not close(r.transform.position,e.position,0.03)
        or e.scale and not close(r.transform.scale,e.scale,0.003)
        or e.shapeName and r.shapeName~=e.shapeName or e.collisionType and r.collisionType~=e.collisionType then valid=false end
      if e.expected_columns then
        if type(r.transform.columns)~='table' then valid=false else
          for i=1,3 do if not close(r.transform.columns[i],e.expected_columns[i],0.00002) then valid=false end end
        end
      end
    else valid=false end
    obs(r)
  end
  for _,e in ipairs(c.materials) do
    local o=scenetree.findObject(e.id);local r={kind='material',id=e.id,found=o~=nil}
    if o then r.mapTo=field(o,'mapTo');r.groundType=field(o,'groundType');r.definition=attempt(function() return o:getFileName() end) end
    if not o or r.mapTo~=e.mapTo or e.groundType and r.groundType~=e.groundType then valid=false end
    obs(r)
  end
  for _,e in ipairs(c.forest_types) do
    local o=scenetree.findObject(e.id);local r={kind='forest_type',id=e.id,found=o~=nil}
    if o then r.shapeFile=field(o,'shapeFile');r.class=attempt(function() return o:getClassName() end) end
    if not o or r.shapeFile~=e.shapeFile then valid=false end
    obs(r)
  end
  for _,e in ipairs(c.probes) do
    local r={kind='probe',id=e.id,start_m=e.start_m,length_m=e.length_m,attribution='Unknown: distance-only API',wheel_contact='Unknown'}
    local d=attempt(function() local p=e.start_m;return castRayStatic(vec3(p[1],p[2],p[3]),vec3(0,0,-1),e.length_m) end)
    if type(d)=='number' and d==d and d~=math.huge and d~=-math.huge then
      r.distance_m=d
      local hit=d<e.length_m-0.001
      if hit~=e.expected_hit or hit and math.abs(e.start_m[3]-d-e.height_m)>0.03 then valid=false end
    else r.distance_status=d;valid=false end
    obs(r)
  end
  if #(scenetree.findClassObjects('Forest') or {})~=1 or #(scenetree.findClassObjects('TerrainBlock') or {})~=0 then valid=false end
  return valid
end
function M.start()
  if started or stopped or finished then return stop('Consumed start; no retry') end
  c=jsonReadFile(contractPath)
  if not c or c.schema~='nsjt-p35-integrated-contract/1' or c.mission~=getMissionFilename() then return stop('Wrong mission or contract') end
  started=true
  if not snapshot() then return stop('Read-only world/transform/material/collision precheck failed; do not drive') end
  local v=player();if not v.id or not v.position then return stop('Player vehicle unavailable') end
  if v.jbeam~=c.vehicle_model or type(v.partConfig)~='string' or v.partConfig:gsub('^/','')~=c.vehicle_configuration then
    return stop('Wrong stock vehicle/configuration; choose specified car before start. No retry in this consumed session.')
  end
  initialVehicle=v.id;obs({kind='vehicle',id='initial',vehicle=v,elapsed_s=elapsed})
  emit('P35I_START_PASSED',{registration_only=true,message='Drive continuously, then park safely for four plane views, resume camera and finish. No wheel-contact claim.'})
end
function M.view(id)
  if not started or stopped or finished or pending then return stop('View outside active gate or camera operation pending') end
  if seenViews[id] then return stop('View already consumed; no automatic retry') end
  for _,e in ipairs(c.views) do if e.id==id then
    local q=quatFromDir(vec3(e.forward[1],e.forward[2],e.forward[3]),vec3(0,1,0))
    commands.setFreeCamera()
    pending={spec=e,rotation=q,requested_frame=frame,applied_frame=frame+2,stable=0}
    return
  end end
  return stop('Unknown view ID')
end
function M.resume()
  if not started or stopped or finished or pending then return stop('Camera return outside active gate') end
  commands.setGameCamera()
  obs({kind='camera_return',id='vehicle',frame=frame,action='Camera only; no vehicle placement'})
end
function M.finish()
  if not started or stopped or finished or pending then return stop('Finish outside active gate') end
  for _,v in ipairs(c.views) do if not seenViews[v.id] then return stop('Missing delayed view readback: '..v.id) end end
  if nextCheckpoint<=#c.checkpoints then return stop('Continuous traversal checkpoints incomplete; report actual stopping location') end
  local v=player();obs({kind='vehicle',id='final',vehicle=v,elapsed_s=elapsed})
  obs({kind='traversal',id='final',mission_changes=missionChanges,vehicle_changes=vehicleChanges,large_position_jumps=jumps,
    elapsed_s=elapsed,checkpoints=nextCheckpoint-1,physical_acceptance='Unknown until human wheel/contact report'})
  finished=true;emit('P35I_CAPTURE_COMPLETE',{message='Evidence collected. Save local screenshots; quit normally. Human findings still required.'})
end
function M.onUpdate(dtReal,dtSim,dtRaw)
  frame=frame+1
  if not started or stopped or finished then return end
  elapsed=elapsed+(type(dtReal)=='number' and dtReal or 0)
  if getMissionFilename()~=c.mission then missionChanges=missionChanges+1;return stop('Mission changed') end
  if pending then
    local p=pending;local e=p.spec
    if frame==p.applied_frame then
      local x=e.position_m;local q=p.rotation
      core_camera.setPosRot(0,x[1],x[2],x[3],q.x,q.y,q.z,q.w)
    elseif frame>=p.applied_frame+3 then
      local a=attempt(function()
        local q=core_camera.getQuat();return {position_m=vec(core_camera.getPosition()),forward=vec(core_camera.getForward()),
          quaternion={q.x,q.y,q.z,q.w},fov_deg=core_camera.getFovDeg()}
      end)
      if close(a.position_m,e.position_m,0.1) and close(a.forward,e.forward,0.003)
        and type(a.fov_deg)=='number' and a.fov_deg>=e.min_fov_deg and a.fov_deg<=e.max_fov_deg then
        p.stable=p.stable+1
        if p.stable>=e.stable_readback_frames then
          a.kind='camera';a.id=e.id;a.applied_frame=p.applied_frame;a.readback_frame=frame;a.source='core_camera.finalCameraData';a.stable_frames=p.stable
          a.screenshot_association='Unknown until local Ctrl+P image review';obs(a);seenViews[e.id]=true;pending=nil
          emit('P35I_VIEW_READY',{id=e.id,message='Effective camera/FOV stable after updates; take Ctrl+P now, then request next view.'})
        end
      else p.stable=0 end
      if pending and frame>p.applied_frame+60 then return stop('Effective camera/FOV readback timeout: '..e.id) end
    end
  end
  sampleElapsed=sampleElapsed+(type(dtReal)=='number' and dtReal or 0)
  if sampleElapsed<1 then return end
  sampleElapsed=0
  local v=player()
  if not v.id or not v.position then return stop('Player vehicle lost') end
  if v.id~=initialVehicle then vehicleChanges=vehicleChanges+1;return stop('Vehicle identity changed during traversal') end
  if previousPosition and distance(v.position,previousPosition)>120*(elapsed-previousTime)+20 then jumps=jumps+1;return stop('Large vehicle position jump; no continuous-crossing acceptance') end
  previousPosition=v.position;previousTime=elapsed
  obs({kind='vehicle',id='sample',vehicle=v,elapsed_s=elapsed})
  local q=c.checkpoints[nextCheckpoint]
  if q and distance(v.position,q.position_m)<=q.radius_m then
    obs({kind='checkpoint',id=q.id,position_m=v.position,vehicle_id=v.id,elapsed_s=elapsed,distance_m=distance(v.position,q.position_m)})
    nextCheckpoint=nextCheckpoint+1
    emit('P35I_PROGRESS',{checkpoint=q.id,completed=nextCheckpoint-1,total=#c.checkpoints})
  end
end
return M
