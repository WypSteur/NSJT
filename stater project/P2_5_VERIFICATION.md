# P2.5 — reproducible static verification

2026-11-13. This report covers static compilation and launch-procedure preparation only. No combined-stage game session occurred.

## Results

| Check | Actual result | Evidence |
|---|---|---|
| P2.5 automated actual-source/build/runtime-guard suite | **37/37 Passed**, 205.695s | `reports/p25_verification/tests.txt` |
| Independent source-to-final engineering comparison | **59/59 Passed** | `reports/p25_independent_qa/results_release03.local.json` |
| Independent repeat compilation and actual ZIP comparison | **12/12 Passed** | `reports/p25_independent_qa/packaged_repeat_review.local.json` |
| Independent runtime02 guard review | **21/21 Passed** | `reports/p25_independent_qa/runtime_review.local.json` |
| Independent runtime tests | **6/6 Passed**; these overlap the 37-test suite, not six additional tests | `reports/p25_independent_qa/runtime_tests.txt` |
| PowerShell parsing/data-only measurement fixture | Passed; no game start | `reports/p25_independent_qa/runtime_data_only.txt` |

The 59 comparisons cover all 611 final Akagi DAE derivatives against original bytes, all 69,337 source forest instances, complete source object dispositions, protected scene/collision/ground/material fields, all accepted registry rows/aliases, native identity uniqueness, terrain source-equivalent policy and 1,601 declared dependency edges. Independent traversal also checks runtime JSON paths. Verification uses the original archives and final payloads, not only self-reported counts.

Actual repeat verification reruns the complete assembly in memory, checking every runtime payload, all seventeen component reports, all 43 retained source-metadata payloads, registry and manifest. It then checks both actual ZIP files and every decompressed member. This avoids writing an unnecessary second 1.35GB engineering tree. Resource-converter tests separately perform two complete 611-DAE conversions and verify strict numeric-corruption rejection.

## Commands

Run from `C:\Users\WypSteur\Desktop\Not so Japan Toge\beamng-japan-codex-starter`:

```powershell
python -m unittest discover -s tests -p 'test_p25*.py' -v
python tools/p25_build.py verify --output build/p25_combined/release03
python tools/p25_runtime.py preflight reports/p25_runtime02/plan.local.json Bootstrap
Get-FileHash -Algorithm SHA256 -LiteralPath @('build/p25_combined/release03/not_so_japan_toge.zip', 'reports/p25_release/repeat_not_so_japan_toge.zip')
```

To rerun the independent source comparison without overwriting its pinned final result, copy its script and frozen baseline into a fresh sibling report directory (the script's repository-root calculation remains correct):

```powershell
New-Item -ItemType Directory -Path reports/p25_reverification01 -ErrorAction Stop | Out-Null
Copy-Item -LiteralPath reports/p25_independent_qa/review_candidate.py -Destination reports/p25_reverification01/review_candidate.py
Copy-Item -LiteralPath reports/p25_independent_qa/baseline.local.json -Destination reports/p25_reverification01/baseline.local.json
python reports/p25_reverification01/review_candidate.py build/p25_combined/release03
```

This is a safe reproduction recipe; the fresh re-verification directory is not claimed as an executed artifact. The archived `review_packaged_repeat.py` records the independently performed full repeat and member comparison; its outputs must likewise be preserved before a rerun. A read-only preflight is not launch authorization. The native wrapper refuses without explicit recorded approval and a one-start budget.

For a **fresh** deterministic rebuild (preserve existing releases/evidence):

```powershell
python tools/p25_asset_cache.py build --output build/p25_assets/release02
python tools/p25_build.py build --output build/p25_combined/release04 --asset-cache build/p25_assets/release02
```

The above two commands are a reproduction recipe, not a claim that those fresh output directories were produced. The actual verified cache is `build/p25_assets/release01`, assembly is `build/p25_combined/release03`, and actual repeat ZIP is `reports/p25_release/repeat_not_so_japan_toge.zip`. Cache loads validate source/seed/compiler pins and every cached payload; changed compiler inputs require a new cache.

## Frozen outputs and integrity

Canonical package: **571,784,205 bytes**, SHA-256 `60bcd9ecf0e97fb04d30252eb7cdf37f659c3770752b603bd8240f97c492b912`.

Its 2,025 runtime payloads total **1,345,623,743 bytes**. All are beneath `levels/not_so_japan_toge/`. Runtime helpers are separate test tools, not packaged production transitions. The only extra scene witness has collision None and rendering disabled. There is no support GroundPlane, artificial floor, original ZIP dependency or diagnostic material discriminator.

`reports/p25_preparation02/` is the newly reviewed protected reference: 66 protected files, thirteen original source archives, 29 installed code/member pins and 13,853 retained history/completed-profile files. The runtime plan also pins its own selected toolchain, exact manifest/registry/package, independent QA and repeat evidence. Removing an integrity list or frozen preparation record fails validation. The proposed profile remains absent, with approvals false and budgets zero.

Historical November9/November13 normal-profile drift remains retained without restoration or attribution. Future comparisons use this newly read-only-observed reference and each reviewed session's protected-after evidence. The only proposed exception is an identical-content global version-INI timestamp rewrite; content/configuration changes stop the gate. These checks are a defined file/registry scope, not a claim of OS-wide write isolation.

Early P2.5 engineering releases01/02 and unapproved runtime01 preparation remain retained. Pre-approval revision02 tightens the omitted-position witness from general 2mm comparison to **exact zero**, retaining 2mm only for translated float coordinates. Prior helper/runtime sources are saved under `reports/p25_preapproval_revision01/`. No native authorization was consumed or failed game start hidden by this revision.

## Remaining acceptance boundaries

No mandatory static dependency blocker remains identified. Native resource loading, effective rendering on every material consumer type, native forest placement coverage, two-terrain rendering/contact, basic driving in the combined world and performance are **Unknown** until the separately authorized test. Exact friction/force equivalence and full original CK/gameplay/environment behavior are not established by either static preservation or a short contact test. Source-native carG stippling remains a separate prior visual-quality issue; no source shader/LOD/opacity workaround was introduced.
