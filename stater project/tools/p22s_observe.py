"""Generate bounded read-only camera/target observations; never launch or stage.

The installed camera.lua getters and objectScreenSizeViz.lua bounding-box reader
are the API evidence. No world-instance current-LOD getter is established.
"""
import json
import math
import re


def lua_fragment(names, interval_s=1.0, max_samples=300):
    """Return local p22sObserverReset/Update helpers for an existing mainLevel.lua.

    Call Reset from onClientStartMission and Update(dtReal) from onUpdate. The
    fragment does not install hooks or replace its caller's material inspection.
    It emits P22S_VIEW JSON log records, at most once per real-time callback and
    at most max_samples records. Active native detail remains explicitly Unknown.
    """
    if isinstance(names, (str, bytes)):
        raise ValueError('Pass a collection of literal scene names')
    names = list(names)
    if (not names or len(names) > 24 or len(set(names)) != len(names)
            or any(not isinstance(n, str) or not re.fullmatch(r'[A-Za-z_][A-Za-z0-9_]{0,159}', n) for n in names)):
        raise ValueError('Use 1..24 distinct literal scene names')
    if (isinstance(interval_s, bool) or not isinstance(interval_s, (int, float))
            or not math.isfinite(interval_s) or not 0.5 <= interval_s <= 10):
        raise ValueError('Observation interval must be 0.5..10 seconds')
    if type(max_samples) is not int or not 1 <= max_samples <= 600:
        raise ValueError('Use 1..600 samples')
    encoded = '{' + ','.join(json.dumps(n) for n in names) + '}'
    return _LUA.replace('__NAMES__', encoded).replace('__INTERVAL__', repr(float(interval_s))).replace('__LIMIT__', str(max_samples))


_LUA = '''-- P2.2S read-only observation helper. No world/camera/material mutations.
local p22sNames = __NAMES__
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
  if p22sElapsed < 3 or p22sElapsed-p22sLast < __INTERVAL__ then return end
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
  if p22sCount >= __LIMIT__ then p22sPending=false end
end
'''


def distance_to_center(camera, minimum, maximum):
    """Reference metric for checking emitted native bbox-center distances."""
    vectors = (camera, minimum, maximum)
    if any(len(v) != 3 or any(not math.isfinite(float(x)) for x in v) for v in vectors):
        raise ValueError('Finite three-dimensional coordinates required')
    if any(a > b for a, b in zip(minimum, maximum)):
        raise ValueError('Inverted bounds')
    return math.dist(camera, [(a+b)/2 for a, b in zip(minimum, maximum)])
