# P2.1 same-level road-pair result — scoped pass

Client date: 2026-11-07. Scope: original Akina/Akagi road00 chains in one new technical level, BeamNG 0.40.5 / D3D12. This is not full-stage or continuous-world acceptance.

## Observed — accepted scope

The approved native Pair session ran **2026-11-07 18:04:23–18:25:00 CET**, PID **6840**, exit **0**, in the separate `C:\Users\WypSteur\BeamNG_P21\probe0405_01` profile. Exactly one `japan_p21_probe` mission loaded and ended. The user explicitly confirms **“Both worked; game closed”** for support, slow driving, steering and braking on both patches within that same loaded level. This is qualitative human contact evidence, not a measured friction or exhaustive collision result.

Three new screenshots were inspected. Both separated road patches appear in one view; close views show textured road and markings. The car remains on the Akina patch in the wide capture. Akagi vehicle-contact acceptance uses the separate human confirmation, not those screenshots. The selected vehicle/configuration was **`vivace / vehicles/vivace/ardente_S_410Q_DCT.pc`**, matching the corrected Control.

**Verdict: the two selected road/marking chains can coexist, render with resolved materials and support basic human-observed driving in this one new level on 0.40.5/D3D12.** This demonstrates the bounded Option A approach with immutable source ZIP dependencies and an explicit selected-material bridge. It does not show that mounting foreign ZIPs alone registers their materials, establish full-stage compatibility, or prove continuous travel between the disconnected patches. All three approved starts are consumed/disabled. No retry or subsequent experiment is authorized.

## Verified by runtime inspection — both snapshots

Both frozen `P21_PROBE` JSON records are complete and report four original shape instances, seven actual non-auto-generated Material objects from `/levels/japan_p21_probe/art/road_subset.materials.json`, exact source mapTo/groundType values and original collision fields. This is stronger evidence than slot-name matching alone.

| Object / material | Collision | Ground type | Nonempty texture fields |
|---|---|---|---:|
| Akina road / `MI_akina_dry_road_00` | Visible Mesh Final | ASPHALT_OLD | 7 |
| Akina markings / `MI_akina_dry_roadline_00` | None | source field omitted | 3 |
| Akina markings / `MI_akina_dry_roadline_01` | None | source field omitted | 3 |
| Akagi road / `MI_akagi_dry_road_00` | Visible Mesh Final | ASPHALT_OLD | 10 |
| Akagi road / `MI_akagi_dry_road_01` | Visible Mesh Final | CONCRETE | 2 |
| Akagi road / `MI_akagi_dry_road_02` | Visible Mesh Final | ASPHALT_OLD | 9 |
| Akagi markings / `MI_akagi_dry_roadLine_00` | Visible Mesh Final | source field omitted | 3 |

All **37 nonempty texture fields per snapshot** match the source definitions and have available compiled candidates: **30 distinct DDS paths**. Original PNG references report absent while compiled DDS candidates report present, as in the Control. File availability is not proof of every shader channel's visual correctness. Render flags remain false on all four original instances despite visible road pixels. No duplicate rendering instance, substitute floor, terrain or source-material-slot edit was added.

The live `settled3s` record initially appeared incomplete while the game was running; **the final frozen log contains the complete valid record**. Retained live observations document that checkpoint; they are superseded by `runtime_probe_final.local.json`. There is no evidence of a persistent truncation defect and no instrumentation retry is warranted. Snapshot log times are **94.95393 / 97.60262 s**, interval **2.64869 s**; `settled3s` is a callback-target label, not a precise wall-clock measurement. Initial/later horizontal heading errors versus the proposed Akina road axis are approximately **0.000003° / 0.00749°**. Later position is approximately `[-0.000312, 0.003009, 30.224323]`. These early Akina pose records do not log later Akagi tire forces or coverage.

Rigid placements remain exactly those in `build/p21/release03/pair/manifest.json`, applied equally to each stage's road and markings:

| Chain | Translation, metres | Yaw | Scale |
|---|---|---:|---|
| Akina | `[-67.91882, -59.97112, -1100.02]` | 0° | `[1,1,1]` |
| Akagi | `[-1929.15562, -1904.2666666666667, -433.6474]` | 0° | `[1,1,1]` |

The road bounds have a 25 m horizontal gap with void underneath. Human F8/F7 placement was approved solely for this disconnected fixture. It is not a proposed final-world travel mechanism.

## Verified by test — closure, integrity and diagnostics

Session directory: `reports/p21/runtime0405/session_pair01/`. It retains native launch/context/identity, exit/closure, discovery, raw runtime log/summary/manifest, protected before/after/diff, screenshot copies/manifests, previous Control evidence and the archived generated Control package. No collection errors or remaining BeamNG processes were observed at closure.

Final raw log: `runtime/beamng.log`, **118,741 bytes**, SHA-256 **`5dbaf9ec54bfaf234f352f66c8fc2158497c158f724b6eb49736fe72faaf99d6`**; source, frozen copy and current profile bytes match. Final derived review: `reports/p21/0405_pair_review/verification.local.json`, `runtime_probe_final.local.json` and `control_vs_pair.local.json`. Earlier `runtime_probe.local.json` / `live_observations.local.json` are retained provisional history. Independent QA corroborated final binding, lifecycle, capture and integrity findings.

New source captures under `C:\Users\WypSteur\BeamNG_P21\probe0405_01\current\screenshots\2026-11\`:

| Capture | SHA-256 | Observed scope |
|---|---|---|
| `screenshot_2026-11-07_18-06-31.png` | `4138a8e65f79dbc498c28ca29b6d348a1717d149ad889a5c0f73238dfceacc31` | Distant white-looking strips and red car; insufficient texture detail |
| `screenshot_2026-11-07_18-06-42.png` | `1d2d796f94cfd635f1ae5e1948acb1c4e9e59c8b57e8c720423db6931d8aaf87` | Textured road/markings close view |
| `screenshot_2026-11-07_18-06-55.png` | `76430d98ea52b4600d09e2879b489afd6126574b58c517743e36797864ef9dc9` | Both disconnected patches; longer sloping patch at right, car on other patch |

The collector retained five captures, including two earlier Control captures. Exactly **three** are new Pair evidence. All five source/copy hashes match; copies are stored under `session_pair01/screenshots/<SHA-256>.png`.

Final log counts are **0 E / 26 W**, versus corrected Control **0 E / 12 W**. Pair has fifteen slow-extension warnings, six selector-signature warnings, and five singletons: swapchain extent, expected generated Control `mod vanished`, UI-app timing, plate-template fallback and inactive achievements. The vanished Control warning corresponds to the explicitly approved archival move, not a missing source dependency. More selector interactions and timing warnings do not establish an Akagi performance regression. No road-texture, missing source dependency, deprecated source controller or D3D12 allocation failure was identified. Original stage controllers are absent from this fixture, so their compatibility remains untested. Debug shader-conditioner removal/FFB assignment lines remain recorded in the summary and are not road-collision evidence. No error-severity line is a limited log observation, not a substitute for the human test.

**30 reproducible evidence/integrity checks pass.** All 13 source archive pins, 191 retained completed-evidence fingerprints, 17 installed fingerprints and six toolchain fingerprints match at closure and review. The unchanged source ZIPs and generated Pair ZIP are the only three active packages; staged hashes match pins. The archived generated Control matches its pin and the previous Control raw log remains preserved. All **35 protected files** retain their contents and sizes; registry observations match. Only the explicitly allowed identical-byte global version-INI timestamp changed. Protected snapshot coverage is recorded normal-profile root logs/JSON/settings, global INI and installation startup.ini; it is not a whole-OS or Steam-cache audit.

Reproduce the read-only review from the repository root:

```powershell
python reports/p21/0405_pair_review/verify_pair.py
git diff --check
```

The local verifier writes only derived review files. It separately records the chat-sourced human confirmation; its machine checks cannot independently prove driving behavior. No source or runtime data is modified by review.

## Observed — reachable shared-material conflict, not runtime-tested

Independent dependency analysis and read-only ZIP/XML/scene review identify **`MI_Comn_car_A_00`** as a narrower challenge than the mirror or hidden bigmap material. Each original map actually references a carG mesh with one slot of that name, 486 triangles, `collisionType:"None"`, `decalType:"None"` and `isRenderEnabled:false`. Static scene reachability is established; visible rendering of these props in the new fixture is Unknown. The two DAE payloads differ and must not be described as byte-identical.

| Pilot | Exact original DAE member | Original scene record |
|---|---|---|
| Akina | `levels/gameproject_akina_day_dry/art/gameproject/shapes/sm_comn_carg_00_47539089_31c6f84c.dae` | `levels/gameproject_akina_day_dry/main/missiongroup/exported/items.level.json:998` |
| Akagi | `levels/gameproject_akagi/art/gameproject/content/ind/assets/course/akagi/sm_comn_carg_00_47539089_31c6f84c.dae` | `levels/gameproject_akagi/main/missiongroup/exported/items.level.json:1347` |

Both definitions reside in their stage's `art/gameproject/unrealengine.materials.json#MI_Comn_car_A_00`. Akina sets `Stages[0].opacityMap` to `/levels/GameProject_akina_day_dry/art/GameProject/Content/IND/Assets/COURSE/comn/Texture/T_car_A_00_D_o.data.png`; Akagi omits that field. Other definition fields match after stage-root normalization; independent analysis found matching base-color/normal/roughness DDS hashes. Definition provenance and this opacity difference provide a concrete runtime discriminator. Metadata evidence is retained in `shared_conflict_reachability.local.json`. No conflicting definitions/props have been added to the runtime fixture.

## Proposed — next gated experiments

The bounded road-pair gate is complete. No automatic next start follows.

Prepare a separate two-prop **`MI_Comn_car_A_00` challenge**, preserving the original slots and source ZIPs. Observe definition provenance, effective opacity field and each consumer's material resolution under explicit definition-order alternatives; do not assume order provides isolation. Do not silently edit mesh slots or invent a material-scoping/remapping API. If inspection demonstrates an isolation need, examine installed/official support before implementing a remedy. Any diagnostic visibility change must be labelled as generated-scene test data and explicitly included in the next authorization scope. This road subset does not instantiate that conflict. Further staging/launch requires a concrete separately approved scope.

Then prepare **full-stage coexistence in one new level**, first one complete stage as control and then both under rigid transforms, without a connector. Preparation must enumerate and preserve complete visible/collision chains, ground models and checkpoints; give scene objects/IDs deterministic unique names; transform forest placement while preserving item definitions and mesh relationships; audit original controller references to level paths and shared objects; isolate actual material namespaces/dependency registration; select one explicit environment owner for the technical fixture and document omitted behavior. Audit the actual source terrain representation before introducing a TerrainBlock or assuming terrain can move like a TSStatic. Global/controller conflicts and terrain ownership require evidence before implementation, not an artistic world-layout choice.

Full-stage runtime acceptance must cover both stage terminals, representative road/barrier samples, forest appearance, controller/ground-model effects and retained source hashes in the same loaded mission. Record load time, RAM/VRAM and repeatable frame timing on the actual desktop only when measured. Two-road success cannot predict full-stage memory, forest, controller, traffic or VR performance. A later separately approved connector must prove uninterrupted travel with no teleportation, map switching or visible load transition.

## Unknown / not tested

Exhaustive tire contact, friction, ground-model equivalence, Akagi marking collision effects, all road material regions, barriers, full stages, forests, original controllers, actual shared-material conflict behavior, terrain/environment ownership, performance, connectors and final artistic placement. Rights remain Unknown/private-local only. Neither a full-stage integration verdict nor P2 continuous-world acceptance follows from this test.

Static verification before runtime: **77 unit tests passed** via `python -m unittest discover -s tests -v`; exact preparation and Control results are retained in `P2_1_RUNTIME_0405.md`. No generator, pinned runtime toolchain or source geometry changed during closure review, so no new unit-test run is claimed. The **30/30 evidence checks** above ran against real frozen session data; they are separate from the earlier unit suite. Phase stopped after Pair.
