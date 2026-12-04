# P4.0 verification and reproduction

2026-12-01 — Engineering serialization Passed; landscape/native readiness Blocked.

Actual results are retained on D: in `NotSoJapanToge_Geodata/p40/verification02`:

- `tests.txt`: **35 tests passed**, no skips, after final implementation changes.
- `static.json`: 5,043 actual overlay hash/registry/scene/Forest/dependency assertions passed. All 15 retained original/accepted hash pins match. The two permitted inherited-container extensions are checked against original values/prefix bytes; no other source member may be overridden.
- `overlay_repeat.json`: all **531** files in the new overlay build and repeat are byte-identical. No full canonical library copy is needed.
- `code_hashes.json`: exact tool/test/config versions used for these results.

Independent reviews are separate from the compiler:

- `independent_road_visual_qa01/result.json`: 321 actual resource checks passed.
- `independent_terrain_qa02/result.json`: actual mesh/area/edge/protected-lane checks; source-seam limitations retained. The later exact source-facet report `source_conflicts02/source_boundary_conflicts.json` identifies **21** height conflicts; do not substitute the earlier nearest-segment-only count.
- `independent_overlay_qa01/result.json`: earlier real serialization failures retained, not rewritten as passes.
- `independent_overlay_qa04/final_review.json`: 2,036 bounded structural/resource checks passed, all 75,824 terrain and 60,016 foundation faces occur exactly once, and 5,977 shared same-material vertices have zero UV phase error. Final review SHA-256 `92e6fa9d5968a84cf2d64168d621ca9eb350a18875e1c34c1490ee5d6600906b`. The earlier version03 UV defect remains in its own report. This is bounded serialization acceptance, not full landscape acceptance.
- `terrain_repeat_check02.json`: five actual terrain files byte-identical.
- `environment_repeat_check02.json`: thirteen environment files byte-identical.

The tests prove real behavior: native record-line serialization, parser-located identity edits, default XML namespace and numeric preservation, append-only registry behavior, folded regional mappings, shared edges, actual lane exclusion, serialized sampling, deterministic vegetation/parcel rules and strict failed-readiness handling. They do not prove native visual/contact behavior.

Reproduce the existing engineering build without overwriting it, from native PowerShell or a shell with the same Python environment:

```powershell
Set-Location -LiteralPath 'C:\Users\WypSteur\Desktop\Not so Japan Toge\beamng-japan-codex-starter'
& 'D:\NotSoJapanToge_Tools\p32_geo_env\Scripts\python.exe' -B -m unittest discover -s tests -p 'test_p40_*.py' -v
& 'D:\NotSoJapanToge_Tools\p32_geo_env\Scripts\python.exe' -B tools/p40_build.py --config configs/p40_landscape.json --output 'D:\NotSoJapanToge_Geodata\p40\reproduce_overlay01'
& 'D:\NotSoJapanToge_Tools\p32_geo_env\Scripts\python.exe' -B tools/p40_verify.py --overlay 'D:\NotSoJapanToge_Geodata\p40\reproduce_overlay01' --output 'D:\NotSoJapanToge_Geodata\p40\reproduce_verify01.json'
```

Output paths must be fresh. Verification exit 0 means the engineering audit was produced; its `runtime_readiness` remains Blocked. Add `--require-runtime` to return exit 2 while mandatory landscape gates fail. No CLI above starts or stages BeamNG.

Upstream CLI tools are `p40_context.py`, `p40_audit.py`, `p40_terrain.py --context ... --output ...`, `p40_environment.py catalog <file>` / `build <directory> --context ... --terrain ...`, `p40_road_visual.py build --output ...` and `p40_preview.py`. Exact retained configs and input provenance are stored alongside their actual artifacts. Existing output directories are immutable; generating another version requires a fresh path.

Remaining mandatory blockers are actual source-boundary height conflicts, complete view-derived coverage, full source-scenery/canopy clearance and interpolation-error qualification. New native material/Forest/off-road/query behavior must then receive fresh evidence. Old exact physics-pattern observations apply only to their frozen package. Optional dry-prototype limits include drainage/ditches, sparse infrastructure and coarse triangle-based field appearance.

All game-start authorizations remain consumed. No P4 runtime proposal is issued until its mandatory static conditions are satisfied.
