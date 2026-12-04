# P3.0 generated road geometry backend

Status: implemented static generator, 2026-11-18. Native import, rendered material identity, contact and end-to-end driving are **Unknown**. The project continues to use one `not_so_japan_toge` level. No source DAE, source archive, accepted canonical asset, installation or runtime profile is changed by this module.

`tools/p30_backend.py` implements `generate_connection(frames, profile, connection_id)`. It returns byte payloads under `levels/not_so_japan_toge/art/generated/connectors/<id>/`, active scene records, numerical triangle geometry for full clearance checks, a verification report and an **inactive** MeshRoad alternative. The caller controls dependency registration, canonical registry additions, scene parenting, packaging and authorization. It must reject a candidate when full generated geometry intersects protected assets; this module does not treat a satisfactory centerline as sufficient proof.

## MeshRoad investigation and backend choice

**Observed official documentation:** MeshRoad serializes nodes as `[x,y,z,width,depth,normalX,normalY,normalZ]`. It interpolates position, width, depth and normal with Catmull–Rom, then chooses slices using `breakAngle`. Native slices span laterally from a center using a direction derived from the interpolated normal; depth extends downward. Uneven spacing or abrupt width/normal changes can overshoot or twist. `widthSubdivisions` adds transverse vertices, without providing arbitrary source crown elevations. Therefore author-node agreement cannot certify every point on a crowned source boundary or the native collision seam. [MeshRoad class documentation](https://documentation.beamng.com/modding/levels/level_classes/meshroad/)

The editor independently exposes width, depth, materials, subdivision and smoothness settings. [Meshroad Editor](https://documentation.beamng.com/world_editor/tools/meshroad_editor/)

**Observed installed implementation:** `lua/ge/extensions/editor/api/roadRiver.lua:144` passes position, width, depth, normal and insertion index to `insertNode`. Its `createMesh` path constructs the scene object and adds the nodes. `meshEditor.lua` reads and edits native node normals and depths. This is evidence for the native node contract, not an external automation API or evidence that the P3.0 connector has been driven.

**Decision:** use an explicitly generated, closed DAE road deck as the first static candidate. This is the user's permitted alternative for a specific MeshRoad limitation: exact, possibly crowned source boundary reproduction. The road is a `TSStatic` with `Visible Mesh Final`, using the same collision configuration family as accepted canonical roads. Native equivalence is not inferred. MeshRoad remains a generated evaluation record, never a second overlapping active road.

## Generated deck contract

Frames supply `position`, travel-oriented `tangent`, upward `normal`, `width`, and optionally a left-to-right `cross_section` polyline in world coordinates. Optional `cross_section_fractions` fixes the lateral parameterization when crown shape changes along the route. Parameters must strictly increase from 0 to 1. Otherwise cumulative cross-section length provides the parameterization.

The common lateral parameter set contains every input breakpoint. Piecewise-linear resampling retains the original endpoint chain vertices and every crown kink. There is no transverse smoothing, chord replacement of a crown, source vertex editing or support-surface overlap added by this module. The caller may insert its own transition cross-sections, with their origin and seam checks reported separately.

Top rows are triangulated with upward winding. The bottom follows each frame normal at the declared thickness, initially 0.35 m as an engineering profile value. Side and end faces close the deck; tests check each edge has two oppositely directed incident faces. Degenerate or inverted top triangles reject the build. Geometry is stored relative to the first connector point with a matching scene translation to limit local coordinate magnitude. The DAE uses COLLADA 1.4.1, default namespace, meters, Z-up, identity scene transforms, explicit triangle normals and UVs. These are project-authored assets; the source-preserving converter remains unchanged.

The plain prototype asphalt material is `NSJT_P30_ASPHALT_V1`, with matching `mapTo`, PBR base color/roughness and `groundType: ASPHALT_OLD`. It uses no imported texture or diagnostic red/blue overrides. The earth appearance is a separate brown project material. There are no runtime dependencies on original map ZIPs. Material names and resource hashes are deterministic; the world compiler must register these additions and deduplicate definitions if multiple connectors are active.

## Supporting corridor policy

The generated landscape is a continuous visible shoulder and embankment surface on both sides of the deck. It reaches `corridor_base_z_m`, an **explicit generated design datum**, default 0 m in the backend API. This default is not an original ground measurement. The actual prototype must record its selected datum and verify the full resulting footprint.

The toe's horizontal offset uses the actual drop multiplied by `embankment_slope_hv`, initially 2 horizontal to 1 vertical. Thus a high road can produce a very wide footprint; it is not silently reduced to a small floating skirt. The caller receives every earthwork triangle for protected-object checks. Source terrain is neither sampled as a fabricated mountain nor changed. No city, vegetation or geographic realism is generated.

This provisional landform is visible and has `collisionType: None`; the deck is the sole generated tire-support surface. It cannot conceal absent deck collision. Off-road terrain contact and structural/geotechnical feasibility are not claimed. A datum or footprint that intersects protected stage scenery is a real planning blocker. The generator must not hide it by deleting source geometry. Junction earthwork coverage, exposed edge views and stage-ground blending require separate static and native scrutiny.

An explicit `support_mode: technical_viaduct` alternative generates the **same deck** with visible twin girders and sparse vertical piers extending to the selected generated datum. Initial dimensions are 1.25 m girder depth, 0.5 m girder width, 4 m pier longitudinal width, and nominal 60 m pier spacing; placement uses the first sampled station meeting each interval. Both ends leave 10 m approach spans without piers/girders. These are adjustable technical design values, not a bridge standard or a claim of feasible structural spans. The report lists every pier's actual station and design height. Very tall piers must remain visible as a layout/infrastructure tradeoff rather than being described as engineered construction.

Viaduct supports use a separate plain `NSJT_P30_CONCRETE_V1` material. They remain visible, collision-None, and fully represented in returned clearance triangles. They cannot disguise missing deck contact, and native collisions with pier bodies are outside this prototype. The three generated materials have stable distinct identities. No source support, terrain or road object is removed to fit either infrastructure alternative. A narrow viaduct footprint can avoid an embankment overlap, but only actual full-geometry checks establish that for a proposed route.

## Installed Master Spline findings

Read-only inspection of `editor/masterSpline/autoRoadGen.lua` found an eight-direction graph search with distance, excess-slope, corner-radius and directional-change penalties, then simplification and terrain-height relaxation. `splineMgr.lua` separates primary nodes from sampled frames and links road, mesh, assembly, tree and decal layers; the installed new-spline default selects engineered geometry with explicit radius/transition/vertical controls. `homologation.lua` evaluates grade and curvature violations separately.

Transferable principles are separation of planning from generated layers, explicit constraints, and post-generation validation. The installed automatic route tool reads editor terrain state and mutates preview/tool state. P3.0 does not invoke it as an external API, copy its implementation, assume stable signatures, or use its penalties as evidence that a route meets hard constraints.

## Verification and remaining native questions

Run `python -m unittest discover -s tests -p test_p30_backend.py -v` from the repository. Fourteen tests cover crowned seam preservation, exact DAE coordinates/reference resolution, deck manifold/winding, banking, invalid frames, MeshRoad eight-value semantics, deterministic output, material closure, landform dimensions, viaduct footprint/setbacks, explicit measured foundation overrides and noncolliding support. Actual installed file identities and test runs are retained in `reports/p30_backend01/`.

Static precision and watertight topology do not establish tire contact at a coplanar join. Required native observations remain: correct DAE import, material appearance/binding, deck and both seam collisions, stock-vehicle support and continuous traversal. No game start or staging is performed by this workstream.

An independent backend run against the retained actual `direct_updated_candidate.json` produced 38,880 deck vertices and 77,756 closed-deck triangles, plus 78 prototype piers. Both DAE outputs pass the existing P1 parser; directed manifold, finite-coordinate and inactive-MeshRoad checks pass. `reports/p30_backend01/actual_candidate_review.local.json` pins the exact input hash. This result concerns serialization/topology only: source clearance and junction slope acceptance remain separate gates, and this run does not authorize packaging or native execution.

The later selected northern detour has 38,992 deck vertices and 77,980 deck triangles. Its 78 piers use the final profile's 20 m end setbacks and 28 full-footprint measured foundation overrides. Three shared generated material definitions live once at `art/generated/connectors/main.materials.json`, independently of connector ID. Exact final generated geometry, source clearance, worst incident seam normals and package pins are recorded in `P3_0_VERIFICATION.md`; earlier direct-route evidence remains historical.
