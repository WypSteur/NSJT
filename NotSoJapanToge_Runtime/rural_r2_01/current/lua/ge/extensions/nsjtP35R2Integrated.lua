-- P3.5R2 successor: independent source/finite-geometry/physics contracts.
-- Copies the proven source/world and driving guards; consumed helpers unchanged.
-- Screenshots are user Ctrl+P only; installed screenshot/FS getters are read-only.
-- Verified installed interfaces: core/camera.lua getters backed by finalCameraData;
-- ge/server/commands.lua setFreeCamera/setGameCamera. No editor/material mutation.
local M = {}
local contractPath = '/lua/ge/extensions/nsjtP35R2Integrated.contract.json'
local c, started, stopped, finished = nil, false, false, false
local frame, elapsed, sampleElapsed = 0, 0, 0
local pending, seenViews, nextCheckpoint = nil, {}, 1
local cameraReturned = false
local resetEvents = 0
local usedImages, requestedViews = {}, {}
local initialVehicle, previousPosition, previousTime = nil, nil, nil
local missionChanges, vehicleChanges, jumps = 0, 0, 0
local function vec(v) return {v.x, v.y, v.z} end
local function attempt(fn)
  local ok, value = pcall(fn)
  if not ok then return {status='Unknown',error=tostring(value)} end
  if value == nil then return {status='Unknown',reason='nil return'} end
  return value
end
local function emit(marker, row) log('I','P35R2',marker..'|'..jsonEncode(row)) end
local function obs(row) emit('P35R2_OBSERVATION',row) end
local function stop(reason)
  stopped=true;pending=nil;emit('P35R2_STOP',{reason=reason,frame=frame});return false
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
    terrain_blocks=#(scenetree.findClassObjects('TerrainBlock') or {}),ground_planes=#(scenetree.findClassObjects('GroundPlane') or {}),native_forest_placement_count=itemCount,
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
  if #forestNames~=1 or #(scenetree.findClassObjects('TerrainBlock') or {})~=0 or #(scenetree.findClassObjects('GroundPlane') or {})~=0 then valid=false end
  return valid
end
local function precheck(id,passed,checked,detail)
  obs({kind='precheck',id=id,status=passed and 'Passed' or 'Failed',passed=passed,checked=checked,detail=detail})
end
local z0Ids={akina_outside=true,akina_unrotated_only=true,zero_far_a=true,zero_far_b=true}
local function rayContract()
  if type(c.ray_queries)~='table' or #c.ray_queries~=20 or type(c.finite_expectations)~='table' or #c.finite_expectations~=20
    or type(c.physics_expectations)~='table' or #c.physics_expectations~=20 or type(c.ray_methods)~='table'
    or #c.ray_methods~=3 or c.ray_methods[1]~='physics' or c.ray_methods[2]~='game_collision' or c.ray_methods[3]~='game_render' then return nil end
  local finiteById,physicsById={},{}
  for _,e in ipairs(c.finite_expectations) do
    if type(e.id)~='string' or finiteById[e.id] or type(e.hit)~='boolean' or e.hit and (not finite(e.height_m) or not close(e.normal,{0,0,1},.000001)) then return nil end
    finiteById[e.id]=e
  end
  for _,e in ipairs(c.physics_expectations) do
    if type(e.id)~='string' or physicsById[e.id] or type(e.hit)~='boolean' or not finite(e.distance_m) or e.distance_m<0 or e.distance_m>10.001
      or e.hit and not finite(e.height_m) then return nil end
    local expectedClass=z0Ids[e.id] and 'observed_z0_query_behavior' or 'ordinary_finite_match'
    if e.classification~=expectedClass then return nil end
    physicsById[e.id]=e
  end
  local ids={};local discrepancyCount=0
  for _,q in ipairs(c.ray_queries) do
    if type(q.id)~='string' or ids[q.id] or not close(q.start_m,q.start_m,0) or not close(q.end_m,q.end_m,0)
      or #q.start_m~=3 or #q.end_m~=3 or math.abs(q.start_m[1]-q.end_m[1])>.000001 or math.abs(q.start_m[2]-q.end_m[2])>.000001
      or math.abs(distance(q.start_m,q.end_m)-10)>.000001 then return nil end
    ids[q.id]=true
    local f,p=finiteById[q.id],physicsById[q.id]
    if not f or not p then return nil end
    if z0Ids[q.id] then
      if f.hit or not p.hit or p.height_m~=0 or p.distance_m~=5 or q.start_m[3]~=5 or q.end_m[3]~=-5 then return nil end
      discrepancyCount=discrepancyCount+1
    elseif f.hit~=p.hit or p.hit and math.abs(f.height_m-p.height_m)>.000001 then return nil end
  end
  if discrepancyCount~=4 then return nil end
  return {finite=finiteById,physics=physicsById}
end
local function rayArguments(q,method)
  if method=='physics' then
    local delta=vec3(q.end_m[1]-q.start_m[1],q.end_m[2]-q.start_m[2],q.end_m[3]-q.start_m[3]):normalized()
    return {api='castRayStatic',direction=vec(delta),max_distance_m=10}
  end
  return {api='castRay',includeTerrain=false,renderGeometry=method=='game_render'}
end
local function rayQuery(q,method)
  local a,b=vec3(q.start_m[1],q.start_m[2],q.start_m[3]),vec3(q.end_m[1],q.end_m[2],q.end_m[3])
  local delta=(b-a):normalized()
  local row={kind='ray',id=q.id,method=method,start_m=q.start_m,end_m=q.end_m,status='Observed',wheel_contact='Unknown',consumer_attribution='Unknown'}
  if method=='physics' then
    row.arguments=rayArguments(q,method)
    local d=castRayStatic(a,delta,10)
    if not finite(d) or d<0 or d>10.001 then error('Nonfinite/out-of-segment physics distance') end
    row.distance_m=d;row.hit=d<9.999
    if row.hit then row.inferred_point_m=vec(a+delta*d) end
  else
    row.arguments=rayArguments(q,method)
    local hit=castRay(a,b,false,method=='game_render')
    row.hit=hit~=nil and hit~=false
    if row.hit then
      row.point_m=vec(hit.pt);row.normal=vec(hit.norm)
      if not close(row.point_m,row.point_m,0) or not close(row.normal,row.normal,0) then error('Invalid gameengine point/normal') end
      row.native_scalar_fields={}
      for k,v in pairs(hit) do if type(k)=='string' and (type(v)=='string' or type(v)=='boolean' or finite(v)) then row.native_scalar_fields[k]=v end end
    end
  end
  return row
end
local function rayPrechecks(expectations)
  local finitePassed,physicsPassed=true,true
  for _,q in ipairs(c.ray_queries) do
    for _,method in ipairs(c.ray_methods) do
      local worked,row=pcall(rayQuery,q,method)
      if not worked then
        row={kind='ray',id=q.id,method=method,start_m=q.start_m,end_m=q.end_m,arguments=rayArguments(q,method),status='Unknown',error=tostring(row)}
        if method=='physics' then physicsPassed=false else finitePassed=false end
      elseif method=='physics' then
        local e=expectations.physics[q.id]
        local matches=row.hit==e.hit and math.abs(row.distance_m-e.distance_m)<=.03
        if matches and row.hit then matches=close(row.inferred_point_m,{q.start_m[1],q.start_m[2],e.height_m},.03) end
        row.expected_classification=e.classification;row.matched=matches
        row.classification=matches and e.classification or 'Unknown'
        if not matches then physicsPassed=false end
      else
        local e=expectations.finite[q.id];local matches=row.hit==e.hit
        if matches and row.hit then matches=close(row.point_m,{q.start_m[1],q.start_m[2],e.height_m},.03) and close(row.normal,e.normal,.003) end
        row.matched=matches
        if not matches then finitePassed=false end
      end
      obs(row)
    end
  end
  precheck('finite_geometry',finitePassed,40,'Two gameengine modes; actual points/normals and finite hit/miss, not wheel contact')
  precheck('physics_pattern',physicsPassed,20,'Exact evidence-bound controls; four separately classified downward z0 returns, not a universal exception')
  return finitePassed and physicsPassed
end
local function bindingContract()
  local e=c.evidence_binding
  local function hash(v) return type(v)=='string' and #v==64 and not v:find('[^0-9a-f]') end
  return type(e)=='table' and hash(e.receipt_sha256) and hash(e.native_log_sha256)
    and e.receipt_sha256=='a00805c49a0f3285ef28bc7b98dcdc65d43815226a4500f4eef9b6a4f6ab5d41'
    and e.native_log_sha256=='40f566edac1b1adf2e4ec3d03bb740411c60207e90eae96c121d4f0866731cd5'
    and e.package_sha256=='73e756d2a44d77745a150cc94b70bf42230dce06f4d5555413a33e6cdb7f3b0d'
    and e.executable_sha256=='e3d05c05332676aa0b90c869b61002e9ab0aaee020a93611715ae7871a4c929a'
end
-- Installed screenshot.lua: Ctrl+P -> doScreenshot -> tracked full/color job;
-- screenshotAllDone emits extensions.hook('onScreenshotAllDone'). These getters
-- never initiate capture, publish, alter settings or modify any image payload.
local function screenshotJobs()
  if type(screenshot)~='table' or type(screenshot.getScreenshotJobsSnapshotJson)~='function' then error('Installed read-only screenshot job getter unavailable') end
  local jobs=jsonDecode(screenshot.getScreenshotJobsSnapshotJson())
  if type(jobs)~='table' then error('Screenshot job snapshot unavailable') end
  return jobs
end
local function screenshotPath(value)
  if type(value)~='string' or value=='' then return nil end
  local p=value:gsub('\\','/')
  if p:match('^[A-Za-z]:') then p=FS:native2Virtual(value):gsub('\\','/') end
  p=p:gsub('^/','')
  if not p:match('^screenshots/') or p:find('//',1,true) or p:find(':',1,true) then return nil end
  for part in p:gmatch('[^/]+') do if part=='.' or part=='..' then return nil end end
  return p
end
local function screenshotFiles()
  local files={}
  for _,pattern in ipairs({'*.png','*.jpg','*.jpeg'}) do
    local found=FS:findFiles('screenshots/',pattern,-1,true,false)
    if type(found)~='table' then error('Read-only screenshot inventory unavailable') end
    for _,raw in ipairs(found) do
      local path=screenshotPath(raw)
      if not path then error('Screenshot inventory path is outside isolated screenshot VFS') end
      files[path]=true
    end
  end
  return files
end
local function jobIdentity(job) return tostring(job.runId)..':'..tostring(job.id) end
local function cameraReadback()
  local q=core_camera.getQuat()
  return {position_m=vec(core_camera.getPosition()),forward=vec(core_camera.getForward()),quaternion={q.x,q.y,q.z,q.w},fov_deg=core_camera.getFovDeg()}
end
local function cameraMatches(actual,spec)
  return close(actual.position_m,spec.position_m,.1) and close(actual.forward,spec.forward,.003)
    and finite(actual.fov_deg) and actual.fov_deg>=spec.min_fov_deg and actual.fov_deg<=spec.max_fov_deg
    and close(actual.quaternion,actual.quaternion,0) and #actual.quaternion==4
end
local function recordPendingImage()
  if not pending or pending.phase~='await_image' then return end
  local p=pending;local current=cameraReadback()
  if not cameraMatches(current,p.spec) then return stop('Camera moved before image association: '..p.spec.id) end
  local done={}
  for _,job in ipairs(screenshotJobs()) do
    local identity=jobIdentity(job)
    if not p.job_baseline[identity] and job.type=='full' and job.bufferType=='color' then
      if not finite(job.id) or not finite(job.runId) or job.id<=0 or job.runId<=0 then return stop('Invalid native screenshot job identity') end
      if job.phase=='error' or job.result~=nil and job.result~=0 then return stop('Native screenshot job failed') end
      if job.phase=='done' and job.result==0 then done[#done+1]=job end
    end
  end
  if #done>1 then return stop('Ambiguous multiple screenshots for one view') end
  if #done~=1 or frame<=p.ready_frame then return end
  local job=done[1];local raw=screenshotPath(job.filename)
  if not raw then return stop('Native completed screenshot path unavailable/outside screenshot VFS') end
  local candidates={};local lower=raw:lower()
  if lower:match('%.png$') or lower:match('%.jpe?g$') then candidates={raw}
  else
    -- Tracked jobs can initially store the native filename stem; accept only
    -- one actual new file for that exact stem and documented image extensions.
    for _,extension in ipairs({'.png','.jpg','.jpeg'}) do if FS:fileExists(raw..extension) then candidates[#candidates+1]=raw..extension end end
  end
  if #candidates~=1 then return stop('Native screenshot does not resolve to one image file') end
  local path=candidates[1]
  if p.file_baseline[path] or usedImages[path] or not FS:fileExists(path) then return stop('Screenshot is stale/reused/not saved') end
  local stat=FS:stat(path)
  if type(stat)~='table' or not finite(stat.filesize) or stat.filesize<=0 then return stop('Native screenshot bytes unavailable/empty') end
  obs({kind='camera_image',id=p.spec.id,path=path,job_id=job.id,run_id=job.runId,phase=job.phase,result=job.result,
    source='screenshot.getScreenshotJobsSnapshotJson/onScreenshotAllDone',ready_frame=p.ready_frame,saved_frame=frame,
    bytes=stat.filesize,camera=current,native_job_filename=job.filename,
    association='New successful full/color native job and new file; bounded position/forward/FOV since VIEW_READY'})
  usedImages[path]=true;seenViews[p.spec.id]=true;pending=nil
  emit('P35R2_IMAGE_RECORDED',{id=p.spec.id,path=path,message='Image saved and associated. Next view or resume only after all four images.'})
end
function M.start()
  if started or stopped or finished then return stop('Consumed start; no retry') end
  started=true
  local worked,result=pcall(function()
    c=jsonReadFile(contractPath)
    if not c or c.schema~='nsjt-p35r2-integrated-contract/1' or c.mission~=getMissionFilename() or not bindingContract() then error('Wrong mission/evidence-bound contract') end
    if #c.objects~=2410 or #c.materials~=134 or #c.forest_types~=35 or #c.forest_witnesses~=6 or c.static_forest_placements~=69337
      or #c.checkpoints~=11 or #c.views~=4 then error('Incomplete source/world contract') end
    local matrices=0;for _,e in ipairs(c.objects) do if e.rotationMatrix then matrices=matrices+1 end end
    if matrices~=2384 or not sourceContract() then error('Source-derived native transform contract differs') end
    local sourcePassed=snapshot()
    precheck('source_world',sourcePassed,2410,'2384 source-derived bases; materials134, forest69337/types35/witnesses6; one Forest, no TerrainBlock/GroundPlane')
    if not sourcePassed then error('Source/world preservation failed; do not drive') end
    local expectations=rayContract()
    if not expectations then error('Ray expectations/controls not complete and typed') end
    if not rayPrechecks(expectations) then error('Finite geometry or observed physics pattern changed; do not drive') end
    screenshotJobs();screenshotFiles() -- Fail before driving if the required read-only image getters are unavailable.
    local v=player()
    if not v.id or not close(v.position,v.position,0) then error('Player vehicle unavailable') end
    if v.jbeam~=c.vehicle_model or type(v.partConfig)~='string' or v.partConfig:gsub('^/','')~=c.vehicle_configuration then error('Wrong stock vehicle/configuration before start; no retry') end
    initialVehicle=v.id;previousPosition=v.position;previousTime=elapsed
    obs({kind='vehicle',id='initial',vehicle=v,elapsed_s=elapsed})
    emit('P35R2_START_PASSED',{registration_only=true,message='All three separate prechecks passed. Inspect support/vegetation then drive continuously. Rays do not prove wheel contact.'})
    return true
  end)
  if not worked then return stop(result) end
  return result
end
function M.view(id)
  if not started or stopped or finished or pending then return stop('View outside active gate or camera operation pending') end
  if nextCheckpoint<=#c.checkpoints then return stop('Complete continuous traversal before camera views') end
  if requestedViews[id] then return stop('View already consumed; no automatic retry') end
  local required
  for _,e in ipairs(c.views) do if not seenViews[e.id] then required=e.id;break end end
  if id~=required then return stop('View must follow contract order: '..tostring(required)) end
  for _,e in ipairs(c.views) do if e.id==id then
    local q=quatFromDir(vec3(e.forward[1],e.forward[2],e.forward[3]),vec3(0,1,0))
    commands.setFreeCamera()
    cameraReturned=false
    requestedViews[id]=true
    pending={spec=e,rotation=q,requested_frame=frame,applied_frame=frame+2,stable=0,phase='positioning'}
    return
  end end
  return stop('Unknown view ID')
end
function M.resume()
  if not started or stopped or finished or pending then return stop('Camera return outside active gate') end
  if cameraReturned then return stop('Camera return already consumed') end
  for _,e in ipairs(c.views) do if not seenViews[e.id] then return stop('Complete all four associated views before camera return') end end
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
    vehicle_resets=resetEvents,elapsed_s=elapsed,checkpoints=nextCheckpoint-1,physical_acceptance='Unknown until human wheel/contact report'})
  finished=true;emit('P35R2_CAPTURE_COMPLETE',{message='Evidence and four associated saved images collected. Quit normally. Human driving/visual findings still required.'})
end
function M.onScreenshotAllDone()
  if not started or stopped or finished or not pending or pending.phase~='await_image' then return end
  local ok,why=pcall(recordPendingImage)
  if not ok then stop('Screenshot association getter error: '..tostring(why)) end
end
-- Installed core_camera/gameplay modules expose this event; reset remains
-- distinct from position-jump inference and stops even a same-position reset.
function M.onVehicleResetted(id)
  if started and not stopped and not finished and id==initialVehicle then resetEvents=resetEvents+1;stop('Test vehicle reset; no continuous-driving acceptance') end
end
function M.onUpdate(dtReal,dtSim,dtRaw)
  frame=frame+1
  if not started or stopped or finished then return end
  if not finite(dtReal) or dtReal<0 then return stop('Invalid real-time update') end
  elapsed=elapsed+dtReal
  if getMissionFilename()~=c.mission then missionChanges=missionChanges+1;return stop('Mission changed') end
  if pending then
    local p=pending;local e=p.spec
    local worked,why=pcall(function()
      if p.phase=='positioning' then
        if frame==p.applied_frame then
          local x=e.position_m;local q=p.rotation
          core_camera.setPosRot(0,x[1],x[2],x[3],q.x,q.y,q.z,q.w)
        elseif frame>=p.applied_frame+3 then
          local actual=cameraReadback()
          if cameraMatches(actual,e) then
            p.stable=p.stable+1
            if p.stable>=e.stable_readback_frames then
              p.job_baseline={};for _,job in ipairs(screenshotJobs()) do p.job_baseline[jobIdentity(job)]=true end
              p.file_baseline=screenshotFiles();p.phase='await_image';p.ready_frame=frame;p.ready_elapsed_s=elapsed
              actual.kind='camera';actual.id=e.id;actual.applied_frame=p.applied_frame;actual.readback_frame=frame
              actual.source='core_camera.finalCameraData';actual.stable_frames=p.stable
              actual.screenshot_association='Pending new user Ctrl+P native job and saved file';obs(actual)
              emit('P35R2_VIEW_READY',{id=e.id,message='Effective view stable. Close console, press Ctrl+P once, wait P35R2_IMAGE_RECORDED before the next command.'})
            end
          else p.stable=0 end
          if pending and p.phase=='positioning' and frame>p.applied_frame+60 then return stop('Effective camera/FOV readback timeout: '..e.id) end
        end
      elseif p.phase=='await_image' then
        recordPendingImage()
        if pending and elapsed-p.ready_elapsed_s>300 then stop('No associated saved screenshot within five minutes: '..e.id) end
      else stop('Unknown pending camera phase') end
    end)
    if not worked then return stop('Read-only camera/image evidence error: '..tostring(why)) end
    if stopped then return end
  end
  sampleElapsed=sampleElapsed+dtReal
  if sampleElapsed<1 then return end
  sampleElapsed=0
  local v=player()
  if not v.id or not close(v.position,v.position,0) then return stop('Player vehicle lost') end
  if v.id~=initialVehicle then vehicleChanges=vehicleChanges+1;return stop('Vehicle identity changed during traversal') end
  if v.jbeam~=c.vehicle_model or type(v.partConfig)~='string' or v.partConfig:gsub('^/','')~=c.vehicle_configuration then return stop('Stock vehicle configuration changed during traversal') end
  if previousPosition and distance(v.position,previousPosition)>120*(elapsed-previousTime)+20 then jumps=jumps+1;return stop('Large vehicle position jump; no continuous-crossing acceptance') end
  previousPosition=v.position;previousTime=elapsed
  obs({kind='vehicle',id='sample',vehicle=v,elapsed_s=elapsed})
  local q=c.checkpoints[nextCheckpoint]
  if q and distance(v.position,q.position_m)<=q.radius_m then
    obs({kind='checkpoint',id=q.id,position_m=v.position,vehicle_id=v.id,elapsed_s=elapsed,distance_m=distance(v.position,q.position_m)})
    nextCheckpoint=nextCheckpoint+1
    emit('P35R2_PROGRESS',{checkpoint=q.id,completed=nextCheckpoint-1,total=#c.checkpoints})
  end
end
return M
