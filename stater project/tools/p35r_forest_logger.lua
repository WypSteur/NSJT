-- Observation only. No Forest/editor mutation, camera or vehicle movement.
-- Installed forestEditor.lua demonstrates getData/getItems/getTransform/
-- getColumn4F/getPosition/getScale/getKey/getUid/getData():getID().
local M = {}
local consumed = false
local function vector(v) return {v.x,v.y,v.z} end
local function distance(a,b)
  return math.sqrt((a.x-b[1])^2+(a.y-b[2])^2+(a.z-b[3])^2)
end
local function emit(marker,row) log('I','P35R_FOREST',marker..'|'..jsonEncode(row)) end
function M.capture()
  if consumed then emit('P35R_FOREST_STOP',{reason='Capture consumed; no retry'});return end
  consumed=true
  local ok,err=pcall(function()
    local c=jsonReadFile('/lua/ge/extensions/nsjtP35rForest.contract.json')
    if not c or c.schema~='nsjt-p35r-forest-witness/1' or getMissionFilename()~=c.mission then error('Wrong mission/contract') end
    local forests=scenetree.findClassObjects('Forest') or {}
    if #forests~=1 then error('Expected exactly one Forest') end
    local forest=scenetree.findObject(forests[1]);local items=forest:getData():getItems()
    local captured=0
    for _,w in ipairs(c.witnesses) do
      local definition=scenetree.findObject(w.canonical_type)
      if not definition then error('Missing canonical ForestItemData') end
      for _,e in ipairs(w.variants) do
        local matches={}
        for _,item in ipairs(items) do
          if item:getData():getID()==definition:getID() and distance(item:getPosition(),e.record.pos)<0.02 then matches[#matches+1]=item end
        end
        local row={id=e.id,canonical_type=w.canonical_type,found=#matches==1,matches=#matches}
        if #matches==1 then
          local item=matches[1];local transform=item:getTransform();row.columns={}
          for i=0,2 do row.columns[#row.columns+1]=vector(transform:getColumn4F(i)) end
          row.position=vector(item:getPosition());row.scale=item:getScale();row.key=item:getKey();row.uid=item:getUid()
          row.native_data_id=item:getData():getID();row.shapeFile=tostring(item:getData():getShapeFile())
          captured=captured+1
        end
        emit('P35R_FOREST_OBSERVATION',row)
      end
    end
    emit('P35R_FOREST_CAPTURE_COMPLETE',{captured=captured,total_items=#items,mission=getMissionFilename(),message='Capture complete. Quit normally; do not drive or retry.'})
  end)
  if not ok then emit('P35R_FOREST_STOP',{reason=tostring(err),message='Quit normally; no retry.'}) end
end
return M
