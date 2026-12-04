-- Bounded read-only snippet for root integration into the guarded source logger.
-- Does NOT load the editor, create objects, register tracks, play sounds or write fields.
-- Call only after root's mission/source-terrain guards pass. Not an autorun extension.
local function guardedRead(call)
  local ok, value = pcall(call)
  if ok then return {status='Observed', value=value} end
  return {status='Unknown', reason=tostring(value)}
end

local function keysOnly(metadata)
  local result = {}
  for key, value in pairs(metadata or {}) do
    -- Native reflection metadata can contain userdata; log only scalar provenance.
    local name = type(key) == 'string' and key or nil
    if name then
      local item = {name=name}
      if type(value) == 'table' then
        for _, prop in ipairs({'type', 'groupName', 'elementCount'}) do
          local v = value[prop]
          if type(v) == 'string' or type(v) == 'number' or type(v) == 'boolean' then item[prop]=v end
        end
      end
      result[#result+1] = item
    end
  end
  table.sort(result, function(a,b) return a.name < b.name end)
  return result
end

local function inspectEnvironment()
  local result = {status='Read-only observations, not effective-render proof', clouds={}, airplanes={status='Unknown'}}
  for _, name in ipairs({'clouds1', 'testclouds1', 'CloudLayer_1'}) do
    local row = {sourceName=name}
    local object = scenetree.findObject(name)
    row.found = object ~= nil
    if object then
      row.class = guardedRead(function() return object:getClassName() end)
      if row.class.value == 'CloudLayer' then
        -- Both read interfaces have installed usage; availability remains per-object observed.
        row.staticFields = guardedRead(function() return keysOnly(object:getFields()) end)
        row.editorFields = guardedRead(function() return keysOnly(object:getFieldsForEditor()) end)
        row.dynamicFields = guardedRead(function()
          local names = object:getDynamicFields() or {}
          local copy = {}
          for _, v in ipairs(names) do if type(v)=='string' then copy[#copy+1]=v end end
          table.sort(copy)
          return copy
        end)
        row.fields = {}
        for _, field in ipairs({'cubemap0', 'cloneOrigin', 'texture', 'coverage', 'height', 'windSpeed'}) do
          row.fields[field] = guardedRead(function() return object:getField(field, 0) end)
        end
      else
        row.status='Unknown: expected source CloudLayer class mismatch'
      end
    end
    result.clouds[#result.clouds+1] = row
  end
  result.airplanes = guardedRead(function()
    local set = Sim.getSFXTrackSet()
    local count = set:getCount()
    if type(count)~='number' or count<0 or count>20000 or count~=math.floor(count) then
      return {status='Unknown', reason='Track-set count outside bounded enumeration', count=count}
    end
    local matches = {}
    for i=0,count-1 do
      local object = Sim.upcast(set:getObject(i))
      if object and object:getName() == 'event:>Ambient>3D Shared>Airplanes' then
        matches[#matches+1] = {name=object:getName(), class=object:getClassName(),
          id=object:getId(), description=object:getField('description','')}
      end
    end
    return {status=#matches==1 and 'Observed exact registered track' or 'Unknown',
      count=count, exactMatches=matches, provesAudiblePlayback=false, provesEmitterBinding=false}
  end)
  return result
end

return inspectEnvironment
