# P2.5 — complete Akagi canonical import

2026-11-13. **Verified statically; native combined-stage acceptance Unknown.** No BeamNG start or runtime staging occurred. The accepted P2.4R Akina-only release and completed profiles remain separate.

## Implemented result

`build/p25_combined/release03/engineering_tree/levels/not_so_japan_toge/` contains both complete source regions in the existing authored level. There is one scene hierarchy, one Forest manager and one project-owned controller. This is a disconnected technical placement, not final art direction. The production architecture remains all twelve stages and future physically continuous roads in this one self-contained level.

| Source coverage | Akina | Akagi | Combined |
|---|---:|---:|---:|
| Scene records accounted for | 1,047 | 1,401 | 2,448 |
| Original TSStatic instances | 1,008 | 1,354 | 2,362 |
| Original DAE resources preserved | 744 | 611 | 1,355 |
| Forest placements | 44,024 | 25,313 | 69,337 |
| Forest types | 20 | 15 | 35 |

Source counts were checked against retained P1/P22 catalogs and original archives. There are 2,437 generated active scene records: 2,448 source records less twelve explicitly unified Akagi world-owner records, plus one labelled nonrendering, noncolliding default-position witness. All original scenery, road/collision instances, terrain blocks and forest placements remain represented. A unified global record is a documented disposition, not a silently missing object.

## Tools and preservation

- `tools/p25_assets.py`: complete Akagi conversion through the accepted source-preserving COLLADA implementation. All 611 resources pass its strict verifier, including actual multi-material/line dialects. No unsupported DAE dialect was dropped or approximated.
- `tools/p25_scene.py`: typed reference rewriting, source-qualified names, UUIDv5 identities, explicit world-owner mapping and rigid translation of source positions/AI nodes. Rotations, scales, collision fields and omitted collision fields are retained.
- `tools/p25_forest_terrain.py`: all placements/types, unified managed forest table, and bounded terrain material-identity conversion.
- `tools/p25_controller.py`: two source contexts under one read-only dry-freeroam controller. Neither original CK controller executes.
- `tools/p25_build.py`, `tools/p25_release.py`: complete disposition, regression, dependency and deterministic private-release gates. Blocked dependencies cannot be waived generically.
- `tools/p25_asset_cache.py`: immutable byte/hash/code-pinned local resource cache. Reusing it avoids repeatedly converting unchanged resources; the asset tests independently repeat the full conversion.

The registry extends from 1,092 to 1,964 canonical resource records. Every accepted seed resource, source mapping, ID, output path, semantic dependency and alias list remains equal. Ninety-five potential seed-sharing registrations are explicitly deferred rather than changing frozen alias lists. Equivalent sharing already represented in the seed remains intact; new Akagi resources deduplicate only under the registry's existing evidence rules. This can increase resource-path/storage scope and requires native residency measurements later.

Nine source CK material persistent IDs collide with Akina despite separate names/mapTo values. Only the new Akagi definitions receive deterministic source-qualified UUIDv5 identities. Shader, opacity, texture, ground and other nonidentity fields remain equal to source after typed path rewriting. Original DAE slots and ZIP members are unchanged.

## Exact source limitations and dispositions

Four absent texture edges belong to `MI_SSS_akagi_dry_plant_03` and `MI_SSS_akagi_dry_plant_07`. Both definitions have zero consumers across all 611 DAE slot maps and zero scene symbolic consumers. Their converted definitions and exact source fields remain in metadata outside native registration; no texture is fabricated. Optional source wet/controller behavior is disabled and retains its original records. This is not permission to ignore an actually reachable missing texture.

The satellite DAE's missing `/mnt/Data_SSD/gry/etko/akagiBigmap.png` authoring URI remains an explicit optional limitation. Its original hidden, collision-None source consumer and complete geometry are retained; existing cooked material textures remain available. Source bigmap/editor features are not activated. The original empty decal-instance table and all 57 Akagi parking spots are accounted for; parking positions receive the same translation, with rotation/scale and custom fields unchanged. Source location/zone tables are empty; nonempty unhandled tables are rejected.

The unverified FMOD Airplanes event remains on its original local emitter, with exact provenance. Installed ambience declarations, including `Amb_WC_Forest`, are byte-backed base-game dependencies. An installed declaration is not proof of event playback. Akagi cloud/global weather records are retained as provenance and mapped to the actual accepted world owners; missing cloud dynamic metadata is not invented.

## Regression and deliverable locations

All 1,047 accepted Akina scene records remain equal. **1,099/1,104 accepted payloads are byte-identical**, none removed. Five project-world files change explicitly: merged managed forest table, world `info.json`, one controller, root scene append, and existing PlayerDropPoints append. All accepted Akina geometry, materials, textures, collision settings, forest partitions, terrain and canonical registry records remain unchanged.

The release's `manifests/` contains `akagi_source_disposition.json`, `akina_source_disposition.json`, `akagi_assets.json`, `akagi_scene.json`, `typed_resources.json`, `forest_terrain.json`, `controller.json`, `material_identities.json`, `material_registration_disposition.json`, `dependency_closure.json`, `optional_contracts.json`, `terrain_policy_verification.json`, `native_default_witness.json`, `akina_regression.json` and selector evidence. Exact retained metadata is in `source_metadata/akagi/`. The updated registry is `registry.json`.

Independent comparisons: `reports/p25_independent_qa/results_release03.local.json` **59/59 Passed**. Independent repeat/package review: `packaged_repeat_review.local.json` **12/12 Passed**. All 611 final Akagi derivatives and every forest placement are compared to original source, not merely compiler counters.

The deterministic self-contained package is `build/p25_combined/release03/not_so_japan_toge.zip`, **571,784,205 bytes**, SHA-256:

`60bcd9ecf0e97fb04d30252eb7cdf37f659c3770752b603bd8240f97c492b912`

Both actual ZIPs match, and a second complete assembly matches every runtime payload, metadata file, report, registry and manifest. Third-party assets remain ignored/private, with unknown rights and local experimentation restrictions. No original source ZIP is a runtime dependency.

See `P2_5_COMBINED_WORLD_ASSEMBLY.md`, `P2_5_VERIFICATION.md` and `P2_5_RUNTIME_PROPOSAL.md`. Full-stage native compatibility, exact physical equivalence and complete original gameplay behavior are **not** established by these results.
