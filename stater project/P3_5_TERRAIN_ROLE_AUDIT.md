# P3.5 — Source-wide flat terrain role

2026-11-26. **Observed / Verified by test:** bounded source-wide role audit completed without modifying source ZIPs, accepted resources, profiles or the installation. No game started. This does **not** establish that the planes are unused or authorize omission.

`tools/p35_role_audit.py` reads the retained P1 catalog and both SHA-pinned original ZIPs. It visits all 2,448 scene records, 2,362 TSStatic consumers, 69,337 forest placements, four spawns, 97 authored parking records and eleven DecalRoad records. The original hidden satellite and eight approved excluded shell instances are included in the source audit, unlike the P33 clearance cache. Final metadata output is `D:\NotSoJapanToge_Geodata\p35\role03`; no binary assets were copied. `role01` is retained as an initial draft whose archive member case mismatch prevented triangle refinement; role02 resolves members case-insensitively and rejects case ambiguity. role03 additionally includes complete city.sites parking reference positions and clarifies the native object-bounds evidence limit; prior outputs remain unchanged.

## Finite source surface

Both v9 binaries contain 256×256 stored samples (all 16384), one layer (all index0), and ASPHALT. Source maxHeight0 gives local mathematical surface height0. squareSize14 and **P34 native nominal object bounds of3584m** support the candidate-span256×14 used here. They do not establish the native rendering or collision domain. The 255-interval/3570m approximation in the old P33 terrain clearance index is not reused. This resolves the span for the mathematically compared candidate against observed object dimensions; reliable native render/collision footprint acceptance is still Unknown. The stronger wording in frozen role02's dimension_evidence field is superseded by this explicit limit; the numerical data and historical bytes remain unchanged.

Both source authored bases are `diag(0.999999881,0.999999821,0.999999881)`, preserved exactly rather than normalized. Finite source corners are:

| Corner | X m | Y m | Akina Z m | Akagi Z m |
|---|---:|---:|---:|---:|
| 00 | −752.116699 | 3202.083010 | 0 | −155 |
| 10 | 2831.882874504 | 3202.083010 | 0 | −155 |
| 11 | 2831.882874504 | 6786.082368464 | 0 | −155 |
| 01 | −752.116699 | 6786.082368464 | 0 | −155 |

Each mathematical area is12,845,052.172173588m². These are exact source-matrix calculations from the native nominal span, not an asserted surveyed native collision outline. The terrain material pointer evidence in P34 selects the existing canonical Akina/Akagi definitions with groundmodelName ASPHALT and their preserved local DDS; the duplicated obsolete external `st_kamuro_judge` source definition remains recorded, not selected by this audit.

## All-source overlap results

| Category | Akina | Akagi | Evidence |
|---|---:|---:|---|
| Scene records accounted | 1,047 | 1,401 | Full source-qualified row ledger |
| TSStatic bounds nominated by XY footprint | 6 | 5 | Conservative transformed source bounds, refined below |
| Collidable TSStatic nominees | 0 | 0 | Every nominee explicitly collisionType None; omitted collision fields elsewhere are not treated as None |
| Forest placements inspected | 44,024 | 25,313 | Full source enumeration/type mapping; identity digest |
| Forest bounds or origins overlapping | 0 | 0 | Conservative all-detail bounds disjoint |
| Spawn locations overlapping | 0/2 | 0/2 | Actual source positions |
| Parking reference positions overlapping | 0/40 | 0/57 | Complete city.sites source records, including multispot metadata; no invented multispot extent semantics |
| DecalRoad/AI segment nominees | 0/1 | 0/10 | World-coordinate nodes, width-padded segment bounds |

The six Akina nominees are hidden `bigmap:1`, distant shells `exported:2,3,1005,1006`, and skybox `exported:4`. The five Akagi nominees are hidden `bigmap:1` and shells `exported:46,47,1350,1351`. Full member:line identities, source shape names, flags, positions, transformed bounds and exact geometry results are retained in `role_audit.json`.

The source triangle refinement clips each supported triangle to the finite rectangle in terrain-local coordinates, retaining interpolated Z. It tests actual projected intersection before plane contact. All-detail triangles are a conservative source geometric investigation, not proof of native selected LOD or active collision. No supported Akina nominee contacts the finite plane. Akina satellite tessellation remains explicitly unsupported/Unknown, but its full conservative source bound is already286.922m above the plane and its source is hidden/collision None. Akagi satellite has108 projected triangles, two finite-plane contacts; it is hidden/collision None. Akagi shells1350/1351 have16/1 contact triangles respectively, both noncolliding and covered by the approved shell-exclusion policy. Shell47 is a useful bounds false positive: its bounds overlap, while no actual triangles project onto the footprint. The skybox also illustrates why global Z bounds alone cannot establish surface contact.

All source scene records receive an explicit disposition. Positioned nonmesh lights/audio records are recorded as point locations only; this does not manufacture finite audio/light influence bounds. SFXSpace ambience volume or global lighting does not establish a physical terrain consumer. A source-volume class whose native box semantics are not independently verified is not presented as an exact solid-volume test.

## Script and behavioral role

The only script member in each ZIP is `mainlevel.lua` (Akina43,977bytes; Akagi36,842bytes). Complete bytes and SHA hashes were read. Neither contains a lexical terrain reference nor the inspected getHeight/getNormal/castRayStatic/getGroundHeight query names. The scripts' UI/dependency and global weather behavior are retained under the existing unified-controller contract. This is evidence of **no direct source-script terrain query dependency found**, not a proof about every engine/editor/base-game system. The first-TerrainBlock caching in installed `core/terrain.lua` remains a separate multi-terrain integration risk, not an observed source CK requirement.

**Unknown:** native off-road contact, exact wheel-ground behavior, texture projection/tiling equivalence, map/editor/camera terrain features, and a complete visual role. The flat planes are retained in provenance and remain mandatory for disposition. Omission (Option C) is not established by road/forest separation. The offline exact-mesh alternative can preserve this finite geometry, but native representation/query/shader/contact equivalence and active adoption need separate decisions.

## Reproduction

```powershell
& 'D:\NotSoJapanToge_Tools\p32_geo_env\Scripts\python.exe' -B tools\p35_role_audit.py 'D:\NotSoJapanToge_Geodata\p35\role04'
& 'D:\NotSoJapanToge_Tools\p32_geo_env\Scripts\python.exe' -B -m unittest discover -s tests -p test_p35_role_audit.py -v
```

Use a genuinely fresh output. Seven actual-source/finite-footprint tests Passed and cover source pins, complete counts, native dimension evidence, disjoint collidable/forest/spawn/AI/parking relationships, supported versus ambiguous geometry, actual script scans, finite-rectangle counterexamples and overwrite refusal. Latest role03 and role_repeat02 match byte-for-byte across all three output files. No game compatibility verdict is derived from these tests.
