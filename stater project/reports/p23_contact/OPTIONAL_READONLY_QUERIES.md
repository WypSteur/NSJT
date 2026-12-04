# Optional source-supported queries — unexecuted

Do not run unless separately included in the reviewed human runtime scope. Ordinary spawn logs plus selector screenshot are preferred. No new launch arguments, external command listener, editor or new package required. These commands only read loaded objects and write log observations; actual availability/output remains unverified until run.

GE context: actual stock vehicle and PC path. Installed usage: `core/vehicles.lua:939–962` and `extensions/mcp/tools/telemetry.lua:55–68`.

```lua
local v=be:getPlayerVehicle(0); if v then log("I","P23_VEHICLE",jsonEncode({model=v:getJBeamFilename(),partConfig=v.partConfig})) end
```

GE context: registration/alias metadata only, not tire material choice. Installed `core/environment.lua:1646–1658` constructs this table. This does not call dumpGroundModels (which writes a file).

```lua
for _,n in ipairs({"ASPHALT_OLD","CONCRETE"}) do local g=core_environment.groundModels[n]; log("I","P23_GROUND_REGISTRATION",jsonEncode({name=n,exists=g~=nil,isAlias=g and g.isAlias,parent=g and g.parent,collisiontype=g and g.cdata and tonumber(g.cdata.collisiontype)})) end
```

Active vehicle Lua context only: one wheel-category snapshot after settling. Read-only fields are refreshed in `lua/vehicle/wheels.lua:374`; no update function/setter invoked. The command uses local output variables and does not alter any wheel. Category IDs cannot distinguish ASPHALT_OLD from CONCRETE. Nonnegative IDs without observed support/downforce are insufficient contact proof; a single snapshot does not prove rolling or all surface regions. Values are raw engine observations; do not assign unverified units/precision to them.

```lua
local r={}; for i,w in pairs(wheels.wheels) do r[#r+1]={wheelId=i,name=w.name,contactMaterialID1=w.contactMaterialID1,contactMaterialID2=w.contactMaterialID2,contactDepth=w.contactDepth,downForceRaw=w.downForceRaw} end; log("I","P23_WHEEL_CONTACT",jsonEncode(r))
```

No command is needed for the presently proposed minimum three-start procedure. If UI/API behavior is unclear, omit optional telemetry and retain actual named tire ground-model selection as Unknown rather than improvise commands.
