# P2.5R independent runtime-health review

2026-11-14. Observed from retained logs; no engine launch or setting change.

| Retained session | Complete Akina | Complete Akina + Akagi |
|---|---:|---:|
| Native level-loading interval | 29.613 s | 33.419 s |
| Process samples | 641 | 496 |
| Maximum sampled working set | 3,429,126,144 B | 4,128,931,840 B |
| Maximum sampled private bytes | 5,486,833,664 B | 6,514,380,800 B |
| D3D12MA shutdown records | 51 | 273 |
| Sum of sizes in those records | 614,400 B | 4,857,856 B |
| Transient-pool warnings | 10 | 62 |
| Transient-warning times since startup | 84.939–86.442 s | 83.559–89.714 s |
| Exit code | 0 | 0 |

The allocation records occur after the native shutdown marker in both logs. Akina has 42 records of 4,096 B and 9 of 49,152 B; combined has 190 and 83 respectively. These sums describe reported allocation records only. They are not measurements of GPU VRAM use, progressive memory growth or a leak. Their changed frequency remains an observed health signature. Two different single sessions, different exploration and duration, and whole-process sampling do not establish a controlled performance comparison.

The combined transient warnings cluster during initial rendering, not throughout the whole recorded session. This timing does not identify their cause or establish harmlessness. The accepted scene-loader error remains a separate, earlier packaging defect.

Recommendation: retain the same collection during the already-needed circle observation. Extra starts solely to count shutdown allocations are not justified by these two logs. If actual frame degradation, progressive residency growth or repeatable failure appears, separately propose matched pinned-package repeats with fixed graphics, stock vehicle, empty traffic, camera sequence and dwell. Label cold/warm cache state and compare steady-state memory at matched boundaries. Do not silently incorporate that experiment into this visual gate.

## Installed read-only inspection mechanisms

Verified from installed Lua files, not executed in this investigation:

- `core/camera.lua` exports `core_camera.getPosition()`, `getQuat()`, `getFovDeg()`, `getActiveCamName()` and `getActiveGlobalCameraName()`. The first three read final camera data. Global camera name may be nil in ordinary vehicle view; preserve nil/unavailable rather than inventing a mode.
- `core/metrics.lua` reads `VariableRegistry.get("$fps::instantaneous", -1)`, `$fps::avg`, `$fps::cpuTime`, `$fps::gpuTime`, and related fields. Raw guarded readings can accompany a camera capture. Negative/unavailable GPU time means unknown. A few readings are not an FPS benchmark or percentile measurement.
- `core/metrics.lua` calls `Engine.Render.getMemoryInfo()` and checks its `valid` field before displaying `availableBytes`. `editor/mainMenu.lua` chooses a total using `isDedicatedMemory`/`dedicatedBytes`, otherwise `sharedBytes`, otherwise `dedicatedBytes`, finally `budgetBytes`, then computes availability-derived use. Preserve the raw returned table and do not reinterpret it as project-only VRAM or subtract arbitrary fields. Runtime availability remains to be observed.
- `settings/inputmaps/keyboard.json` maps `ctrl p` to `doScreenShot`. Ordinary screenshot collection needs no editor.
- `core/metrics.toggle()` enables a GPU timing overlay. That is a mutation; a read-only logger should use the getters directly without loading/toggling that overlay. No F11 or Material Editor is required.

If useful, `mcp/tools/perf.lua` guards `Engine.Debug.getLastPerformanceMetrics` and `Engine.Render.getVRAMUsage`. Those optional APIs are not necessary for this gate; installed call sites do not prove live backend availability or establish units/schema. No profiler, telemetry submission, network listener or MCP service should be enabled for this experiment.

Camera/readings should be logged with human labels and screenshots while in the actual map view and corresponding 3D view. Console entry can alter focus and frame timing; those snapshots support provenance, not representative frame-time measurements. Preserve graphics settings and current focus mode in interpretation.

## Reproducibility and frozen evidence

`python reports/p25r_independent_qa/health_review.py` independently parses logs and memory samples and writes only in this QA directory. Its JSON contains exact allocation records, line numbers, warning signatures, installed-source hashes and limits.

Actual initial verification rehashed all 1,752 files in the completed P2.5 profile and all 42 runtime/session files against their accepted size, nanosecond timestamp and SHA-256 records: no mismatch. The original retention manifests and logs were not edited. Future QA outputs in this directory should use distinct names if retaining a run's outputs is required.
