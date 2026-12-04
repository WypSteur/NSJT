# P3.0 verification and readiness — 2026-11-19

**Verified by static tests and independent review:** an actual 4,871.023 m connector deck and technical support layer are packaged with complete Akina and Akagi inside the existing single self-contained level. **Unknown:** native import/rendering/collision of the newly generated assets, contact at the joints, full uninterrupted vehicle traversal and disappearance of the excluded background shells. No P3.1 profile, staging or start has been authorized.

## Frozen build

- Package: `build/p30_connector/release02/not_so_japan_toge.zip`.
- SHA-256: `a9b7aa26ced329e191b573124010affcaf43c9b72136eced49b7c0516ed36255`.
- Size: 578,086,628 bytes.
- Manifest SHA-256: `5c4f6d353171bec368630da1ae1efa16a2ac9bfc7f3913a59a6d068528dcedac`.
- Registry SHA-256: `3bf1e90593bf099494c61d5e129ec3fe64316648c28a72d914d22d0c714feaf6`.
- Build fingerprint: `f70fb15996382f46e62a9d4cf4b02218264895cd5443241616a98b7565314e95`.
- Input shell-free package SHA-256: `af1f50d1fe49974f175f446c95513f2c25bc805226d59c917e35361ca19d35b7`.

Candidate `conn_5e0e1e56d7608c906504` identifies the alignment search result. The separate build fingerprint binds its complete candidate, final foundation profile and generated files. A candidate ID alone cannot approve changed support geometry.

## Measured static geometry

| Measurement | Result |
|---|---:|
| Route length | 4,871.022625 m |
| Elevation change Akina → Akagi | −198.01835 m |
| Maximum analytical centerline grade | 9.592967% |
| Maximum actual sampled strip grade | 10.655200% |
| Maximum local transverse strip crossfall | 9.265895% |
| Minimum analytical horizontal radius | approximately 182.74 m |
| Maximum sampled strip vertical curvature | 0.00241282/m, radius approximately 414.45 m |
| Width | 5.678478 m source Akina → 7 m generated → 8.421771 m source Akagi |
| Actual road cross-sections / lateral breakpoints | 2,437 / 8 |
| Closed deck vertices / triangles | 38,992 / 77,980 |
| Source-boundary vertex gap | 0 m in source/generated double coordinates |
| Worst incident normal discontinuity | Akina 0.014215°; Akagi 0.731767° |
| Float32 local-plus-origin sensitivity estimate | approximately 0.044 mm / 0.167 mm; not measured native collision error |

The source crown and all original transverse breakpoints are retained. The normal comparison covers every generated top triangle incident to each actual original edge segment, rather than selecting only the closest face. The declared engineering limits are recorded in the profile; none are claimed to be a public-road standard or proven safe vehicle limit.

## Protection and infrastructure

The direct candidate is rejected for an actual original-mountain intersection. The selected northward detour avoids that source relief. All 2,448 source scene records and 69,337 forest placements are inspected for relevant bounds; 14 original scene resources require refined geometry checks and no forest item intersects the selected query region. Relevant unsupported geometry count is zero. Both flat source terrains are retained and included where relevant.

The generated support alternative is an intentional technical viaduct, not a finished landscape. Seventy-eight closed piers and 4,828 closed girder cells pass the source-volume checks. Twenty-eight foundations use the maximum source triangle height clipped to the **entire** footprint plus a declared 0.02 m visible clearance. Remaining bases use a generated zero-meter datum. Pier heights range from about 8.30 m to 666.38 m: this is a temporary geometric proof, not realistic or certified bridge engineering. It preserves the current stage placement and source relief; future landscape/layout work must address that infrastructure cost.

All support geometry is visible with collision `None`; it cannot mask missing road-deck contact. The deck alone uses `Visible Mesh Final`. No substitute terrain floor is added. Source barrier, mountain and road meshes remain unchanged.

Raw contact reports remain `Blocked` and are retained. Separate qualifications identify only exact original edge contacts and bounded original marking lips: Akina marking outward overlap about 0.927 mm, Akagi marking about 1.450 mm in the actual route envelope, with about 9.5–10.7 mm height above the primary source section. Akagi ground precision contact and the exact two-endpoint Akina roadside contacts are separately recorded. No generic endpoint-radius or roadside exemption is used. These measurements permit a bounded native experiment; they do not establish stable tire contact.

Evidence: `reports/p30_clearance03/envelope_raw.json`, `envelope_qualified.json`, `deck_surface_raw.json`, `deck_surface_qualified_v2.json`, `support_boundary.json`, `pier_solid.json`, `girder_solid.json` and `build_support_clearance.json`. Earlier failed preparation and raw intermediate reports remain retained. `qualified_profile.json` is the build profile.

## Regression and independent QA

Independent actual-ZIP comparison reads and hashes all 2,030 new members against all 2,026 baseline members. Exactly 2,025 members remain byte-identical. The existing MissionGroup parent gains one group record; four files are new. All 1,355 original canonical DAE payloads, 320 DDS payloads, 69,337 forest placements, both TerrainBlocks, four spawns and the original project-owned controller are unchanged. Scene records grow from 2,429 to 2,432 through one group and two TSStatic instances. Canonical registry extension adds three resource records and aliases while preserving every prior record.

There is one level directory, one Forest, one world controller and no original ZIP or original-stage shape-path dependency. Folder hierarchy, unique names/IDs, material/reference closure and typed generated mesh-to-material-library dependencies pass. The installed server's recursive material JSON loader covers the generated namespace; actual draw binding remains a native observation.

An actual second integrated ZIP was written from the frozen inputs and matched the complete SHA-256 and byte size. Only that newly created exact duplicate was removed after verifying its resolved path and hash; no historical file was removed. `build/p30_connector/release02/repeat.local.json` records the result. Overlay regeneration is also byte-identical. Storage retains one new ZIP and small connector overlays, without another canonical engineering tree.

Independent reviews: `reports/p30_independent_qa/final_review03.local.json` and `package_review.local.json`. Source endpoint and planner reviews are retained under `reports/p30_ports01/`; backend source evidence and earlier topology reviews under `reports/p30_backend01/`.

## Tests and reproducible commands

The final P3.0 suite passes **60 tests**; fresh native-preparation guards pass **10 tests**. Actual-source regression, full-width negative cases, named seam-contact qualification, full-footprint foundations, obstacle refinement, closed support containment, profile/geometry mismatch rejection, frozen-evidence preservation and one-use runtime gates are covered. Logs: `reports/p30_tests_20261119_final.txt` and `reports/p31_tests_20261119_final.txt`. Earlier test logs remain retained.

```powershell
python -m unittest discover -s tests -p 'test_p30*.py' -v
python -m unittest discover -s tests -p 'test_p31*.py' -v
python tools/p30_clearance.py --candidate reports/p30_planning02/conn_5e0e1e56d7608c906504.json --output reports/<fresh_clearance_directory> --complete
python tools/p30_build.py --output build/p30_connector/<fresh_release_name> --candidate reports/p30_planning02/conn_5e0e1e56d7608c906504.json --profile reports/p30_clearance03/qualified_profile.json --clearance reports/p30_clearance03/envelope_qualified.json --support-clearance reports/p30_clearance03/build_support_clearance.json --qa reports/p30_independent_qa/final_review03.local.json --package
```

Fresh release names must begin with `release`; placeholders above require substitution. These commands do not stage or start the game. Native preparation and its exact approval scope are in `P3_1_CONNECTOR_RUNTIME_PROPOSAL.md`.

## Remaining usability gates

1. **Mandatory native:** generated DAE import, visible material appearance, actual deck collision, both joints and a complete stock-vehicle crossing without teleportation.
2. **Visual:** native shell exclusion, temporary support appearance, source scenery at the approaches. Optional missing screenshots remain Unknown.
3. **Later engineering:** certified/plausible infrastructure, terrain/landscape blending, guardrails/markings/AI, measured frame-time/VRAM, final layout and all-stage graph. No numerical friction or source-behavior equivalence is claimed.

The earliest useful next experiment is the separately authorized empty bootstrap followed by one continuous Akina → connector → Akagi session in this exact authored level. No new artistic decision is required to run that bounded technical test.

Fresh preparation is now complete under `reports/p31_preparation02/`. Read-only preflight passes; 13 source archives, 22,550 retained files, installed code and the current 98-file protected reference are verified. Both launch approvals remain false with zero budgets and the proposed profile does not exist. A failed earlier **preparation-only** PowerShell discovery is retained separately; it involved no game start. Exact package/logger/protected-reference pins and the approval scope are in `P3_1_CONNECTOR_RUNTIME_PROPOSAL.md`.
