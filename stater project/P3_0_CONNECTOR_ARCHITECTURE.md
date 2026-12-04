# P3.0 inter-stage connector architecture

Current implementation: 2026-11-19. One self-contained `not_so_japan_toge` level remains the target for all twelve stages. This phase adds project-generated connector resources to the accepted Akina + Akagi scene. Original archives, canonical assets and completed runtime evidence are immutable inputs. Native import and uninterrupted tire contact on this connector remain **Unknown** until separately authorized testing.

## Implemented contracts

`schemas/connections.v1.schema.json` describes StageDefinition, RoadPort, ConnectionProfile, ConnectionCandidate and ConnectionBuild. Executable validation is in `tools/p30_contracts.py`; JSON Schema is an interchange contract, not a claim that a schema validator was installed or run.

| Contract | Concrete data and responsibility |
|---|---|
| StageDefinition | Source hash, meter/Z-up source frame, rigid world transform, protected scene/forest catalog, road-surface evidence, ports and spawn/route references. `reports/p30_planning02/stage_definitions.json`. |
| RoadPort | Source-qualified collision consumer, actual boundary triangles, complete transverse edge chain, outward tangent, source normal, width, crown, inward samples, obstacles and evidence status. `reports/p30_ports01/catalog.json`. |
| ConnectionProfile | Versioned engineering limits, road width, banking transition, vehicle envelope, surface and infrastructure policy. `configs/p30_technical_profile.json`; measured foundation overrides belong to a separate derived build profile. |
| ConnectionCandidate | Measured port identities, waypoints, tension, reproducible centerline and complete sampled frames, analytical alignment metrics, full-width surface/seam checks, violations and unresolved gates. |
| ConnectionBuild | Generated road/collision deck, support geometry, typed material bindings, exact profile/candidate/geometry fingerprints, scene overlay, source regression and native status. |

`place_port` always transforms original local evidence into world coordinates, preventing repeated translation. Planning supports translation and yaw at scale 1. The current full-stage assembly remains yaw 0; a future nonzero-yaw stage import must verify all coupled scene, forest, terrain and controller semantics before runtime. No stage is moved by this phase.

## Pipeline and ownership

1. `p30_ports.py` verifies real source road boundaries from the retained P1 geometry and source ZIPs. AI road data supplies orientation seeds, never sole surface evidence.
2. `p30_planner.py` builds deterministic quintic alignments, resolves elevation and banking transitions, transports nonplanar source edge chains and rejects geometric limits or self-intersection.
3. `p30_verification.py` checks every sampled lateral strip, exact seam vertices and original-versus-generated incident normals.
4. `p30_clearance.py` refines broad-phase bounds against source triangles, forest geometry and declared flat terrain. It preserves raw findings; named millimeter-scale retained-source junction contacts require separate bounded qualification. Support geometry receives its own checks.
5. `p30_backend.py` produces a closed collidable DAE deck and a separate visible support layer. MeshRoad is investigated and emitted only as an inactive comparison record; its interpolation does not preserve the arbitrary crowned Akagi seam exactly.
6. `p30_build.py` appends one connector group to the existing MissionGroup, emits its child file and resources, validates folder closure and appends registry records. It streams unchanged canonical payloads from the frozen baseline ZIP. Only the parent scene file changes among existing package members.
7. Independent review and exact profile/geometry evidence are mandatory before creating a runtime ZIP. Staging and native starts require renewed approval.

The deck is the only generated tire-support surface. Support meshes use collision `None`; there is no hidden floor. Source TerrainBlocks, source collisions, forest instances, material slots and the existing world controller remain unchanged. The installed server loader recursively loads level material JSON; generated materials occupy one shared connector namespace, avoiding duplicate registrations when more connections are added.

## Incremental world graph

`make_world_graph` records stage nodes, qualified ports, candidate/selected connector edges, resource references and separate static/native states. `affected_edges` returns only edges incident to a changed stage. `connection_key` includes the two relevant port records, their transforms, the versioned profile, waypoints and environment digest; a third stage's unrelated transform cannot invalidate this edge.

Imported meshes/materials/forests are not regenerated to change a connector. Project material definitions are shared, while placed road and support instances remain distinct. Canonical registry additions retain typed mesh-to-material-library dependencies and explicit connector-runtime bindings. Existing canonical IDs and aliases are checked unchanged. The final architecture contains physical roads inside one mission, with no transition mechanism.

## Terrain and geographic adapters

The current gap elevations and the zero-meter engineering support datum are generated design data. They are not DEM measurements. The selected pilot can use an intentional technical viaduct; a continuous generated-landform alternative is implemented, but its wide footprint requires separate protection checks. Individual source-ground foundation elevations, where used, must come from clipping actual source triangles across the complete pier footprint.

Future DEM, road-network and land-use adapters supply height/cost/obstacle evidence to the planner without owning source meshes. Artistic waypoints and stage placements are independent inputs. No geographic acquisition, third-stage import, final layout or connector scenery polish is performed here.

## Storage and reproducibility

Inputs are the accepted shell-free ZIP and persistent registry. New outputs contain only connector overlays, manifests/reports and at most one new integrated ZIP. No duplicated canonical engineering tree is needed. Build paths must be fresh ignored `build/p30_connector/release*` directories; evidence directories are versioned. Existing files are never deleted to conceal failed or superseded evidence.

Run commands and the final readiness verdict are recorded in `P3_0_VERIFICATION.md`. Static feasibility does not establish native collision, exact friction, structural bridge certification or a final artistic design. All packages containing imported third-party assets remain private/local with unresolved rights retained.
