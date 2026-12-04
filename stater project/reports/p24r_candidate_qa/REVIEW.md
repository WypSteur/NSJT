# Complete Akina candidate static QA

2026-11-13. Actual source/candidate comparison: **26/26 applicable independent preservation checks**, plus **32/32 candidate-specific checks**. Native compatibility/contact/performance remain Unknown.

The independent reviewer authored `review_candidate.py`, reusing the unchanged historical `reports/p24_independent_qa/review_build.py` through a read-only directory alias. All744 actual DAE,1,047 actual scene records and44,024 actual forest placements are compared directly against source; materials, collision omissions, spawns, controller ownership and media/terrain preservation are included. The old single assertion that a build must still be an unpackageable blocked engineering tree is explicitly inapplicable to the new evidence-resolved technical candidate, not silently counted as passed. The historical verifier remains unchanged, SHA-256 `5a9d1b5a98ec364608a2b67505acf0758cbc4d2c718cac55b5b703453e51744b`.

Candidate checks cover exact payload delta, complete retained source metadata, selected/inactive original terrain definitions, only approved identity/texture-reference changes, single native TerrainMaterial registration, source-equal DDS/ASPHALT ground association, both registry identities, all1,267 required canonical edges,25 actual installed dependency file/member hashes, installed recursive material-discovery code, one authored level/ZIP closure and complete deterministic repeat (1,162 files each).

The reviewer initially expected the original terrain-material JSON to be newly added to source_metadata. Root source inspection confirmed it was already retained by the blocked P24 build. Root corrected that one QA expectation to require identical metadata sets with this original file present, and reran the independently authored checks. The initial failed assertion/report is retained under `initial_review_history/`; no candidate/production data or preservation verifier was changed to satisfy it. The final extra-check execution/review was completed by root after the independent agent became unavailable; it is not represented as a second independent human/native review.

Reproduce without modifying runtime profiles:

```powershell
python reports/p24r_candidate_qa/review_candidate.py --repeat build/p24r_akina/release02
```

Final machine results: `candidate_result.json` (32/32 plus26/26 applicable deep comparisons). `result.json` preserves the unchanged historical verifier output, including the explicitly inapplicable blocked-build assertion. No source package/profile/installation edits or game launches were performed by this QA.
