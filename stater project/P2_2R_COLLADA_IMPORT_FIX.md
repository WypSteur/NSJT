# P2.2R — Source-preserving COLLADA correction, prepared for native testing

2026-11-08, Europe/Paris. **Verified by static tests; native import Unknown.** The canonical registry, independent material variants, DDS sharing and single self-contained world architecture remain unchanged. This phase corrects the converter's XML editing strategy and prepares one bounded comparison fixture. No game start, runtime staging, source archive edit, completed-profile change, connector or full-stage conversion occurred.

**Subsequent approved native result:** source-control and corrected derivative COLLADA import **Passed** on0.40.5/D3D12; material registration **Passed**; exact effective material isolation remains **Unknown**. Intermediate-view stippling is retained as an unresolved visual observation. See `P2_2R_RUNTIME_RESULT.md`. Both starts are consumed; no further staging/launch is authorized. The initial preparation facts below are retained history, not a current statement that no test occurred.

## Observed failure and diagnosis

The frozen P2.2 session exited0, but both generated DAE shapes failed native XML loading and four NoMesh consumers replaced the intended props. Two canonical material definitions registered with their expected fields and seven available DDS references. See `P2_2_CARG_RUNTIME_RESULT.md`; raw log SHA-256 `97389a77e6f31ee7d0095ab76721b569ba81f3ea68adc28c606759f9d415a050` remains unchanged.

Both source and failed files are well-formed UTF-8 XML. Independent full-tree comparison proves exactly seven intended attribute-value changes in their expanded XML representation. The failed serializer additionally changed the declaration, default namespace to ns0-prefixed tags, unused xsi declaration and empty-element spelling. There were154 prefixed tag occurrences per failed file. Consequently the old structural guarantee was insufficient for native serialization compatibility.

| Question | Evidence/status |
|---|---|
| Namespace convention | Source uses unprefixed COLLADA elements/default namespace; failed output uses ns0 prefixes. **Leading native-compatibility hypothesis, not confirmed cause.** |
| Declaration/encoding/BOM | Source double-quoted declaration versus failed single-quoted declaration; UTF-8/no BOM in both. Installed spawn_arrow source also uses single quotes/no xsi, so those are weaker leads, not guarantees. |
| Attribute values/local references | Seven intended identity deltas; references resolve and IDs are unique under independent XML checks. Native handling of the longer identities remains unproven. |
| Geometry/UV/colors/normals/transforms/LOD | No unauthorized structural/numerical change found. Full protected values and now their serialized bytes are retained. |
| Relocation/package/cache context | Staged bytes matched the failed build. Fresh relocated unmodified source was not previously tested; the new source control addresses that gap. No cache deletion or original-ZIP dependency is introduced. |
| Exact native parser cause | **Unknown.** No inspected native implementation or detailed diagnostic distinguishes the namespace hypothesis conclusively. A successful new test would validate this source-preserving strategy, not isolate namespace prefixes from every other reverted lexical normalization. |

Namespace URI/local-name equivalence follows the [W3C Namespaces specification](https://www.w3.org/TR/xml-names/#scoping), but does not establish that BeamNG's importer accepts every equivalent serialization. Official BeamNG [file-format guidance](https://docs.beamng.com/modding/file_formats/) identifies COLLADA without promising this native parser's namespace-prefix behavior.

### Schema validity is a separate finding

Independent Windows/.NET validation against the unmodified official [Khronos COLLADA1.4.1 XSD](https://www.khronos.org/files/collada_schema_1_4_1.xsd) finds the **same one error in all six documents**: original, failed and corrected Akina/Akagi have an empty `library_images`, while the schema expects child content. All six are well-formed XML; none is strictly valid against that XSD. This pre-existing deviation does not distinguish the runtime failure, and is deliberately preserved. Do not silently remove/populate it to claim a schema pass. Official schema bytes, hashes, validation results and local reproducer are in `reports/p22r_qa/`; no new tooling was installed.

## Implemented correction

`tools/p22_dae.py`, version **p22-dae-identity-2-source-spans**, no longer serializes an ElementTree. The existing parser grammar, numeric/index/reference checks and complete paired-tree verifier remain intact. A separate Expat parser supplies exact start-tag byte offsets; a strict attribute-aware lexer identifies quoted value boundaries and cross-checks them against both XML parser views. Only exact, uniquely identified material-identity values may be replaced. Encoded/normalized edited identities, overlapping/ambiguous targets, duplicate IDs/attrs, unsupported namespaces/features, DTD/comments/CDATA/processing instructions and unfamiliar references are rejected.

The seven approved edits are material name/id, effect id, instance_effect URL, primitive material symbol and instance_material symbol/target. No whitespace, quotes, element names/order, declarations, namespaces, unrelated attributes/references, arrays, indices, UV0/UV1, normals, colors, matrices or LOD relationships may change. The verifier independently applies the allowed span transitions to the source bytes and requires complete output-byte equality, in addition to all prior semantic/numerical checks. Even namespace-equivalent reserialization is rejected. Proper XML parsing remains mandatory; there is no unrestricted regex/global replacement or Blender export.

The previous implementation is retained byte-identically in `tools/p22_dae_v1.py` and `reports/p22r_preparation/tools_before/p22_dae.py`. The historical `p22_import.py` explicitly selects that frozen v1 implementation, preserving old package reproduction. New `tools/p22r_import.py` uses the revised converter and exact persisted prior registry. Updating the historical dispatch is an intentional project-code change; consumed runtime plans/toolchain records are retained as history, never silently repinned or reused.

## Exact actual-source comparison

| Pilot | Original bytes | Failed v1 bytes | Corrected v2 bytes | Approved value spans |
|---|---:|---:|---:|---:|
| Akina |124354|125380|124788|7|
| Akagi |124354|125380|124788|7|

The corrected434-byte increase is exactly the total length increase of the seven renamed values. Every source byte outside those values is identical. Each remains90elements/135LF line breaks, with its original default namespace, xsi declaration, quoting and authored timestamps. Source and generated SHA-256:

| Pilot | Original SHA-256 | Corrected SHA-256 |
|---|---|---|
| Akina |fdad7aa0945b1f4d1faa442a1b185baa03dbb66178746b565dcff1b2c07216cc|935c86c805d8a80346949dee245ae060779e4400a86956c5a4dd628b94939230|
| Akagi |9f18fd23e13dcff00258ad47c60bf81192802b554c68d78b4d1c2dc494037ce9|c2b95f311ba2e7ac170ad2d9f138935019ebe63197e787ccf76f04f42554ed42|

`build/p22r/release01/mesh_verification.json` records all14 source/generated value offsets, quote styles, expected values, tree changes and protected numeric hashes. Independent QA recomputes its own spans without importing generator/converter code. The failed v1 ZIP, its DAE members, registry records, logs and completed profile retain their prior bytes.

## Comparison fixture and unchanged architecture

New package: `build/p22r/release01/japan_p22_canonical.zip`, **2,923,039bytes**, SHA-256 **`8f1a27321d2585d6f9b5fb97cb6b091ba7fea93932d1d7cb2ce3db10a5043aa0`**. Independent repeat `release02` has the same package bytes. The internal level name intentionally remains `japan_p22_canonical` so canonical material/texture paths and runtime identities remain exact, while the new package pin and fresh profile distinguish this experiment from the consumed failed candidate. Level title: **NSJT P2.2R COLLADA comparison**.

The package has18files, three DAE payloads, six TSStatics, four Material definitions and four DDS payloads:

- The original four Akina/Akagi instances retain their exact prior placement, rotations, flags and shape paths. Only their two DAE payloads receive the source-preserving serialization correction.
- One **byte-identical unmodified Akina source DAE** is packaged under `art/diagnostic_source_control/akina_UNMODIFIED_SOURCE.dae`, with an original-flags instance at[-12,0,2] and a labelled visibility instance at[-12,8,2]. These are two instances of one source-copy control, not two source mesh variants. No original ZIP is mounted.
- The source control keeps original slot `MI_Comn_car_A_00`. Its added test-only definition uses the Akina source-equivalent properties and the same canonical texture paths. Only one original-slot source control is included, avoiding contamination between competing original definitions. It is an explicitly documented diagnostic alias, not a new production naming policy or a merged canonical resource.
- Both canonical derivative material JSON files, all four DDS payloads and the persisted canonical registry are **byte-identical** to the failed prototype. Registry SHA-256 remains `9fb802cfc543e3c39a540de9a7fad25ceb5d8d030c2cb4966d99d002faf2cb9d`. The existing material/mesh/texture source mappings are not migrated or reassigned. Controls, like the existing support floor, are test-only artifacts explicitly outside reusable canonical resource registration.
- Project-authored title/description/read-only log labels and source-control records identify the new test. There is no tint, additional altered mesh, skin remapping, source controller, geometry/LOD optimization or physical-material change. Original carG collision/decal settings remain None; the support floor proves no source-road contact.

The optional `_preview.png` omission is intentionally retained and documented as an unrelated selector UI issue; no thumbnail fix is mixed into the native XML experiment. Required typed asset references resolve, while that automatic UI request may still log a known404. No original-stage VFS dependency is required. Base-game template/sky/spawn/floor dependencies retain inspected provenance.

## Verification and limits

Tests cover both actual source members, all prior protected geometry semantics, exact span complements, namespace/declaration preservation, UTF-8 multibyte byte offsets, BOM/CRLF/single-quote preservation, unsupported/ambiguous input rejection, material/DDS identity, source-control relationships, source-to-generated closure, deterministic rebuilding and rejection of resealed unauthorized edits. **174 tests passed, zero skipped,74.643s**; this includes14 converter tests and8 comparison-importer tests. Independent checker and six deliberate negative controls passed; see `reports/p22r_qa/QA.md`, `candidate_verification.local.json` and `checker_negative_controls.local.json`.

Final **19 checks pass** in `reports/p22r_preparation/verification.local.json`: all13 source hashes/sizes/mtimes,1375 retained history/profile/build fingerprints,21 installed fingerprints and90 current tool/test/config/build pins match. All35 protected-file snapshots and registry observation are exactly unchanged during this preparation. Canonical registry and failed package remain byte-identical; revised repeat packages match. No game process, fresh runtime root, session directory or staging exists; both authorization fields are false and one-start budgets remain unspent. Native PowerShell parse and read-only ValidateOnly passed; generated payloads/reports are Git-ignored. Independent prepared-gate review agrees. These checks are static/preparation facts, not native loading or binding acceptance.

```powershell
python -m unittest discover -s tests -v
python tools/p22r_import.py verify build/p22r/release01
python reports/p22r_qa/verify_candidate.py build/p22r/release01 --repeat build/p22r/release02
& .\reports\p22r_qa\validate_schema.ps1
```

The schema command intentionally reproduces the documented source deviation; it is not a strict-XSD-pass gate. To rebuild, use a new output below `build/p22r`:

```powershell
python tools/p22r_import.py build --sources '..\Initial D The Arcade Map Ports' --template 'D:\SteamLibrary\steamapps\common\BeamNG.drive\content\levels\template.zip' --base-game reports/p22_canonical_preparation/base_game.local.json --output build/p22r/reproduction01
```

**Next gate:** the fresh native source-control/derivative comparison in `P2_2R_RUNTIME_PROPOSAL.md`. Even if all meshes load, report COLLADA import, material registration and effective material isolation separately. The all-white Akina opacity still prevents natural appearance alone from proving exact independent draw bindings. No full-stage conversion follows without bounded converter/native acceptance. Then resume material-binding validation, canonical road/marking import, native collision/ground validation, complete Akina, complete Akagi coexistence and eventual all-12 continuous-world work. No connectors or geographic generation now.
