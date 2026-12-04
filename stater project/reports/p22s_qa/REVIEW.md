# Independent QA — P2.2S / canonical selected roads

2026-11-08, Europe/Paris. Review scope is static source/build/guard evidence. No profile staging, game launch, in-game measurement or installation write was performed by QA.

## Verified by independent checks

- Accepted P2.2R package still matches `8f1a27321d2585d6f9b5fb97cb6b091ba7fea93932d1d7cb2ce3db10a5043aa0`; both accepted derivatives preserve exactly seven authorized source attribute values and every other byte. The unmodified source control remains byte-identical.
- Diagnostic package `37bd17484161fbe9bb2982a57ecd345ab5584ad1123747fdbf6c26334c66f53d` changes only two canonical material definitions (Stage0 baseColorFactor red Akina / blue Akagi), level info and project-authored read-only Lua. Original DAE, DDS, all scene records, source-control material and production registry bytes are unchanged. No instanceColor or skin is authored in scene data; Lua reads those fields, never assigns object coloring. Instrumentation also queries actual registered baseColorFactor.
- Four selected road/marking shapes remain within the existing strict converter dialect; no grammar extension or numeric normalization was necessary. Independent Expat start-tag lexing plus ElementTree comparison proves all 49 authorized value spans and the exact source byte complement (7 Akina road, 14 Akina marking, 21 Akagi road, 7 Akagi marking). IDs are unique and local references resolve.
- Every property in all seven road materials remains equal to its original source definition except authorized canonical name/mapTo and typed texture references. Road ASPHALT_OLD / Akagi CONCRETE values and omitted marking groundType fields remain distinct and unchanged.
- All 37 pair DDS occurrences match actual ZIP payload bytes, producing 30 unique packaged DDS files. Control has 13 occurrences/payloads. Original source ZIPs are not runtime dependencies.
- Generated roads retain exact accepted P2.1 translation, scale1, original rendering flags and collision settings, including Akina marking collision None versus Akagi marking Visible Mesh Final. Each chain contains exactly its road and marking TSStatic; no support floor/TerrainBlock or hidden substitute can supply collision.
- Previous registry source-to-canonical identities/provenance remain intact. Control/pair have the same cumulative registry. All 89 files, including packages/registries/reports/ledgers, are byte-identical between independently generated road release01/release02 builds.
- Road control package: `6e90b4d5e17022ae3f1e68bf792369bccc3de6e426259bd56c7ffcafba2bb980` (25 runtime files, 2 TSStatic, 3 materials, 160 triangles). Pair: `0072f835053fdb9c92b3eeaf57750b140c352ca81c56e6c5f227b72f735ba12a` (48 files, 4 TSStatic, 7 materials, 1659 triangles).

## QA finding and correction

The folder `build/p22s_binding/release01/reference_observed` contained a second tinted diagnostic build, correctly labelled diagnostic by its internal manifest. Its directory label was misleading, so it cannot serve as an observation-only source-equivalent fixture. QA reported this; root confirmed the build command omitted `--variant reference_observed`. This artifact is retained unchanged and rejected for that purpose. The corrected observation-only fixture in `build/p22s_binding/release02/reference_observed` is independently verified: package `f61bcb7c3b9efd79b0fa59d417327e6bad476c10aee2dec8420ffa6798ffbc78`, source-equivalent flag true, only info/Lua differ from accepted P2.2R. Its materials, DAE, DDS and scene bytes remain identical, and a fresh in-memory rebuild reproduces every runtime file/package byte. The diagnostic release01/release02 repeats also have all 24 files identical. No failed runtime or accepted source asset was changed to resolve this preparation mistake.

## Native guard review

Read-only code review confirms only fresh Bootstrap / Binding gates, the proven executable/Bin64/argv pins, empty-mod Bootstrap checks, explicit coordinator isolation review before Binding, exactly one self-contained package, protected/source/history/toolchain fingerprints, one consumed attempt even on staging failure, no automatic transition/retry and no F11/Material Editor path. The native script requires both explicit recorded authorization and -Approved; ValidateOnly returns before profile/session/staging/launch changes. Source-equivalent observation and road packages are not eligible runtime gates in this scope. Final prepared-plan Python preflight and native `-ValidateOnly` both passed; the PowerShell parser reports zero errors. Authorization remains false for Bootstrap and Binding, each budget is one unconsumed attempt, the new profile and both session folders remain absent, and only diagnostic package 37bd1748... is eligible. The plan covers 1758 retained historical files, 104 toolchain/build/config/test records, 21 installed fingerprints, 13 source archives and 35 protected files. This is not a runtime result. Evidence: `native_and_reference_final.json`.

## Review verdict

**Static preparation accepted within scope; no unresolved blocker found in the final reviewed diagnostic, corrected observation-only fixture, road candidates or guarded native scope.** One preparation labelling error was caught, preserved and resolved using a fresh build. All runtime acceptance criteria remain pending renewed authorization and actual engine evidence. No launch or staging has occurred.

## Unknowns and acceptance limits

Effective carG rendering identity, whether baseColorFactor is honored in the actual draw, native telemetry execution and active native detail remain Unknown before a new authorized test. Tinted views cannot establish source-equivalent shading or explain stippling. Native import, actual contact, collision/ground behavior and material-region coverage of the canonical roads are untested. Prior source-road contact and carG native import are historical bounded evidence, not canonical-road acceptance. Private/local rights restrictions remain unchanged.

## Reproducible checks

```powershell
python reports/p22s_qa/verify_candidates.py build/p23_roads/release02
python tools/p23_roads.py verify build/p23_roads/release02
python reports/p22s_qa/verify_diagnostic.py
python -m unittest discover -s tests -p test_p22_dae.py -v
```

The 14 pre-existing converter regression tests independently passed during this review. Root full-suite evidence records 201 tests passed in 94.708s with 0 skips (`reports/p22s_preparation/full_tests.txt`); QA reviewed its actual final summary rather than claiming a second whole-suite run. These commands are static/read-only with respect to sources and runtime profiles; QA commands write only their derived reports under reports/p22s_qa.
