# P2.2S — Verification and next action

2026-11-08. Preparation complete, runtime **not executed**.

| Result | Status / evidence |
|---|---|
| Whole automated suite | **201 tests Passed,0 skipped,94.708s**; `python -m unittest discover -s tests -v`; raw `reports/p22s_preparation/full_tests.txt` |
| Diagnostic delta | Independent static Pass: two color factors +title/logging only; `reports/p22s_qa/diagnostic_verification.json` |
| Diagnostic repeat | All24 build files byte-identical between release01/release02; `binding_determinism.local.json` |
| Four selected road shapes | Independent static Pass:49 exact permitted attribute spans, all other bytes/numeric data intact |
| Road textures/material fields | Independent static Pass:37 DDS uses→30payloads; seven full definitions preserve ground semantics |
| Road repeat | All89 control/pair output files byte-identical across release01/release02; `reports/p22s_qa/roads_determinism.json` |
| Read-only native preparation | Fresh scope/one-start guards prepared; both authorization flags false; no new runtime profile |
| Historical/source/protected integrity | Preparation/preflight checks13 original archive hashes+metadata,1758retained files,21engine fingerprints,35protected files;104current tool/build pins |
| Effective canonical carG draw identity | **Unknown**, awaiting separately authorized diagnostic |
| Canonical road native import/contact/ground | **Unknown**, prepared only |
| Stipple cause / active detail | **Unknown**; source/native evidence narrows investigation without a cause claim |

Full independent review: `reports/p22s_qa/REVIEW.md`. New source/config/tests are modular; no accepted converter or completed generator was edited. Reproduce build verification with `tools/p22s_binding.py verify` and `tools/p23_roads.py verify`; use fresh paths for rebuilding. Reports/builds containing third-party or derived payloads remain ignored/private. Unknown rights remain restrictive; technical canonicalization does not grant redistribution permission.

One preparation error was found and corrected by independent QA: the first observation-reference command omitted its variant flag. Its internally labelled diagnostic output is preserved unchanged in `release01/reference_observed`, rejected as a reference and excluded from all runtime gates. Correct observation-only output is `release02/reference_observed`; accepted source-equivalent P2.2R remains unchanged.

**Earliest useful test:** the two conditional starts in `P2_2S_RUNTIME_PROPOSAL.md`, empty bootstrap then renderer-facing red/blue diagnostic. It reduces the material-isolation risk before complete-stage conversion. It does not invoke the previously crashing Material Editor. If passed, prepare/approve the separate road control and pair physics gates in `P2_3_ROADS_RUNTIME_PROPOSAL.md`. No artistic decision is needed now.

No runtime starts, staging, original archive edits, completed-profile modifications, installation changes, source geometry changes, full-stage conversion, connectors or terrain generation occurred in this preparation. Stop at explicit runtime authorization.
