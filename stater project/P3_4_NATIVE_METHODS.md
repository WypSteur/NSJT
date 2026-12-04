# P3.4 native diagnostic: method evidence and limits

2026-11-25. **Observed:** offline read-only inspection of installed 0.40.6 Lua consumers and immutable Akina/Akagi source records. **Proposed:** the logger and four-terrain fixture described here. **Unknown:** all new native results; rotated-world release remains blocked. Nothing here authorizes staging, launch, profile changes or source normalization.

Reproducible evidence is in `reports/p34_methods01/methods.local.json`; exact mathematical points and four positions are in `footprint_points.local.json`. The collector is `reports/p34_methods01/collect_methods.py`. It reads source ZIPs only during preparation; the eventual diagnostic must resolve retained canonical resources inside its own level and have no original-ZIP runtime dependency. No third-party payload was copied into these reports.

## Smallest supported read-only logger

Installed executable SHA-256 remains `e3d05c05332676aa0b90c869b61002e9ab0aaee020a93611715ae7871a4c929a`. The evidence JSON hashes every cited installed Lua file and preserves numbered excerpts. All installed files already cited by `transform_contracts03.local.json` were rechecked byte-identical, including the headless converter fallback described below. Installed Lua consumer evidence establishes the encountered signatures, not the private native implementation.

| Read | Installed 0.40.6 consumer | Proposed diagnostic use |
|---|---|---|
| `scenetree.findObject(exactName)` | `core/terrain.lua:14` | Select each uniquely named fixture terrain/witness directly; verify class/name/id. Never spatially select through the global terrain helper. |
| `tb:getHeight(vec3(x,y,0))` | `core/terrain.lua:25`; `editor/terrainEditor.lua:3066` | Preserve raw return type/value or error per point. The editor subtracts terrain position Z when converting world height to local height. Do not subtract Z in the raw diagnostic field. |
| `tb:getNormal(vec3(x,y,0),true,true)` | `core/terrain.lua:31` | Record raw vector or error. Boolean argument semantics are not inferred. A flat plane's normal cannot distinguish yaw. |
| `obj:getPosition()`, `obj:getTransform():getColumn(0..3)`, `obj:getScale()` | `editor/api/object.lua:148–149`; `util/tileBake.lua:60–63,78` | Capture all columns without setters or normalizing/rounding; separately capture scale because it is not generally folded into the scene transform. `getColumn(3)` is used as position. `tileBake` explicitly handles TSStatic transforms. SFXEmitter/SFXSpace inherited-method availability remains a class-qualified native observation: `pcall` every read and retain errors. |
| `tb:getWorldBox():getCenter()`, `:getExtents()`; `.minExtents`, `.maxExtents` | `editor/roadArchitect/terraform.lua:310–311`; `gameplay/util/routeGenerator.lua:831–832` | Capture actual AABB, compare to all four mathematically transformed footprint corners. Getter agreement does not independently establish renderer culling. |
| `tb:getSquareSize()`, `tb:getWorldBlockSize()` | `editor/masterSpline/autoRoadGen.lua:192`; `ui/uiNavi.lua:359` | Optional direct size evidence. Keep serialized squareSize14 and maxHeight0 separately. |
| `tb:getMaterials()` | `editor/terrainEditor.lua:912–925` | Returns material objects, not names. Iterate objects; capture names/ids and existing selected canonical ground/material fields using the bounded historical logger's read-only methods. No `getOrCreatePersistentID`: that installed editor call may assign an ID. No material setter. |
| `castRayStatic(start,vec3(0,0,-1),length)` | `util/screenshotCreator/vehicleSetup.lua:32–35,55–57`; `ge/spawn.lua:193–197` | Distance-only world static geometry query. Start100m above hypothesized plane and length200m for each point. Keep raw result; for a numeric finite return classify hit only if `0 <= d < length`, then inferred hitZ=`start.z-d`. `d >= length` is the installed unobstructed/no-nearer-hit convention, not a claim that the native no-hit sentinel must equal length. Nil/non-numeric/negative/nonfinite/error is Unknown, never an automatic no-hit. No object id, normal, material or ground model is returned by this API. |

Minimal implementation must wrap each independent getter in `pcall`, preserve error text and raw return category, and explicitly encode nil/nonfinite values rather than let JSON silently erase them. No getter failure, missing object or unexpected class may be converted to a pass. A geometry ray is not tire contact or a proof of ground model. Fixture collision contamination must be excluded statically: no unrelated TSStatic, witness mesh, invisible support, vehicle or ground plane may intersect any vertical ray column. Object-less static hits can only be attributed through this bounded scene isolation.

**Observed multi-terrain hazard:** `core/terrain.lua:9–25` caches the first discovered terrain. Its height/normal helpers do not choose the correct tile by world coordinates. Direct named terrain reads are mandatory; global-helper disagreement may be recorded separately, never classified as terrain collision failure.

## Grid conversion: exact signature, optional follow-up only

The installed `editor/roadArchitect/terraform.lua:24–34` directly constructs `TerrainEditor()` when no converter is present. Its lines323–324 use `te:worldToGridByPoint2I(worldVec, outputPoint2I, tb)`; the output `Point2I` is mutated. Line339 uses `te:gridToWorldByPoint2I(Point2I(gX,gY),tb)` and reads the returned world vector. These are converter methods taking an explicit TerrainBlock, not direct TerrainBlock methods. Installed native converter internals and their yaw behavior are Unknown. Do not invent `tb:worldToGrid` or `tb:localToWorld` methods.

The root diagnostic deliberately does **not** instantiate TerrainEditor in its first bounded logger: direct height/normal, transforms, AABB and geometry rays answer the immediate footprint disagreement question without it. The converter signatures are preserved here for a separately scoped follow-up if results require them. Offline local/world expectations use exact matrix multiplication and inversion; they are mathematical expectations, not native conversion measurements.

## Four separated source-terrain instances

**Observed source:** both originals serialize the same196,625byte terrain payload, SHA-256 `cec7446f08428f7dd5fb1bb06ccbfe4d0630c104f7e757ab3b519cef80a11104`: v9,256×256, all65,536height samples16384, all65,536layer bytes0, one `ASPHALT` name. Both scene records have squareSize14, maxHeight0 and original diagonal matrix `[0.999999881,0,0,0,0.999999821,0,0,0,0.999999881]`. Their authored positions are `[-752.116699,3202.08301,0]` and `[-752.116699,3202.08301,-155]`. Do not orthonormalize the source diagonal, replace maxHeight, resample the payload, add a terrain scale or infer actual native zero-height behavior from serialized data alone.

The exact selected placement file is `D:/NotSoJapanToge_Geodata/p33/engineering03/haruna_akagi_3_7500_3301/placements.json`, pinned by the evidence JSON. P33 Akina yaw is−0.2147142705823267° and translation `[-9440.535050117756,49.0582584380536,0]`; Akagi yaw is−0.7209316360563326° and translation `[-1937.9754357450165,2682.166562877188,688.008350025001]`. Both source anchors are[0,0], scale1.

For rotated cases: `position = R_yaw * sourcePosition + P33translation`, `matrix = R_yaw * sourceMatrix`. For reference cases: `position = sourcePosition + P33translation + [0,12000,0]`, `matrix = sourceMatrix`. Thus the references isolate yaw and receive one explicitly labelled temporary12km translation. Rotated positions receive no laboratory offset. This is a diagnostic fixture, not an approved world layout.

| Instance | Terrain position XYZ metres |
|---|---|
| Akina reference | `[-10192.651749117756,15251.141268438054,0]` |
| Akina P33 | `[-10180.646782888256,3253.9373130765844,0]` |
| Akagi reference | `[-2690.0921347450167,17884.24957287719,533.008350025001]` |
| Akagi P33 | `[-2649.7430320559943,5893.4594521488925,533.008350025001]` |

**Verified analytically:** the minimum pairwise nominal3584m-square transformed AABB gap is3918.5600408687396m. No reference/rotated terrain overlaps another. The JSON records all six gaps and each exact corner-derived AABB; native bounds remain to be observed.

## Discriminating footprint queries

For each stage let `A` be the exact source XY matrix and `B=R_yaw*A`. Set `u=0.9*255*14=3213m`, `d=abs(sin(yaw))*u/2`. At each terrain origin P use four world XY offsets:

1. `B*[u/2,u/2]`: inside both possible footprints.
2. `B*[u,d]`: inside rotated footprint, outside unrotated footprint below its lower edge.
3. `A*[d,u]`: inside unrotated footprint, outside rotated footprint beyond its left edge.
4. `[-100,-100]`: outside both.

All four points are captured for every tile (16total). Membership is verified using the exact inverse of both matrices, never an assumed identity source matrix. The exclusive inside/outside margins are6.0203m for Akina and20.2135m for Akagi, each greater than2m. Using lower/left exclusion avoids dependence on the native far-edge convention (255versus256cells); points lie comfortably inside both candidate far-edge spans. Expected zero-yaw and yaw memberships invert at the two exclusive points; expected interior/empty controls validate query attribution.

At exact Akina P33 origin the rotated-only XY point is `[-6967.647165315819,3247.9169731321563]`, unrotated-only is `[-10174.626485578132,6466.936737949584]`. At exact Akagi P33 origin they are `[563.2565755148626,5873.2443903541225]` and `[-2629.5295715765947,9106.458877021892]`. The JSON supplies all16world points, both inverse-local coordinates, expected membership, Zhypothesis and ray segment.

Outside-domain terrain height/normal methods may clamp, wrap, extrapolate, return nil or otherwise differ from collision. Their return semantics are not proved by the installed Lua consumers. Preserve raw values at both outside controls; a zero or finite height alone is never a valid-footprint indicator. A flat interior height, flat normal or populated rotation field cannot distinguish yaw.

## Omitted-field witnesses and remaining boundaries

Exact source-qualified records are in `methods.local.json`, including original member/line and full authored fields. Smallest witness set: one omitted-position-and-rotation TSStatic per stage (Akina exported line5; Akagi exported line676), each stage's `Rain_Sound` (position present, rotation absent) and `thndr_rain` (position+rotation absent), and all three Akagi SFXSpace records (rotation absent, authored position `[1971.37964,1048.81726,194.596344]`, scale `[4000,5000,1000]`). Source controllers do not execute. Preserve absent attributes at registration and report omissions alongside measured class-qualified effective columns. Identity/zero are hypotheses to observe, never fields to inject into these witnesses. Renames, resource identity rewrites, persistent-ID collision handling and any inert-audio overrides must have an explicit derivative ledger; no constructor conclusion extends beyond the captured class/fields/engine version.

The originals have uniform height and one uniform material layer; they can discriminate footprint rotation, native Z, sample/collision disagreement and material attachment identity. They cannot demonstrate asymmetric height/layer or texture-orientation correctness. Material/layer orientation, actual rendering/culling and native tire ground association stay Unknown until separate suitable evidence exists. A project-authored asymmetric terrain could diagnose those paths but cannot replace source-terrain acceptance. No arbitrary scene getter closes all these subsystems.

## Executed verification

`& 'D:/NotSoJapanToge_Tools/p32_geo_env/Scripts/python.exe' -B reports/p34_methods01/collect_methods.py`

Exit0. The collector required every selected installed call site, parsed both actual source terrains through the established v9 parser, checked each archive hash before/after, asserted all16inverse-matrix memberships and all six strictly separated AABBs, and wrote deterministic JSON evidence. A repeat produces identical bytes or refuses changed evidence. This is static evidence verification, not a native pass.
