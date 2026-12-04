# P3.5R — Forest orientation contract and bounded native witness

2026-11-27. **Native convention Unknown. A focused new observation is necessary before the complete corrected world can be declared ready.** No native staging or launch is authorized by this document. No source tree has been removed, moved or thinned.

## Evidence boundary

Observed: the failed P35I capture establishes scene-object column triplets, but contains no per-item Forest native bases. All69,337 serialized forest positions meet the intended rigid placement; this does not establish item orientation.

Installed `lua/ge/extensions/core/forest.lua` implements `getForestObject()` using the native Forest class. Installed `editor/forestEditor.lua` consumes Forest `getData()`, ForestData `getItems()`, and item `getPosition()`, `getScale()`, `getTransform()`, `getKey()`, `getUid()`, `getData():getID()` and `getData():getShapeFile()`. Its transform path uses `getColumn4F()`. These support read-only observation without opening the editor. Its `saveForest()` call delegates serialization into native code; no available Lua loader/serializer establishes the on-disk matrix order.

The official [Forest format reference](https://documentation.beamng.com/modding/levels/level_formats/forest/) specifies world XYZ positions, nine rotation numbers, uniform scale and typed managed definitions. It does **not** specify row-versus-column storage. Therefore neither the documented format nor the TSStatic result closes the Forest convention.

## Implemented witness

`tools/p35r_forest.py`, `tools/p35r_forest_logger.lua` and `tests/test_p35r_forest.py` implement a small source-reference-versus-candidate fixture. Fresh final preparation:

- `D:\NotSoJapanToge_Geodata\p35r\forest05\nsjt_p35r_forest.zip`
- SHA-256 `8a175a97c226eedc30cd1a301ddac22334ab83556458c2fab51c2f15a2ec6e9c`; 6,961,968 bytes.
- Six actual asymmetric source instances; three per stage, six types,18 total native items.
- Fifty-two canonical resource records,65 ZIP members. Source-equivalent mesh/material/texture payloads are reused byte-for-byte through dependency closure; no original ZIP is needed at runtime.
- One Forest, no TerrainBlock, no original road, no original CK controller. Accepted source illumination is retained. A clearly labelled isolated12×12m project-owned pad at `[10000,-10000,100]` supports only the stationary default vehicle. Only this generated diagnostic instance has scale `[6,6,1]`; its original2×2m project-authored DAE payload remains unchanged. All original stage scales remain unchanged. It cannot mask road-contact failures because no road-contact test occurs here.
- The existing level identifier remains `not_so_japan_toge`; this is a temporary observation fixture in a fresh profile, not a second production region or transition system.
- The selector thumbnail is an unchanged accepted source illustration, not a preview of the witness layout.
- Earlier `forest01` through `forest04` are retained as development artifacts, not the package proposed for native use.

Each source identity is archive SHA +member +one-based line +exact source-row SHA, recorded with complete source fields in `forest05/manifest.json`.

| Witness | Original type prefix | Source line | Source scale |
|---|---|---:|---:|
| akina_1 | sm_akina_day_dry_tree_000 | 3 | 1 |
| akina_2 | sm_akina_dry_bunaa_001 | 1 | 1.19220531 |
| akina_3 | sm_akina_dry_bush_crowd_00 | 1 | 1 |
| akagi_4 | sm_akagi_dry_treea01_00 | 1 | 1.11120331 |
| akagi_5 | sm_akagi_dry_busha_00 | 1 | 1.14829564 |
| akagi_6 | sm_akagi_dry_bushc_00 | 1 | 0.720108628 |

Both upright yaw trees and tilted bush bases are included. The decision relies on numeric native bases, not tree appearance or counts alone.

For each original `S=reshape(rotationMatrix,3,3)`:

1. **Reference:** exact original position and nine original numbers; only the already accepted canonical type alias differs.
2. **Column hypothesis:** encode `S @ R.T`, using the frozen P33 stage XYZ/yaw.
3. **Row hypothesis:** encode `R @ S`, with the same yaw and an explicitly labelled diagnostic-only +100mX separation to permit unambiguous lookup. This is not a change to an original production placement.

All other serialized fields—including authored uniform scale and ctxid—remain exactly equal. No production Forest converter is promoted from these competing hypotheses.

## Read-only observation and acceptance

The packaged helper and contract live in `/lua/ge/extensions/`. Once a separately authorized native session loads the clearly named witness fixture, the only GE Lua command is:

```lua
extensions.load('nsjtP35rForest'); extensions.nsjtP35rForest.capture()
```

The logger matches items by actual native data-block ID and position. It records raw native bases, item positions/scales, keys/uids, type identity and actual shape path. It emits exactly18 observations and then **`P35R_FOREST_CAPTURE_COMPLETE`**. That means the capture finished; quit normally and let the wrapper collect. It does not mean the orientation test Passed. On **`P35R_FOREST_STOP`**, quit normally immediately, with no retry. No driving, editor, camera relocation, source mutation or material mutation is needed.

The collector first compares the **native source reference** against both `S` and `S.T`. It explicitly accounts for either separate uniform scale or the same authored scale present in the raw native basis. It does not normalize away authored precision or silently choose the scene convention. For each candidate it independently predicts `R @ native_reference_basis`; the correct hypothesis must match and the competing hypothesis must fail. All six source identities must agree on one convention. Missing, ambiguous, nonfinite, wrong-type, wrong-scale, wrong-position, mixed-convention or incomplete captures yield **Unknown**, never Passed.

The raw matrices and scale-mode matches remain in results, including ambiguity between equivalent scale modes when authored scale is1. This ambiguity does not become a false row/column acceptance.

## Static verification

Ten tests pass. Actual source rows, canonical dependencies, cooked DDS aliases and byte-preserved payloads are checked; full in-memory package rebuilding is byte-identical. Negative tests reject absent/ambiguous items, wrong scale/type/position, nonfinite data, double yaw, shared candidate bases and incomplete completion markers. Nonzero anchors and placement validation are covered.

```powershell
& 'D:\NotSoJapanToge_Tools\p32_geo_env\Scripts\python.exe' -B -m unittest discover -s tests -p test_p35r_forest.py -v
```

Actual output is retained in `D:\NotSoJapanToge_Geodata\p35r\forest05\tests.txt`. Final manifest records hashes for both original ZIPs, accepted package/registry, frozen P35I package/registry, source forest reports, frozen placements and new converter/logger. Every input is rehashed before returning a build. Existing accepted/failure artifacts are not modified.

Rebuild to a **fresh** directory; existing directories are rejected:

```powershell
& 'D:\NotSoJapanToge_Tools\p32_geo_env\Scripts\python.exe' -B tools/p35r_forest.py build 'D:\NotSoJapanToge_Geodata\p35r\forest_repeat06'
```

Read-only collection command, with fresh output path:

```powershell
& 'D:\NotSoJapanToge_Tools\p32_geo_env\Scripts\python.exe' -B tools/p35r_forest.py collect 'D:\NotSoJapanToge_Geodata\p35r\forest05\manifest.json' '<frozen session>\runtime\beamng.log' '<new review>\forest_result.json'
```

Exit0 means the convention and candidate composition passed these bounded native numeric checks. Exit1 means Unknown. Neither proves forest material appearance, per-tree collision, complete-stage clearance or driving acceptance.

## Smallest proposed native gate

One new isolated empty-menu Bootstrap, then after reviewed exit0/D3D12/effective userpath/empty mods/integrity, one conditional Forest witness start with only this pinned6.96MB package. Stay on the stationary observation pad, execute the one capture command and quit at the completion or STOP marker. No crossing and no completed-profile reuse. Guarded launch, executable/protected-state pins, exact profile, capacity checks and approval scope belong to the coordinator's fresh runtime proposal.

This bounded observation resolves the class-specific orientation contract before compiling all69,337placements. If it cannot distinguish the convention, retain Unknown and preserve the evidence; do not guess or automatically retry. After a successful reviewed result, apply the measured convention to the corrected complete-stage build, repeat independent clearance/static verification, and request a separate integrated crossing authorization.
