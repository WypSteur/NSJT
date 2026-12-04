# P3.5 — Integrated geographic-world engineering overlay

2026-11-26. **Implemented and verified offline. NOT RUNTIME APPROVED.** `tools/p35_world.py` compiles one `not_so_japan_toge` scene using the accepted immutable stage library, frozen P33 placement/road/landscape resources and proposed finite source-plane representations. It does not stage content, start BeamNG, publish a playable ZIP or adopt the terrain substitution.

## Actual output

Latest candidate: `D:\NotSoJapanToge_Geodata\p35\integrated03`.

- `overlay/`:69 changed/new virtual files, including complete scene metadata,35 forest placement files, two sites files, one controller, selected road and side-landscape resources, and two proposed plane resources.
- `manifest.json`: exact inputs, per-file SHA-256, removals, dependency verification and explicit `experimental_only:true`, `source_representation_adopted:false`, `runtime_ready:false`.
- `source_disposition.json`: all2,448 source records and original terrain records/omissions preserved in provenance.
- `forest_manifest.json`: all35 source-to-generated type files and69,337 placements.
- `registry.json`:1,979 entries; all1,969 accepted P31S entries and all1,975 P33 landscape-layer entries preserved. Four proposed mesh/material identities appended.
- `NOT_RUNTIME_APPROVED.txt`: active representation and native gates remain open.

The directory is60,481,636bytes at generation, approximately57.68MiB. Its manifest SHA-256 is `c54001f872b84da9e3637e1c2f9787f559eb42ac17af549922d5a02f5200f144`. Earlier experimental integrated01/02 remain as development history; neither is an accepted runtime release. No old full library was rematerialized.

The immutable base is `build/p31_lod_fix/release01/not_so_japan_toge.zip`, SHA-256 `77fd6c91836803652e8bdb70140bb14896c12e0c1f79af3785c39beeac1d5de3`. The recipe reuses its canonical payloads, so none of the1,355 source DAE resources is reconverted. Original source ZIPs are build inputs only, never runtime dependencies.

## Composition and preservation

Future standalone packaging must compose the base archive with `overlay/`, omit precisely `removed_scene_members`, and then rerun the virtual dependency checks. Blindly adding the overlay without removal would retain the old connector folder. Packaging is intentionally not promoted before source-disposition approval.

The new composition contains only `haruna_akagi_3_7500_3301`, its90,044-triangle closed deck, the60,016-triangle landscape03 component and thetwo proposed plane instances. P33 road/landscape DAE payloads are reused byte-for-byte in their own world frames; stage placement is not applied to them again. Both rejected5km road DAEs are excluded from emitted resources and inactive. All old `p30_` scene records and the old omitted-default witness are excluded; the obsolete child scene member is explicitly removed. Immutable unused old viaduct payloads remain in the base recipe but have no active scene instance and may be excluded by a future standalone packager with registry/provenance retained.

All required source canonical geometry and material resources remain unchanged. Scene transforms are recalculated from original source coordinates with the frozen technical placements. Collisions retain source settings and omissions. Existing eight noncolliding distant shells remain excluded under the approved artistic policy, with resources retained. Two original TerrainBlock records are retained in the ledger but represented only by proposed meshes in this experimental variant; this is an explicit engine-representation change, not a claim that all original collision semantics are unchanged.

The complete assembled scene has2,358 TSStatic objects:2,354 retained original source instances (2,362 minus8approved shells), the selectedroad, selectedlandscape andtwo proposedplanes. It hasfour spawns,eleven DecalRoads,oneForest,oneLevelInfo,oneScatterSky,oneTimeOfDay,oneweather/wind ownership andoneproject controller. Its22 scene-folder files include valid empty child files, including the retained empty Akagi cloud group. Identity uniqueness and parent/shape closure are checked on the **actual virtual composition**, not just the overlay.

The one controller logs explicit stage contexts and makes no CK or terrain-height helper calls. It preserves the existing bounded dry-freeroam ownership policy; optional source gameplay/weather/audio equivalence remains open. It does not introduce gameplay teleportation or separate missions. A mesh scene handle in the experimental context is labelled proposed; it is not presented as a native TerrainBlock API replacement.

## Dependency and clearance checks

All2,358 active shapes resolve against the immutable accepted self-contained package plus the exact overlay. The actual virtual material set has151 unique definitions and134 unique Material mapTo identities. New DAE bindings require typed Material→Effect targets; new Material→DDS and typed registry dependencies resolve. Existing base dependency proof is inherited through its exact accepted-package pin; no new base-game API or original source path is introduced.

The3584m plane candidates receive a new separation check rather than inheriting the former3570m terrain proxy. Their proposed geometry is below the entire selected road by at least76.908m and below the entire landscape component by at least71.195m (Akagi plane); Akina's separations exceed609.916m/604.203m respectively. These conservative disjoint Z intervals prove that the proposed planes cannot disguise connector support in this static variant. They do not prove the native terrain footprint/contact model. Source-wide relationships are recorded separately in `P3_5_TERRAIN_ROLE_AUDIT.md`.

## Reproduction and exit boundary

```powershell
& 'D:\NotSoJapanToge_Tools\p32_geo_env\Scripts\python.exe' -B tools\p35_world.py --output 'D:\NotSoJapanToge_Geodata\p35\integrated_next01'
& 'D:\NotSoJapanToge_Tools\p32_geo_env\Scripts\python.exe' -B -m unittest discover -s tests -p 'test_p35*.py' -v
```

Use a fresh output. Sources, accepted package/registry, source scene/forest mappings, controller contexts, P33 configuration/resources, native witnesses and planar manifests are pinned before reading and rechecked after compilation. Unknown scene classes/defaults, nonempty unsupported sites/decal dialects, source count drift, identity collisions, missing group children, wrong-type material targets and changed input hashes reject instead of producing a ready release.

Repeat compilation in the automated suite produces identical files/manifests/ledgers/registry in memory, without another60MB disk copy. Independent QA compares actual serialized scene/forest data with original ZIPs using separate yaw calculations. Runtime render/registration/contact and broader landscape coverage remain Unknown. The next decision is the source-representation scope in `P3_5_SOURCE_DISPOSITION_PROPOSAL.md`, followed by a fully prepared discriminating native test and separate launch approval.
