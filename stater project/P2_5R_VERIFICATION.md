# P2.5R — static verification and next milestone

2026-11-14. **Static preparation complete; native packaging/visual acceptance pending explicit authorization.** The accepted P2.5 profile, release03, registry and logs are unchanged. This phase creates fresh derivative releases and observation tools, not a new independently playable regional map.

## Executed verification

| Verification | Actual result | Evidence |
|---|---|---|
|All P25R automated tests|23/23Passed,30.216s;7circle,9scene,7runtime tests|`reports/p25r_preparation01/tests_final.txt`|
|Independent original-source versus revised world|59/59Passed|`reports/p25r_independent_qa/results_release01.local.json`|
|Independent accepted/revised payload, folder, registry and actual repeat comparison|23/23Passed|`reports/p25r_independent_qa/combined_review.local.json`|
|Independent new native guard/procedure review|18/18Passed|`reports/p25r_independent_qa/runtime_review.local.json`|
|Independent circle-candidate source provenance|13/13Passed|`reports/p25r_independent_qa/circle_review.local.json`|
|Read-only installed/runtime/protected discovery|0.40.5pinned; no running game;66protected files match reviewed P2.5after-state|`reports/p25r_preparation01/discovery.local.json`, `protected_reference.local.json`|
|Completed P2.5 retention|1,752profile files and42session/plan files independently rehashed with size/timestamp/hash unchanged|`reports/p25r_independent_qa/health_review.local.json`|

The independent59-check harness compares actual original Akagi DAE/scene/forest data and the accepted Akina preservation chain against the revised tree. Existing source-verification rules were not weakened. The23-check revised comparison independently reads decompressed old/new ZIP payloads and complete actual repeat artifacts. The18guard checks exercise real unapproved preflight, wrong-scope approval rejection and native PowerShell refusal before mutation; they do not launch BeamNG.

All2,025accepted runtime payloads and all source metadata/ledgers remain byte-identical. The only new runtime member is the retained cloud group's zero-byte child `items.level.json`, increasing ZIP size382bytes and uncompressed size0bytes. Both fresh engineering releases have2,026members, one world controller, one Forest manager, two TerrainBlocks and the same source dispositions. No geometry/material/forest/terrain/placement fix for circles is applied.

Release01/release02actual package SHA-256: `af2d3ce8992a2ffcb6f0a77af75b6f8c5fb238be5dc310ba27d8106c334e1e9d`,571,784,587bytes. Both actual manifests SHA-256 `3831fbbf156188a2fc7704846dace20130aea43a79d997113532b96e516654d4`. Registry remains `56da9665c522a09bb765d00e2291a016e913a7f85574f7d028acecc1787270f7`. Full scene coverage2448source records/2362TSStatic,1355DAE,69337forest placements/35types;2437active generated records reflect unchanged world-owner substitutions and diagnostic witness.

An earlier scene-only test invocation compared release02while its ZIP was still being written. The mismatch was retained, the test was unchanged, and the completed builds pass. See `reports/p25r_packaging/premature_test_run.local.json`; do not erase or describe it as a native failure.

## Reproducible commands

Run from `C:\Users\WypSteur\Desktop\Not so Japan Toge\beamng-japan-codex-starter`:

```powershell
python -m unittest discover -s tests -p 'test_p25r*.py' -v
python tools/p25r_runtime.py preflight reports/p25r_runtime01/plan.local.json Bootstrap
Get-FileHash -Algorithm SHA256 -LiteralPath @('build/p25r_combined/release01/not_so_japan_toge.zip','build/p25r_combined/release02/not_so_japan_toge.zip')
```

The test command and unapproved preflight were actually executed; no game launch or runtime staging occurred. Tests expecting a fresh prepared profile describe this gate and should not be blindly rerun after it has been consumed. Independent review scripts in `reports/p25r_independent_qa` are archived evidence; copy them and their baseline files into a fresh sibling QA directory before regenerating outputs. Keep existing results/pins unchanged.

For a later fresh reproduction of the bounded package or analytical source preview:

```powershell
python tools/p25r_scene.py --output build/p25r_combined/release03
python tools/p25r_circles.py --output reports/p25r_circles/reproduction01
```

These last two commands are proposed reproduction destinations, not additional executed builds. Each tool rejects an existing output. No original ZIP, source DAE, accepted build or runtime profile is edited. Source-derived files remain private/local under existing unknown rights.

## Visual defects and unresolved observations

| Item | Evidence state | Disposition |
|---|---|---|
|Missing child file for retained cloud SimGroup|Verified actual native P2.5error and exact source/folder cause|One-file static repair verified; native error disappearanceUnknown until revised package runs.|
|Six map-view circles|Human-observed; no screenshot in completed P2.5evidence|Actual resource identity/causeUnknown. Eleven source candidates examined; no speculative correction.|
|Four distant-view shells per region|Verified source geometry/instances with unchanged canonical derivatives|Strong candidate, not identified as the three visible bands.|
|Original source map-specific exported/raster swap|Verified conditional source controller code; disabled in unified controller|Possible map-view behavioral explanation, not proof that the original runtime executed that branch or that re-enabling it is safe.|
|Normal3Dappearance of circles|Not established by human or retained screenshots|Unknown; requires corresponding observations.|
|General basic driving|Accepted prior P2.5humanRAS|Preserved; not expanded into numerical physical equivalence.|
|Forest placement enumeration/draw bindings, barriers/unvisited routes, terrain contact/friction, optional gameplay/weather/audio|Prior explicit limitations|Remain open; not reasons for another general compatibility baseline.|

## Runtime health interpretation

The independent health review retains Akina29.613s versus combined33.419s level-load intervals, sampled working-set maxima3.19/3.85GiB and private-byte maxima5.11/6.07GiB. These are different single sessions, not a benchmark. D3D12MAshutdown records rise51→273; the sum of their logged sizes is614,400→4,857,856bytes. These are diagnostic-record sums, not measured VRAM, progressive growth or proof of a leak. Transient-render warnings10→62 cluster in each session's initial rendering window. Details: `reports/p25r_independent_qa/RUNTIME_HEALTH_REVIEW.md`.

No additional health-only start is warranted by those logs. During the already-needed visual observation, retain the same process sampler/shutdown evidence and optional raw supported metrics without graphics/overlay changes. A matched repeat experiment should be separately proposed only if progressive growth, degradation or repeatable failure supplies a specific question. Frame-time/FPS/adapter-memory snapshots at a console are not sustained performance acceptance.

## Next integration milestone after bounded cleanup

**Proposed P2.6:** append one further complete source stage to this same canonical library and `not_so_japan_toge` scene using the accepted importer and newly mandatory all-SimGroup folder-closure gate. Choose the next technical import from the retained inventories by resource-dialect coverage and dependency risk; no final artistic placement or connector decision is needed for that selection. Do not import all remaining stages simultaneously or create another production mission.

Preserve Akina/Akagi as byte/registry/scene/forest regression references. Use a rigid technical placement at scale1/yaw0 until other transform semantics are verified, account for every required resource/behavior, retain one global Forest/environment/controller strategy and propose a separately reviewed native scope when that candidate is ready. Actual physical connectors and final layout remain future authorized work. This recommendation does not implement or authorize P2.6.

The next immediate gate is the precise map/3D observation and empty-group native check in `P2_5R_RUNTIME_PROPOSAL.md`. Both P25Rflags arefalse/budgets0 and its fresh profile is absent. Stop at this approval boundary. Final architecture remains one self-contained twelve-stage level with future uninterrupted physically connected roads.
