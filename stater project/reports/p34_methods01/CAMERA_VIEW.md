# Optional manual camera view helper

2026-11-25. **Observed:** exact installed Lua API definitions/consumers support the sequence below. Hash-pinned source excerpts are in `camera_view.local.json`. **Proposed:** include a manually invoked `view(name)` helper in the bounded diagnostic runtime scope. No runtime calls were executed by this investigation. Earlier frozen methods evidence remains unchanged.

`lua/ge/server/commands.lua:40–45` defines `commands.setFreeCamera(player)`; omitted player selects the main view, sets its context camera to `free`, resets that camera, and emits the camera-toggled hook. `lua/ge/extensions/core/camera.lua:1761–1766` defines `core_camera.setPosRot(pid,px,py,pz,rx,ry,rz,rw)`; it returns immediately unless the selected camera is already free, then sets its position and quaternion. `core/snapshot.lua:8–9` uses the exact sequence `commands.setFreeCamera()` then `core_camera.setPosRot(0,...)`.

`freeroam/bigMapMode.lua:21,256` defines `yVector=vec3(0,1,0)` and constructs a downward-looking rotation with `quatFromDir(vec3(0,0,-1),yVector)`. `lua/common/mathlib.lua:1159–1163` defines `quatFromDir(dir,up)` returning a Lua quaternion with numeric x/y/z/w components. Using worldY as the upward screen direction avoids the collinear down/worldZ case.

For the four exact whitelisted terrain names, choose that tile's pinned `rotated_only` query XY point from `footprint_points.local.json`, take its existing `plane_Z_hypothesis_m`, and use a fixed40m camera altitude above that hypothesis. This points at the discriminating lower-edge fringe on either control or rotated tile without a12km manual flight. It does not validate that the hypothesized plane is visible or correctly rendered.

```lua
-- Executable shape only: root binds the four exact names and pinned query records.
-- This helper is manual-only and must be included explicitly in approved runtime scope.
local function view(name)
  local p = pinnedCameraPoints[name]
  if not p then return false, 'Unknown diagnostic camera view name' end
  -- p is a prevalidated fixed record; no arbitrary coordinate/height arguments.
  local q = quatFromDir(vec3(0,0,-1), vec3(0,1,0))
  commands.setFreeCamera()
  core_camera.setPosRot(0, p.x, p.y, p.planeZ + 40, q.x, q.y, q.z, q.w)
  return true
end
```

This is a **camera-only setter**, not part of the read-only getter claim: it changes view state and emits standard camera hooks. It must never run automatically on logger load, tick or evidence collection. The root runtime gate must explicitly include its bounded manual use. Do not add vehicle movement, object or terrain setters, FOV changes, mission switches, arbitrary coordinates, scene persistence or editor saving. Manual visual observations should be recorded separately from getter/ray evidence; successful setter return does not prove a rendered terrain footprint.
