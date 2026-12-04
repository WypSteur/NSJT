# P2.5 — isolated bootstrap accepted

2026-11-14, Europe/Paris. **Verified native bootstrap only. Combined-stage loading, materials, forest, terrain contact and driving remain Unknown.**

The user operated the approved native PowerShell wrapper and reported the game closed. Session `reports/p25_runtime02/session_bootstrap01` records launch at 11:18:34.6903975Z and normal exit0 at 11:19:50.4177614Z. Wrapper Failure is null; collection errors and test failures are empty. No package was staged and no level loaded. Menu appearance was not independently visually inspected.

Observed executable0.40.5.0/build302427, Bin64 working directory, reviewed suppression arguments, D3D12 initialization, effective `C:\Users\WypSteur\BeamNG_P25\combined01\current`, inactive Steam Cloud and disabled command listener. Mods contain exactly `db.json` with an empty mods table; no original/generated ZIP or loose level/Lua override is present.

The source13, installed29, toolchain28, frozen preparation7 and retained-history13,853 records pass actual hash comparisons. The 66 protected files match preparation→before→after→current within the approved identical-content global INI timestamp exception. No restoration or attribution of historical normal-profile drift was performed.

Independent QA: **29/29 Passed**, `reports/p25_bootstrap_qa/review.local.json`, reproducible `review.py`. Root review: `reports/p25_bootstrap_review/review.local.json`. Preserved/current native log SHA-256: `6e4450a149fc3fe0700814f8ae558c90461deba36768e55b4815ede7ce4bf54d`. It contains zero E-level entries and fourteen timing/swap-extent/UI-router warnings; these are bootstrap diagnostics, not map-specific evidence.

The user approval in `reports/p25_runtime02/approval.local.json` permits one conditional combined session following this review. Bootstrap remains consumed (authorization false, budget0); Candidate is armed once (authorization true, budget1). The consumed-bootstrap plan is retained as `plan.bootstrap_consumed.local.json`. No automatic transition, staging or launch was performed by the coordinator or reviewer. Candidate must be operated by the user in native non-elevated PowerShell outside Codex and must stop on failure without retry.

See `P2_5_RUNTIME_PROPOSAL.md`. The initial combined session should run the diagnostic precheck before human driving acceptance, with exact-zero omitted-position witness, two named native terrain attachments and the other stated resource/owner assertions. A passed bootstrap establishes none of those map behaviors.
