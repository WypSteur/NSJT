# P2.3 — Native canonical roads acceptance

2026-11-08. **Passed within bounded import/rendering/material-resolution/declared-collision and human basic-contact scope, BeamNG.drive0.40.5 / D3D12.** Bootstrap, canonical Akina Control and canonical Akina+Akagi Pair each exited0. Pair loaded both chains in one mission using only the self-contained generated ZIP. The user confirms stationary support, gentle rolling, steering and braking on both patches with the recorded stock Ardente S410Q Frisson(DCT).

| Gate | Runtime evidence / verdict |
|---|---|
|Bootstrap|Correct roads01/current, D3D12, empty mods, no level, exit0;21coordinator checks and independent QA Passed|
|Akina Control|2canonical shapes,3actual definitions,13resolved texture uses, original collision fields, stock PC,5captures;32checks and independent QA Passed; four human contact checks positive|
|Akina+Akagi Pair|4canonical shapes,7actual definitions,37resolved texture uses/30DDS, one mission, stock PC,7new captures;39checks and independent QA Passed; eight human contact checks positive|

Source archives, protected contents/registry, retained previous profiles/evidence and existing packages pass integrity. Control ZIP/log/screenshots were preserved before Pair; only Pair is active. No original stage ZIP, terrain, GroundPlane, substitute support floor or diagnostic material tint is present. Akina marking collision remains None; Akagi marking collision remains Visible Mesh Final. ASPHALT_OLD/CONCRETE declarations and decorative omissions are retained.

**Limits:** exact named tire-ground selection, friction/forces/numerical original-equivalence, all surface regions, full stages and continuous connector driving remain Unknown/untested. The human attributes later vehicle deformation to an expected F7 drop from excessive placement height. It is recorded as test-placement damage rather than a reported unexpected road-contact defect; the later vehicle still cannot establish clean undamaged numerical equivalence. Cached mod-database size remains Control-sized despite the verified actual Pair bytes and native four-consumer/seven-definition load; no database repair was performed. These caveats and all UI warnings/errors are retained in the detailed result.

Detailed evidence: `P2_3_BOOTSTRAP_RESULT.md`, `P2_3_CONTROL_RESULT.md`, **`P2_3_PAIR_RESULT.md`**; immutable logs/captures under `reports/p23_runtime01`, per-session mechanical/independent reviews under `reports/p23_*_review`.

```powershell
python reports/p23_pair_review/verify_session.py
```

The static preparation suite previously passed212tests. Actual runtime review has its own evidence checks above; no in-game behavior is inferred from unit tests. No production source code/config/test changed during closure review and no unnecessary suite repetition is claimed.

**Next:** complete Akina canonical importer/control preparation, using existing1,047scene records,44,024forest placements, terrain/environment/controller and dependency manifests; typed unsupported features remain blockers, never silently omitted. See `P2_3_NEXT_AKINA_RECOMMENDATION.md`. This recommendation implements no full-stage converter and authorizes no native full-stage start.

**Stopped:** all three budgets0, all authorizations false. Preserve the completed roads01 profile and all packages/evidence. No further run, connector, landscape generation or artistic placement is authorized. The final target remains one self-contained level with all twelve stages and physically connected roads, without regional loading/map transitions.
