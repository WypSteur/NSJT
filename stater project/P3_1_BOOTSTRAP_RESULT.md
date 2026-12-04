# P3.1 — Bootstrap validé, 19 novembre 2026

**Verified by native evidence / independent QA:** the empty-menu bootstrap exited normally (code 0), build 0.40.5.0.302427, D3D12, effective `C:\Users\WypSteur\BeamNG_P31\connector01\current`. Steam/Cloud were inactive and the command listener disabled. No level loaded. The mods database is empty; no loose level or Lua override is staged.

The coordinator review passes 15 checks and independent QA passes 19 checks. The frozen log SHA-256 is `3af19e87b08ad710cabc8b31255dc5fb26cf5eb4a1eed4c8bab2d9932d09afee`. It contains zero error-severity lines and 15 startup/UI warnings, including one UI-router signature mismatch; no project map was loaded, so these are not attributed to the connector. No D3D12 shutdown warning was observed.

All 13 source archives and 22,550 retained files pass the collection integrity check. All 98 protected files preserve their bytes; only the allowed identical-byte global version-INI timestamp changed. Historical profile drift remains recorded without restoration or attribution.

Evidence: `reports/p31_runtime01/session_bootstrap01/`, `reports/p31_bootstrap_review/coordinator_review.local.json`, and `reports/p31_bootstrap_review/independent_qa.local.json`. The pre-review plan is retained as `reports/p31_runtime01/plan_before_bootstrap_review.local.json`.

The user's existing conditional approval permits one human-operated Crossing after this review. Bootstrap remains consumed and cannot be retried. Registering its review does not stage assets or launch BeamNG. Connector rendering, collision, continuous traversal and shell-exclusion appearance remain **Unknown** until the next session is reviewed.

## Exact start location

In the existing Not so Japan Toge level, select **Shibukawa Municipal Tokutomiroka Memorial Literary Hall Parking Lot**, the Akina Parking spawn `p24_akina_27288423006793eedb93`. The default **Yaseone Pass Bus Stop** is a different spawn. Use the ordinary selector for the stock **Cherrier Ardente S 410Q Frisson (DCT)**.

The approved native command is `tools/p31_native.ps1 -Phase Crossing -Approved`, operated outside Codex in non-elevated PowerShell. After loading, run the GE Lua start command from `P3_1_CONNECTOR_RUNTIME_PROPOSAL.md`, continue only at `P31_START_PASSED`, drive the entire original Akina approach → generated connector → original Akagi without vehicle placement or mission changes, then issue `extensions.nsjtP31Connector.finish()`. Quit normally at **P31_CAPTURE_COMPLETE** and let PowerShell finish collection. On any unexplained failure, stop and preserve evidence; no retry.

**Read-only Crossing preflight: Passed**, authorization true, remaining budget 1, exit 0; no staging or launch. Record: `reports/p31_runtime01/crossing_reviewed_preflight.local.json`. Sources, retained evidence, build/registry/approval pins and the reviewed Bootstrap are revalidated by this command.
