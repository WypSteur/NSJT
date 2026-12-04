# Canonical asset registry — schema 1

2026-11-08. **Implemented / Verified by static test:** a deterministic JSON registry, `tools/p22_registry.py`. JSON is the authoritative source-to-canonical mapping for this bounded prototype: easy to diff, seal and rebuild, no database server or generated timestamps. SQLite may later index the same immutable records if measured scale warrants it; it must not change identity rules. Runtime verification remains Unknown.

## Identity and equivalence

Source ID is SHA-256 of canonical JSON containing resource type, exact archive SHA-256, exact virtual member path and subresource name. Paths are normalized POSIX relative names; unsafe paths are rejected. Bare material names are never global source identities. Material content hashes identify the selected definition; container/member hashes additionally preserve its source file identity. Archive filename and rights evidence are provenance, not content-equivalence shortcuts.

Canonical IDs hash a versioned identity policy, resource type, complete semantic fingerprint, extension and explicit equivalence policy. The semantic fingerprint includes normalized values, typed role-to-canonical dependency IDs, interpretation context and runtime role. `exact` additionally includes content SHA; `unique` additionally includes source ID. `semantic` currently supports only completely parsed materials with an explicit complete-semantics assertion. The importer must provide the proof; a caller assertion by itself is not an independent verification.

Material normalization removes only top-level name/mapTo. It retains all stages, unknown non-reference fields, shader/version/transparency/ground values, null/empty/false/zero and omitted properties. Texture paths are normalized to canonical dependency IDs before comparison. Missing opacityMap never becomes null, empty or an inherited value. Unhandled resource-bearing fields are rejected by the importer.

| Case | Rule |
|---|---|
| Identical bytes and equivalent complete context | Share one canonical component |
| Different names, proven complete material equivalence | Share; preserve both source aliases |
| Same name, different relevant fields/dependencies | Distinct variants |
| Distinct meshes using equivalent DDS payloads | Keep models separate; share compatible textures |
| Equal positions/counts/bounds or uncertain semantics | No merge; `unique` policy |

The actual pilot has seven DDS references, four distinct compatible payloads and two independent materials. Matching color/normal/roughness textures share; opacity exists only in Akina. Both mesh derivatives remain distinct because they bind distinct canonical materials; matching geometry does not erase that dependency.

## Persistent representation

Top level: `schema_version`, `policy_version`, sorted `resources`, sorted `sources`, `split_history`.

| Resource fields | Purpose |
|---|---|
| canonical_id, resource_type | Stable typed identity |
| canonical_runtime_name, canonical_output_path | Deterministic engine name and level-relative location |
| semantics, semantic_fingerprint | Exact normalized property/dependency/context representation |
| dependencies | Typed reference role → existing canonical ID |
| equivalence_policy, identity | Auditable identity inputs |
| source_aliases | All source-qualified records that share this component |

| Source mapping fields | Purpose |
|---|---|
| source_id, archive_sha256, virtual_path, original_name | Exact qualified origin |
| content_sha256, canonical_id, semantic_fingerprint | Source payload and selected destination |
| evidence, decision, equivalence_policy | Independent resource / proven sharing / uncertain variant |
| transformation_history | Versioned operations, never silent mutations |
| provenance | Archive identity, selected member hash and Unknown rights/private-use scope |
| verification_state, verification_scope, runtime_verification | Static identity validation separated from source parser proof and runtime |

Names are `NSJT_<TYPE>_<full 64-hex identity digest>`. Paths are `art/canonical/<type>/<digest><semantic suffix>`, relative to the new level. Names contain only identifier-safe characters; native identifier length/registration still requires runtime verification. No resource receives a misleading COMMON label: sharing is proven by aliases/evidence. Full hashes avoid truncation heuristics and import-order-dependent suffixes.

`CanonicalRegistry.load/save/register` validates dependency existence, source mappings, recomputed hashes, output uniqueness, alias consistency and known version. A persisted registry can be extended with new source records without reassignment of prior aliases. Re-importing unchanged inputs reproduces the same registry and package; source paths and runtime names do not depend on which stage was imported first.

## Variants and splitting

Different semantics naturally yield different canonical IDs and dependent mesh IDs. New archive versions have new source identities; old provenance is retained. Existing mappings may never be silently reassigned.

**Proposed migration contract:** if a prior equivalence policy proves insufficient, freeze the old registry/hash; bump the policy/schema; partition affected aliases using the newly proven semantic distinctions; emit new variant IDs and explicit old-ID → new-ID/alias-set split records; traverse reverse dependencies and rebuild them; preserve the old registry and conversion reports as history; verify every alias resolves exactly once and all unaffected mappings remain attributable. Re-seal packages and repeat relevant runtime acceptance. Existing IDs are not reused to hide a changed meaning.

**Limitation:** schema 1 rejects nonempty split_history and unknown policy versions. Automatic split/migration code is not implemented; the smallest safe alternative is an explicit versioned migration tool with the above proof and tests before such a split is needed. This prototype never silently repairs or re-merges a previously accepted canonical mapping.

Registry validation is not a DRM, license check, runtime material-binding test or arbitrary file-format equivalence prover. Source-qualified rights remain attached to every shared component; deduplication never broadens permissions.
