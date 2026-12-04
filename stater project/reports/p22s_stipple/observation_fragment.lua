-- P2.2S read-only observation helper. No world/camera/material mutations.
local p22sNames = {"nsjt_akina_original_flags","nsjt_akina_visibility_diagnostic","nsjt_akagi_original_flags","nsjt_akagi_visibility_diagnostic","nsjt_SOURCE_CONTROL_akina_original_flags","nsjt_SOURCE_CONTROL_akina_visibility_diagnostic"}
local p22sElapsed, p22sLast, p22sCount, p22sPending = 0, 0, 0, false
local function p22sObserverReset()
  p22sElapsed, p22sLast, p22sCount, p22sPending = 0, 0, 0, true
end
local function p22sVector(v, quaternion)
  if quaternion then return {x=v.x,y=v.y,z=v.z,w=v.w} end
  return {x=v.x,y=v.y,z=v.z}
end
local function p22sObserverUpdate(dtReal)
  if not p22sPending or type(dtReal) ~= "number" or dtReal ~= dtReal or dtReal < 0 or dtReal == math.huge then return end
  p22sElapsed = p22sElapsed + dtReal
  if p22sElapsed < 3 or p22sElapsed-p22sLast < 1.0 then return end
  p22sLast = p22sElapsed
  p22sCount = p22sCount + 1
  local r = {status="Observed",schema="nsjt-view-1",sample=p22sCount,
    elapsedRealSeconds=p22sElapsed,activeNativeDetail="Unknown: no supported world-instance getter established"}
  local cameraPos
  local ok,err = pcall(function()
    assert(core_camera,"camera unavailable")
    cameraPos = core_camera.getPosition()
    r.cameraPositionM = p22sVector(cameraPos)
    r.cameraRotationQuat = p22sVector(core_camera.getQuat(),true)
    r.cameraFovDegrees = core_camera.getFovDeg()
    r.cameraMode = core_camera.getActiveCamName(0)
    local canvas = scenetree.findObject("Canvas")
    if canvas and canvas.getWindowClientSizeXY then
      local w,h = canvas:getWindowClientSizeXY()
      r.windowClientPixels = {width=w,height=h}
    end
  end)
  if not ok then r.cameraInspectionError=tostring(err) end
  r.targets={}
  for _,name in ipairs(p22sNames) do
    local t={name=name,activeNativeDetail="Unknown"}
    local targetOk,targetErr=pcall(function()
      local o=assert(scenetree.findObject(name),"missing target")
      t.shapeName=o:getField("shapeName",0)
      t.configuredForceDetail=o:getField("forceDetail",0)
      t.useInstanceRenderData=o:getField("useInstanceRenderData",0)
      t.instanceColor=o:getField("instanceColor",0)
      t.skin=o:getField("skin",0)
      t.objectOriginM=p22sVector(o:getPosition())
      local box=o:getWorldBox()
      local center=box:getCenter()
      t.worldBoundsM={minimum=p22sVector(box.minExtents),maximum=p22sVector(box.maxExtents)}
      t.worldBoundsCenterM=p22sVector(center)
      if cameraPos then t.cameraToBoundsCenterM=(cameraPos-center):length() end
    end)
    if not targetOk then t.inspectionError=tostring(targetErr) end
    table.insert(r.targets,t)
  end
  log("I","P22S_VIEW",jsonEncode(r))
  if p22sCount >= 300 then p22sPending=false end
end
