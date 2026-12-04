# Prepared complete-Akina native gates, with explicit read-only capture

2026-11-13. Prepared code only; no native profile, runtime plan, package staging or game launch was created by this workstream. Earlier nine-test/no-console design is retained in REVIEW_before_manual_capture.md; the current scope adds the separately pinned manual logger, as requested by the coordinator.

New files: tools/p24r_candidate_runtime.py, tools/p24r_native_candidate.ps1, tools/nsjtP24rCandidateReference.lua, tests/test_p24r_candidate_runtime.py.

Twelve automated guard tests Passed; PowerShell AST parse Passed. The actual unapproved wrapper invocation failed before plan access or profile creation. The fresh target C:\Users\WypSteur\BeamNG_P24R\akina01 remained absent. Native Lua parsing/execution is Unknown until a future approved test.

prepare() requires final build/p24r_akina/release01/manifest.json and runtime_package {path:not_so_japan_toge.zip,sha256,size_bytes}, plus reports/p24r_candidate_preparation records: discovery.local.json, protected_reference.local.json, sources_before.local.json, engine_before.local.json, retention_before.local.json. Root must include completed reference profile/history in retention. prepare calls the complete-stage static release gate, exact source counts/identity placement/no-source-ZIP policy, and checks that native acceptance remains Unknown, preparation readiness true, runtime readiness false, no claimed full equivalence, no connectors and one scoped project controller. It writes only a new evidence plan with both approvals false/budgets0.

preflight verifies immutable package/manifest, canonical ZIP entry root, no duplicates/traversal, exact executable/context/profile, all source/toolchain/engine/retention pins and protected state. Candidate requires actual reviewed empty Bootstrap logs/isolation/D3D12/exit evidence, mods containing only empty db.json and no loose level/Lua overrides. It refuses existing attempt records/retries.

The native wrapper consumes each approved one-start budget before staging/start, preserves Bootstrap logs, copies exactly one generated ZIP plus pinned logger without overwrite, verifies staging, records native identity/context/start/exit, refreshes protected discovery before/after and collects sources/retention/engine/toolchain/mod database/screenshots. The logger is copied only during Candidate. No source ZIP is staged. No automatic phase progression. Failures stop and preserve evidence.

After bounded human inspection, the proposed Candidate permits exactly one manual GE Lua invocation:

    extensions.load("nsjtP24rCandidateReference"); extensions.nsjtP24rCandidateReference.capture()

The versioned logger has no autorun hooks or mutation/editor APIs. It requires the exact canonical mission, expected canonical TerrainBlock path and one terrain material; records actual getMaterial/getMaterials pointer fields including diffuse/internalName/groundmodelName; reports theForest identity and Forest class count, both explicit mapped spawn identities, and all20 mapped forest type identities/shapeFile fields. It does not invent an instance-count API or claim visible forest placement. It emits one JSON then P24R_CANDIDATE_CAPTURE_COMPLETE — you may quit normally. On error/no completion, quit without repeating. Collection saves raw lines/parsed observations and reports missing, duplicate, refused or incomplete captures.

The wrapper samples process WorkingSet64/PrivateMemorySize64 about once per second while waiting for exit. Output explicitly covers the whole game process, not stage-only peak, VRAM, frame time or exact load time. Read errors are separately retained. No new installed utility or graphics API is introduced.

Candidate rendering/contact/terrain/forest/controller acceptance remains Unknown until future authorized native evidence and human observations are reviewed. New explicit staging/launch approval is still required.
