# P2.1 — proposed dependency/coexistence experiment

Date: 2026-11-06. **Proposed only. No new profile, level, asset staging or game start is authorized or implemented by this document.** The completed original-map baselines are in `P2_AKINA_RUNTIME_BASELINE.md` and `P2_AKAGI_RUNTIME_BASELINE.md`.

**Subsequent status:** the user separately authorized P2.1 preparation and implementation. The generated control/pair metadata and guarded scripts now exist outside runtime profiles; see `P2_1_PROBE_IMPLEMENTATION.md`. This original proposal is retained as history. No runtime staging or launch has occurred; first-runtime approval remains pending.

## Observed foundation and Unknowns

Both unchanged original packages loaded separately on BeamNG 0.40.4/D3D12 and exited 0. The user reports driving and crashing on both; eight preserved Akagi captures show road/scenery and vehicle damage. Exact P1 endpoint coverage, controlled barrier impacts and effective ground-model/friction measurements remain Unknown. Separate original-level success does not establish foreign-level material loading or combined-stage compatibility.

P1 observed 17 repeated material names and 16 repeated `mapTo` values. After normalizing stage-root paths, three material names and four slot groups retain differences. It also found 35 shared explicit scene names and 10 shared named-object persistent IDs. Both original runtime logs contain deprecated controller calls and an `ASPHALT` naming warning. Because that warning occurs separately, it does not establish a new cross-stage conflict. Shutdown allocation messages require separate attribution; their counts alone are not a map-specific leak diagnosis.

## Proposed smallest useful proof

Investigate **Option A first**: unchanged original ZIPs supply virtual-path dependencies to a small, separately authored level, provisionally named `japan_p21_probe`. Keep generated level files local and separate from source packages and the normal profile. Rights remain Unknown, private local technical use only.

Before building it, inspect the installed examples and current official documentation for the minimal level structure, foreign-level material registration, TSStatic collision fields and supported inspection mechanisms. Record the actual conventions and commands; do not invent a loader API. Original archives remain intact; no mesh, texture or material asset is committed to Git.

Use a bounded sequence with a review gate between variants:

1. **Single-source control:** one original road shape, original bindings and original collision properties, in the new level. Establish actual texture/material resolution and vehicle support before introducing the second dependency.
2. **Road pair:** one unchanged shape from each stage present simultaneously in that same new level. Record both material bindings, collision settings and low-speed vehicle contact in one session. Loading both ZIPs into a mod list is insufficient.
3. **Shared-definition challenge:** only after the pair succeeds, select one actually reachable differing shared material chain, inspect its full dependencies, then test it explicitly. Candidates include `MI_mirror`, `MI_Comn_car_A_00` or `rastMat`. This is a subsequent gate, not a reason to import whole stages at once.

The first two source candidates from P1 are:

| Stage | Original virtual shape path | Original road slots |
|---|---|---|
| Akina | `levels/gameproject_akina_day_dry/art/gameproject/shapes/sm_akina_dry_road_00_0a4b6d79_01ad46b0.dae` | `MI_akina_dry_road_00` |
| Akagi | `levels/gameproject_akagi/art/gameproject/content/ind/assets/course/akagi/sm_akagi_dry_road_00_6a158619_61066039.dae` | `MI_akagi_dry_road_00`, `MI_akagi_dry_road_01`, `MI_akagi_dry_road_02` |

Reconfirm those exact references and source instance records before implementation. Preserve metre scale, geometry, banking, material slots and `Visible Mesh Final` collision configuration. Retain the source `isRenderEnabled:false` property in the control and investigate its observed semantics rather than silently normalizing it. Use unique probe object names/IDs and only verified rigid translation/yaw for a temporary engineering arrangement. This is not the artistic world layout.

## Proposed evidence and acceptance

For each variant, preserve the level manifest, source hashes, exact placement matrices, virtual shape/material/texture paths, actual registered material identities and resolved textures. Verify effective binding through supported engine/editor inspection and visual captures; mesh slot spelling alone does not prove which definition wins.

Use one consistent vehicle configuration and record location, road support, steering/braking observations and contact evidence. A template floor underneath the road can mask failed source collision: keep any support floor demonstrably separated from the tested road surface and verify wheel/support elevation against the road. Choose safe separation and inspection methods after checking the actual level/template; no unmeasured clearances or guessed APIs are specified here. Preserve original invisible-colmesh relationships when they become relevant; do not substitute them for the source road's visible-mesh collision mode.

Acceptance requires both original road assets to render with their intended bindings and support observed vehicle contact simultaneously in one new level, with source/protected hashes unchanged and diagnostics compared against both baselines. Report measured results, human observations and remaining Unknowns separately. A road-pair pass proves only that bounded asset combination. The prefixed road materials do not exercise the shared-definition conflicts, and basic contact does not certify friction or whole-stage collision continuity.

## Proposed later gates and stop conditions

Whole-stage coexistence additionally needs explicit tests for controller assumptions about the active level/global state, forest discovery, shared object names/IDs, checkpoints and ground-model relationships. Keep full controllers/forests out of the first road control; design their preservation and scoped integration as subsequent experiments. Never discard them as a shortcut to claiming complete integration.

If a binding fails, preserve the failure and identify the exact unresolved path/registration/conflict before another start. Evaluate documented material scoping or per-instance isolation only with evidence. Do not silently rewrite mesh slots or rely on unspecified load order. Consider Option B only if dependency-based isolation proves inadequate; folder separation alone does not solve `mapTo` conflicts.

The immediate blocker is **unverified foreign-level dependency/material/contact behavior**, not original-map startup. No more startup diagnosis is needed without new evidence. Prepare concrete reviewable probe files and exact native commands in a separately authorized P2.1 scope, then obtain staging/launch approval. The completed Akagi approval has no remaining starts.

The final architecture remains one continuous level containing both preserved stages and uninterrupted physically drivable connectors, with no map switching, teleportation or visible loading transitions. No connector, combined full-stage scene, procedural landscape, production map or final artistic choice is part of this proposal.
