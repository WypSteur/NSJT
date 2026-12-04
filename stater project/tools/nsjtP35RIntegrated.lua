-- P3.5 integrated inspection: scene reads, bounded camera-only actions, no vehicle moves.
-- Verified installed interfaces: core/camera.lua getters backed by finalCameraData;
-- ge/server/commands.lua setFreeCamera/setGameCamera. No editor/material mutation.
local M = {}
local contractPath = '/lua/ge/extensions/nsjtP35RIntegrated.contract.json'
local c, started, stopped, finished = nil, false, false, false
local frame, elapsed, sampleElapsed = 0, 0, 0
local pending, seenViews, nextCheckpoint = nil, {}, 1
local cameraReturned = false
local initialVehicle, previousPosition, previousTime = nil, nil, nil
local missionChanges, vehicleChanges, jumps = 0, 0, 0
local function vec(v) return {v.x, v.y, v.z} end
local function attempt(fn)
  local ok, value = pcall(fn)
  if not ok then return {status='Unknown',error=tostring(value)} end
  if value == nil then return {status='Unknown',reason='nil return'} end
  return value
end
local function emit(marker, row) log('I','P35RI',marker..'|'..jsonEncode(row)) end
local function obs(row) emit('P35RI_OBSERVATION',row) end
local function stop(reason)
  stopped=true;pending=nil;emit('P35RI_STOP',{reason=reason,frame=frame});return false
end
local function field(o,k) return attempt(function() return o:getField(k,0) end) end
local function transform(o)
  return attempt(function()
    local t=o:getTransform();local cols={}
    for i=0,3 do cols[#cols+1]=vec(t:getColumn(i)) end
    return {position=vec(o:getPosition()),columns=cols,scale=vec(o:getScale())}
  end)
end
local function finite(value)
  return type(value)=='number' and value==value and math.abs(value)~=math.huge
end
local function close(a,b,tol)
  if type(a)~='table' or type(b)~='table' or #a~=#b then return false end
  for i=1,#b do if not finite(a[i]) or not finite(b[i]) or math.abs(a[i]-b[i])>tol then return false end end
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
local function sourceColumns(source,yaw)
  if type(source)~='table' or #source~=9 or not finite(yaw) then return nil end
  local a=math.rad(yaw);local cosine,sine=math.cos(a),math.sin(a);local result={}
  for i=1,9,3 do
    local x,y,z=source[i],source[i+1],source[i+2]
    if not finite(x) or not finite(y) or not finite(z) then return nil end
    result[#result+1]={cosine*x-sine*y,sine*x+cosine*y,z}
  end
  return result
end
local function basisMatches(columns,expected,tolerance)
  if type(columns)~='table' or type(expected)~='table' or #columns<3 or #expected~=3 then return false end
  for i=1,3 do if not close(columns[i],expected[i],tolerance) then return false end end
  return true
end
local function sourceContract()
  for _,e in ipairs(c.objects) do if e.rotationMatrix then
    local p=e.basis_reference
    if type(p)~='table' or (p.kind~='source_scene' and p.kind~='generated_plane') or type(p.source_ref)~='string' or #p.source_ref==0 then return false end
    local expected=sourceColumns(p.source_rotationMatrix,p.stage_yaw_degrees)
    if not basisMatches(e.expected_columns,expected,0.000000000001) then return false end
    local flattened={};for _,column in ipairs(expected) do for _,v in ipairs(column) do flattened[#flattened+1]=v end end
    if not close(e.rotationMatrix,flattened,0.000000000001) then return false end
  end end
  if type(c.forest_witnesses)~='table' or #c.forest_witnesses~=6 then return false end
  for _,e in ipairs(c.forest_witnesses) do
    if type(e.source_ref)~='string' or #e.source_ref==0 or not basisMatches(e.expected_columns,sourceColumns(e.source_rotationMatrix,e.stage_yaw_degrees),0.000000000001) then return false end
  end
  return true
end
local function snapshot()
  local forestNames=scenetree.findClassObjects('Forest') or {}
  local nativeItems=attempt(function()
    if #forestNames~=1 then error('Expected one Forest') end
    return scenetree.findObject(forestNames[1]):getData():getItems()
  end)
  local itemCount=type(nativeItems)=='table' and nativeItems.status==nil and #nativeItems or -1
  obs({kind='context',id='world',mission=getMissionFilename(),forest_managers=#forestNames,
    terrain_blocks=#(scenetree.findClassObjects('TerrainBlock') or {}),native_forest_placement_count=itemCount,
    forest_readback_status=itemCount<0 and nativeItems or 'Read-only native getItems'})
  local valid=true
  if itemCount~=c.static_forest_placements then valid=false end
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
        local proof=e.basis_reference
        if not basisMatches(r.transform.columns,sourceColumns(proof.source_rotationMatrix,proof.stage_yaw_degrees),0.00002) then valid=false end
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
  -- Actual native Forest item bases; six source-qualified witnesses, all items
  -- counted. No editor mutations, findOrCreate, placement changes or trimming.
  for _,e in ipairs(c.forest_witnesses) do
    local r=attempt(function()
      local definition=scenetree.findObject(e.canonical_type);local matches={}
      if not definition or itemCount<0 then error('Forest definition/items unavailable') end
      for _,item in ipairs(nativeItems) do
        if item:getData():getID()==definition:getID() and distance(vec(item:getPosition()),e.position_m)<0.02 then matches[#matches+1]=item end
      end
      local row={kind='forest_witness',id=e.id,canonical_type=e.canonical_type,matches=#matches,found=#matches==1}
      if #matches==1 then
        local item=matches[1];local t=item:getTransform();row.columns={}
        for i=0,2 do row.columns[#row.columns+1]=vec(t:getColumn4F(i)) end
        row.position_m=vec(item:getPosition());row.scale=item:getScale();row.shapeFile=tostring(item:getData():getShapeFile())
        row.key=item:getKey();row.uid=item:getUid();row.native_data_id=item:getData():getID()
      end
      return row
    end)
    if r.kind~='forest_witness' then r={kind='forest_witness',id=e.id,found=false,error=r};valid=false end
    if not r.found or r.matches~=1 or not close(r.position_m,e.position_m,.002) or type(r.scale)~='number' or r.scale~=r.scale or math.abs(r.scale-e.scale)>.00002
      or r.shapeFile~=e.shapeFile or not basisMatches(r.columns,sourceColumns(e.source_rotationMatrix,e.stage_yaw_degrees),.00002) then valid=false end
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
  if not c or c.schema~='nsjt-p35r-integrated-contract/2' or c.mission~=getMissionFilename() then return stop('Wrong mission or contract') end
  if not sourceContract() then return stop('Contract does not independently preserve original native source bases') end
  started=true
  if not snapshot() then return stop('Read-only world/transform/material/collision precheck failed; do not drive') end
  local v=player();if not v.id or not v.position then return stop('Player vehicle unavailable') end
  if v.jbeam~=c.vehicle_model or type(v.partConfig)~='string' or v.partConfig:gsub('^/','')~=c.vehicle_configuration then
    return stop('Wrong stock vehicle/configuration; choose specified car before start. No retry in this consumed session.')
  end
  initialVehicle=v.id;previousPosition=v.position;previousTime=elapsed
  obs({kind='vehicle',id='initial',vehicle=v,elapsed_s=elapsed})
  emit('P35RI_START_PASSED',{registration_only=true,message='Drive continuously, then park safely for four plane views, resume camera and finish. No wheel-contact claim.'})
end
function M.view(id)
  if not started or stopped or finished or pending then return stop('View outside active gate or camera operation pending') end
  if seenViews[id] then return stop('View already consumed; no automatic retry') end
  for _,e in ipairs(c.views) do if e.id==id then
    local q=quatFromDir(vec3(e.forward[1],e.forward[2],e.forward[3]),vec3(0,1,0))
    commands.setFreeCamera()
    cameraReturned=false
    pending={spec=e,rotation=q,requested_frame=frame,applied_frame=frame+2,stable=0}
    return
  end end
  return stop('Unknown view ID')
end
function M.resume()
  if not started or stopped or finished or pending then return stop('Camera return outside active gate') end
  if cameraReturned then return stop('Camera return already consumed') end
  commands.setGameCamera()
  cameraReturned=true
  obs({kind='camera_return',id='vehicle',frame=frame,action='Camera only; no vehicle placement'})
end
function M.finish()
  if not started or stopped or finished or pending then return stop('Finish outside active gate') end
  for _,v in ipairs(c.views) do if not seenViews[v.id] then return stop('Missing delayed view readback: '..v.id) end end
  if not cameraReturned then return stop('Return camera with resume() after all four views before finish()') end
  if nextCheckpoint<=#c.checkpoints then return stop('Continuous traversal checkpoints incomplete; report actual stopping location') end
  local v=player();obs({kind='vehicle',id='final',vehicle=v,elapsed_s=elapsed})
  obs({kind='traversal',id='final',mission_changes=missionChanges,vehicle_changes=vehicleChanges,large_position_jumps=jumps,
    elapsed_s=elapsed,checkpoints=nextCheckpoint-1,physical_acceptance='Unknown until human wheel/contact report'})
  finished=true;emit('P35RI_CAPTURE_COMPLETE',{message='Evidence collected. Save local screenshots; quit normally. Human findings still required.'})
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
          emit('P35RI_VIEW_READY',{id=e.id,message='Effective camera/FOV stable after updates; take Ctrl+P now, then request next view.'})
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
    emit('P35RI_PROGRESS',{checkpoint=q.id,completed=nextCheckpoint-1,total=#c.checkpoints})
  end
end
return M

