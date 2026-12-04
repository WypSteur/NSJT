-- Read-only comparison. No editor, camera, vehicle, material or collision writes.
local M = {}
local consumed = false
local function emit(marker,row) log('I','P35RR',marker..'|'..jsonEncode(row)) end
local function obs(row) emit('P35RR_OBSERVATION',row) end
local function finite(n) return type(n)=='number' and n==n and math.abs(n)~=math.huge end
local function vec(v) return {v.x,v.y,v.z} end
local function vector(t)
  return type(t)=='table' and #t==3 and finite(t[1]) and finite(t[2]) and finite(t[3])
end
local function stop(reason) emit('P35RR_STOP',{reason=tostring(reason)});return false end
local function readObject(e)
  local o=scenetree.findObject(e.id)
  local row={kind='object',id=e.id,found=o~=nil}
  if o then
    row.class=o:getClassName();row.shapeName=o:getField('shapeName',0)
    row.collisionType=o:getField('collisionType',0)
    row.position_m=vec(o:getPosition());row.scale=vec(o:getScale())
    row.columns={};local t=o:getTransform()
    for i=0,2 do row.columns[#row.columns+1]=vec(t:getColumn(i)) end
    local b=o:getWorldBox();row.bounds={min=vec(b.minExtents),max=vec(b.maxExtents)}
  end
  return row
end
local function query(q,method)
  local a,b=vec3(q.start_m[1],q.start_m[2],q.start_m[3]),vec3(q.end_m[1],q.end_m[2],q.end_m[3])
  local r={kind='ray',id=q.id,method=method,start_m=q.start_m,end_m=q.end_m,status='Observed'}
  if method=='physics' then
    local d=castRayStatic(a,(b-a):normalized(),10)
    if not finite(d) or d<0 or d>10.001 then error('Invalid physics distance') end
    r.distance_m=d;r.hit=d<9.999
  else
    -- Installed ge_utils.lua wrapper; nil is a legitimate miss, not an API error.
    local hit=castRay(a,b,false,method=='game_render')
    r.hit=hit~=nil and hit~=false
    if r.hit then
      r.point_m=vec(hit.pt);r.normal=vec(hit.norm)
      if not vector(r.point_m) or not vector(r.normal) then error('Invalid native point/normal') end
      r.native_scalar_fields={}
      for k,v in pairs(hit) do
        if type(k)=='string' and (type(v)=='string' or type(v)=='boolean' or finite(v)) then r.native_scalar_fields[k]=v end
      end
    end
  end
  return r
end
function M.capture()
  if consumed then return stop('Consumed capture; no retry') end
  consumed=true
  local ok,result=pcall(function()
    local c=jsonReadFile('/lua/ge/extensions/nsjtP35RRays.contract.json')
    if not c or c.schema~='nsjt-p35rr-ray-comparison/1' or c.mission~=getMissionFilename()
      or type(c.queries)~='table' or #c.queries~=20 or type(c.objects)~='table' or #c.objects~=3 then error('Wrong mission/contract') end
    for _,q in ipairs(c.queries) do
      if type(q.id)~='string' or not vector(q.start_m) or not vector(q.end_m) then error('Invalid finite query') end
      local delta=vec3(q.end_m[1]-q.start_m[1],q.end_m[2]-q.start_m[2],q.end_m[3]-q.start_m[3])
      if math.abs(delta:length()-10)>0.000001 then error('Only bounded ten-metre queries permitted') end
    end
    emit('P35RR_BEGIN',{schema=c.schema,read_only=true})
    obs({kind='context',mission=getMissionFilename(),forest_managers=#(scenetree.findClassObjects('Forest') or {}),
      terrain_blocks=#(scenetree.findClassObjects('TerrainBlock') or {}),ground_planes=#(scenetree.findClassObjects('GroundPlane') or {})})
    for _,e in ipairs(c.objects) do obs(readObject(e)) end
    local complete=true
    for _,q in ipairs(c.queries) do
      for _,method in ipairs({'physics','game_collision','game_render'}) do
        local worked,row=pcall(query,q,method)
        if worked then obs(row) else
          obs({kind='ray',id=q.id,method=method,start_m=q.start_m,end_m=q.end_m,status='Unknown',error=tostring(row)})
          complete=false
        end
      end
    end
    if not complete then error('One or more supported ray reads unavailable; preserve observations') end
    emit('P35RR_CAPTURE_COMPLETE',{queries=20,methods=3,driving='Not tested',cause='Unknown pending review'})
    return true
  end)
  if not ok then return stop(result) end
  return result
end
return M
