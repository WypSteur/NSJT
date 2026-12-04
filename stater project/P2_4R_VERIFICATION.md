# P2.4R preparation verification

2026-11-13 — **Updated result:** the two authorized original-source gates completed with exit0. Reference QA34/34 and environment interpretation30/30 Passed. Actual native attachment selects the available Akina TerrainMaterial variant. The completed reference profile/sessions and both consumed budgets are preserved. The fresh canonical technical candidate and deterministic repeat are now built; canonical native acceptance remains Unknown and needs separate approval. See `P2_4R_ORIGINAL_REFERENCE_RESULT.md`, `P2_4R_CANONICAL_IMPLEMENTATION.md` and the final verification section below.

Historical preparation-only checks follow; no native process/profile had been created at the time of this initial table. The consumed original-reference proposal remains unchanged.

## Final complete-stage candidate verification

2026-11-13. `build/p24r_akina/release01` is a source-complete dry-freeroam technical candidate, not native-accepted. Fresh release02 is byte-identical across1,162 files, including the308,943,945-byte ZIP (SHA-256 `12779e42a98376d5004e3024f0e539447d38cc91812f5357173ff8aed20cf612`). No completed engineering or runtime artifact was overwritten.

| Final check | Result |
|---|---|
|Full automated suite|**288/288 Passed**,130.441s final run; logs in `reports/p24r_final_verification/tests.stderr.txt` / `tests_summary.json`|
|Focused current P24R tests|35/35 Passed:13candidate guards/catalog,10evidence-driven completion,12reference guards/interpretation|
|Deep unchanged source verifier + candidate byte checks|Passed;744DAE,1,047scene,44,024forest instances,20forest types,79nonterrain material rows,259media/terrain mappings; old blocked-build verifier remains unchanged|
|Independently authored actual-candidate preservation comparison|26/26 applicable checks Passed; obsolete blocked-engineering-state assertion explicitly inapplicable|
|Candidate-specific QA|32/32 Passed, including1,267 declared required canonical edges,25 installed dependency hashes, one active TerrainMaterial, original metadata, registry and complete deterministic repeat|
|Native source reference QA / environment review|34/34 and30/30 Passed; no contact or full source-behavior acceptance inferred|
|Candidate PowerShell syntax / unapproved invocation|AST Passed; actual unapproved refusal before profile/plan access|
|Frozen candidate Bootstrap `-ValidateOnly`|Passed, exit0; authorizationfalse,budget0, no staging/start|
|Prepared future pins|13archives,27installed records,55toolchain/reference files,9,905retained files, new66-file current protected snapshot|
|Runtime boundary|Both new authorizations false/budgets0; `BeamNG_P24R/akina01` and both session directories absent; no game process running|

The first full test run exposed two old reference-test assumptions that a consumed runtime profile/session still did not exist. The real safety guards correctly refused reuse. Root moved those guard fixtures into temporary directories and added a genuine existing-session refusal regression. No runtime guard was changed; initial failure logs and old test file are retained in `reports/p24r_final_verification/history/`. Final full-suite results above include the correction.

Independent candidate QA initially expected the original terrain JSON to be newly retained, but accepted release02 already contained it. The corrected root-executed extra assertion verifies identical source-metadata sets/bytes instead. Initial results are retained under `reports/p24r_candidate_qa/initial_review_history/`; see that review's explicit authorship/applicability notes. No payload was altered to satisfy the check.

New source/reference profile/history retention and a current protected snapshot are recorded in `reports/p24r_candidate_preparation/`. Historical November9/13 drift remains separate and unattributed. Accepted frozen AGENTS/ROADMAP and previous P24 compiler/registry/build evidence are retained unchanged; their earlier blocked-status paragraphs describe pre-reference history, superseded for this bounded candidate by the current P2.4R user instruction/results.

Reproduce static checks from the repository:

```powershell
python -m unittest discover -s tests -v
python tools/p24r_finalize.py verify --deep
python reports/p24r_candidate_qa/review_candidate.py --repeat build/p24r_akina/release02
powershell -NoProfile -ExecutionPolicy Bypass -File tools/p24r_native_candidate.ps1 -Phase Bootstrap -ValidateOnly
```

Reference review reruns that rewrite frozen evidence are not part of native launch preparation. The upcoming wrapper checks the frozen hashes, not modified/relabelled history. Native Lua execution, full-stage import/rendering, terrain/forest behavior/contact, exact tire physics and performance remain Unknown. New runtime scope: `P2_4R_AKINA_RUNTIME_PROPOSAL.md`.

| Check | Result |
|---|---|
|New runtime guard/interpretation/readiness tests|11/11 Passed;0.192s final root run|
|Independent review|30/30 Passed; independent11-test run, installed API evidence, safety/scope/registry checks|
|PowerShell wrapper syntax|AST parse Passed|
|Wrapper invoked without approval|Immediately refused before plan/profile operations|
|Frozen Bootstrap `-ValidateOnly`|Passed; authorized=false,budget0,staged_or_launched=false|
|Original archives|13 unchanged, including SHA-256/size/mtime checks|
|Previous evidence and accepted builds|6514 retained files hash-identical|
|Installed provenance pins|27 files/archive-member records unchanged|
|Frozen toolchain/current-reference records|49 unchanged|
|New current protected baseline|66 files identical to final static-work snapshot; historical drift evidence retained|
|Accepted P2.4 registry /manifest|Unchanged (`305513c9…14edd9` /`b92978c6…84c6d1`)|
|New reference profile|Absent; both authorizations false and budgets0|

Evidence: `reports/p24r_preparation/final_verification.local.json`, `tests_final.stderr.txt`, `runtime_preparation_result.local.json`, `protected_reference.local.json`, `protected_final.local.json`; independent `reports/p24r_independent_qa/{REVIEW.md,static_review.json,validate_only.txt}`. Original unapproved plan is preserved at `reports/p24r_preparation/initial_unapproved_plan.local.json`.

Commands actually run:

```powershell
python -m unittest discover -s tests -p 'test_p24r*.py' -v
python tools/p24r_reference_runtime.py prepare
# Read-only, never -Approved during preparation:
& .\tools\p24r_native_reference.ps1 -Phase Bootstrap -ValidateOnly
```

`prepare` refuses to overwrite an existing plan. Do not rerun it to erase state. Tests exercise actual guard behavior and pure interpretation with source-derived fixture values; they do not manufacture native terrain observations. The 253 prior P2.4 tests remain accepted historical results and were not needlessly rerun with unchanged conversion content.

No standalone Lua parser/interpreter is installed. Logger native parsing/API execution, effective terrain selection, cloud semantics, FMOD declaration availability and all physical acceptance remain Unknown pending the explicitly approved reference. No Material/Terrain Editor, material creation, field mutation, audio playback, repair or source-controller change is used by the logger.
