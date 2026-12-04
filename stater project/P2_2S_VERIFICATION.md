# P2.2S — Verification and next action

2026-11-08. Preparation and the authorized bootstrap/Binding sessions complete. **Renderer-facing carG diagnostic binding Passed within scope**; source-equivalent visual acceptance and canonical-road physics remain Unknown. Full runtime result: `P2_2S_BINDING_RESULT.md`.

| Result | Status / evidence |
|---|---|
| Whole automated suite | **201 tests Passed,0 skipped,94.708s**; `python -m unittest discover -s tests -v`; raw `reports/p22s_preparation/full_tests.txt` |
| Diagnostic delta | Independent static Pass: two color factors +title/logging only; `reports/p22s_qa/diagnostic_verification.json` |
| Diagnostic repeat | All24 build files byte-identical between release01/release02; `binding_determinism.local.json` |
| Four selected road shapes | Independent static Pass:49 exact permitted attribute spans, all other bytes/numeric data intact |
| Road textures/material fields | Independent static Pass:37 DDS uses→30payloads; seven full definitions preserve ground semantics |
| Road repeat | All89 control/pair output files byte-identical across release01/release02; `reports/p22s_qa/roads_determinism.json` |
| Native sessions | Human-operated empty bootstrap and Binding exit0; both authorization flags false and budgets0; no further start |
| Historical/source/protected integrity | Preparation/preflight checks13 original archive hashes+metadata,1758retained files,21engine fingerprints,35protected files;104current tool/build pins |
| Effective canonical carG draw identity | **Passed**, diagnostic red/blue rendering plus exact provenance/consumer evidence; independent QA agrees |
| Canonical road native import/contact/ground | **Unknown**, prepared only |
| Stipple cause / active detail | **Unknown**; source/native evidence narrows investigation without a cause claim |

Full independent review: `reports/p22s_qa/REVIEW.md`. New source/config/tests are modular; no accepted converter or completed generator was edited. Reproduce build verification with `tools/p22s_binding.py verify` and `tools/p23_roads.py verify`; use fresh paths for rebuilding. Reports/builds containing third-party or derived payloads remain ignored/private. Unknown rights remain restrictive; technical canonicalization does not grant redistribution permission.

One preparation error was found and corrected by independent QA: the first observation-reference command omitted its variant flag. Its internally labelled diagnostic output is preserved unchanged in `release01/reference_observed`, rejected as a reference and excluded from all runtime gates. Correct observation-only output is `release02/reference_observed`; accepted source-equivalent P2.2R remains unchanged.

**Next useful test:** prepare the separate native guards and request renewed approval for self-contained road control, then pair physics gates in `P2_3_ROADS_RUNTIME_PROPOSAL.md`. The completed red/blue discriminator passed and must not be repeated. No artistic decision is needed now.

Preparation itself performed no runtime starts/staging. The subsequent two user-authorized native sessions affected only the new P22S profile, local evidence and permitted identical-byte version bookkeeping. Source archives, prior completed profiles and installation contents remain intact. No source geometry change, full-stage conversion, connectors or terrain generation occurred. Stop at the next explicit runtime authorization boundary.

Runtime reproducible verification: `python reports/p22s_binding_review/verify_session.py` passes39checks over actual session closure, package/source/history/protected fingerprints, six consumers, three definitions,68camera samples and five captures. Independent report: `reports/p22s_binding_review/independent_qa.md`. The 201-test static result is retained; production source/config/tests did not change during runtime review. The CRLF correction affected only a newly authored evidence parser, never original/build/runtime files.
