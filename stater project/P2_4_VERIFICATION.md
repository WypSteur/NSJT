# P2.4 verification results

2026-11-13. All results below are actual local static checks. No P2.4 BeamNG session was started and no runtime package/profile was staged.

| Check | Actual result | Evidence |
|---|---|---|
|Full automated suite|253 tests Passed,0 failures/skips;141.067s|`reports/p24_preparation/test_suite.stderr.txt`|
|Specialist P24 actual-source tests before integration|35 Passed;31.342s|Controller7,DAE6,forest/terrain12,scene10; final suite includes these|
|Root full source comparison|744 DAE,1047 scenes,44024 forest placements,20 types,79 material source definitions,259 unchanged media/terrain mappings Passed|`deep_verification_release01.local.json`|
|Independent final build QA|27/27 comparisons Passed; imports no production compiler|`reports/p24_independent_qa/result_release02.json`, `REVIEW_RELEASE02.md`|
|Deterministic final rebuild|All1158 files in release02 and release03 byte-identical, including manifests, registry, source metadata and1102 engineering payloads|`determinism.local.json`|
|Accepted registry continuity|All48 prior canonical resources and52 source mappings unchanged, except permitted additional aliases|Root deep verification and independent QA|
|Originals|13/13 SHA-256, size and mtime unchanged|Independent `integrity_result.json`; root `preservation_final.local.json` hashes|
|Installed pins|21/21 checked files/member payloads unchanged|`preservation_final.local.json`; includes embedded ground-model member separately|
|Previous evidence/build retention|2898/2898 retained files hash-identical|`preservation_final.local.json`|
|Historical protected snapshot|NOT unchanged:23 changed existing entries,31 added,0 removed;35→66 files|`preservation_final.local.json`, `protected_drift_summary.local.json`|
|Drift timeline|All current changed/added mtimes predate resumed discovery on Nov13; cause/actor Unknown|Root drift summary; independent timeline checks23 old entries|
|Later static-work protected interval|New66-file snapshot equals final66-file snapshot|`protected_static_interval.local.json`; narrower claim than historical preservation|
|Runtime gate|Blocked manifest refused before any profile operation; proposed profile absent before/after|Independent `runtime_gate_review.json`; automated negative gate test|
|PowerShell guard syntax|Parser accepted `p24_native_preflight.ps1`; no execution/start|Native PowerShell parser result|

Paths without an explicit directory in the evidence column are under `reports/p24_preparation/`. The historical protected-state discrepancy was not repaired or attributed to Codex; the time interval includes the user's pause. No unchanged-normal-profile claim is made across that entire interval.

Final manifest SHA-256: `b92978c6b25ffa493a72da0604e013dbf79db246ea10bdbabfe3ecd9c684c6d1`.

Final registry SHA-256: `305513c988f3e6ef21943f78f1f4fdf08c9c8caa596b6c02239f5ac8b114edd9`.

Akina immutable archive SHA-256: `77c4c49f70443f873c80d9c72af1a91ca44df4eca89817fd18d6e6d4d27d4b4e`.

Reproduce from the repository, without touching the game/profile:

```powershell
# Use a NEW release directory; existing results are never overwritten.
python tools/p24_build.py build --output build/p24_akina/release04
python tools/p24_build.py verify --output build/p24_akina/release02
python tools/p24_verify.py --output build/p24_akina/release02
python -m unittest discover -s tests -v
python reports/p24_independent_qa/review_build.py build/p24_akina/release02
python tools/p24_ground_models.py
python tools/p24_runtime.py context
# EXPECTED refusal, not a launch:
python tools/p24_runtime.py preflight
```

The retained independent checker is local evidence under ignored reports; product source/tests are under tools/tests. All proprietary source and generated asset payloads remain outside Git. No commit, remote or push was performed during P2.4.

Complete-stage release remains blocked by five unique source contracts (seven records), with optional controller features separately unimplemented. Static preservation, a renderer registration test and a human contact test are different evidence classes. Complete Akina rendering/forest/terrain/contact, full behavior equivalence, load-time/RAM/VRAM/frame-time and future Akagi coexistence remain Unknown.
