# P2.5R independent review

2026-11-14. No blocking finding in the bounded static package or unapproved runtime preparation. No game start, runtime staging, source edit or completed-profile change was performed.

| Actual review | Result | Evidence |
|---|---:|---|
| Exact accepted-to-revised payloads, actual ZIP content, scene-folder closure and actual repeat | 23/23 | `combined_review.local.json` |
| Direct original-source scene, DAE, forest, material and dependency comparison | 59/59 | `results_release01.local.json` |
| Runtime isolation, approval, one-start, human wrapper and read-only diagnostic guards | 18/18 | `runtime_review.local.json` |
| Direct original source circle-candidate geometry and scene/controller provenance | 13/13 | `circle_review.local.json` |
| Completed P2.5 profile and runtime/session retention | 1,752 + 42 exact fingerprints | `health_review.local.json` |

These are bounded assertions/comparisons, not counts of human driving tests or visual acceptance. The 59-source-check harness was copied into this review directory from the accepted independent P2.5 reviewer and executed against P2.5R. Its old pre-runtime limitations are historical verifier text: accepted P2.5 terrain attachment and omitted-position evidence remain accepted, and this static rerun neither repeats nor revokes that native evidence.

The revised ZIP is SHA-256 `af2d3ce8992a2ffcb6f0a77af75b6f8c5fb238be5dc310ba27d8106c334e1e9d`. All 2,025 accepted runtime payloads remain byte-identical, and the only added member is the zero-byte `items.level.json` for the retained empty cloud group. All 2,437 active scene records remain identical, every one of 20 SimGroups has its required child file, and parent names match physical scene folders. No source records or global ownership decisions changed. Actual release01/release02 complete artifact sets and bytes match, including compressed ZIPs.

All 69,337 forest placements retain their accepted payloads and source comparisons, along with terrain/material identities, collision settings and geometry. The accepted canonical registry and complete source metadata are unchanged. Native absence of the cloud-group error remains **Unknown until the newly scoped engine session is authorized and reviewed**.

Direct source XML confirms cylindrical distant-view candidates and four original instances per stage. It does not establish the identity of the human's three reported bands per stage. Source map-view controller swapping exists behind conditions; original native execution of that branch is unverified. No source mesh, material, shader, placement or visibility property was changed to suppress the circles. `circle_review.local.json` preserves independent raw accessor measurements and that limitation.

The runtime plan is unapproved with both budgets zero. The independent actual Bootstrap preflight was read-only; Observation rejected the unreviewed Bootstrap gate; the native PowerShell wrapper without `-Approved` rejected before any profile/session/plan mutation. Six wrong-scope approvals were rejected in pure-validator tests. Diagnostic calls contain no object, camera, material, renderer or vehicle setter. Optional metric availability and missing image/view evidence remain explicitly Unknown. Existing source and accepted game-state evidence is frozen.

Runtime-health analysis is in `RUNTIME_HEALTH_REVIEW.md`. The changed shutdown allocation signature is real but does not establish a leak. Retain observation in the already-needed visual session, without adding dedicated performance starts or changing graphics settings.

Actual commands executed:

```powershell
python reports/p25r_independent_qa/health_review.py
python reports/p25r_independent_qa/source_review.py build/p25r_combined/release01
python reports/p25r_independent_qa/revised_review.py build/p25r_combined/release01 --repeat build/p25r_combined/release02
python reports/p25r_independent_qa/runtime_review.py
python reports/p25r_independent_qa/circle_review.py
```

The generated QA outputs are retained. Scripts that reject existing output should be copied to a fresh sibling `reports` directory with their baseline file before rerunning; do not overwrite frozen review records. A later runtime-phase result must separately review actual screenshots, view labels, log errors, exit/integrity and human observations before accepting the cloud correction or identifying the circles.
