# Independent targeted review of P2.5 root integration

2026-11-13. Read-only review of `tools/p25_scene.py`, `tools/p25_build.py` and `tools/p25_controller.py`. No root-owned implementation files were edited by this reviewer. This is a bounded architectural/source check while the full resource cache builds, not full candidate QA or native acceptance.

## Concrete finding and correction

The initial scene compiler excluded Akagi's global sky/time/cloud/weather owners while leaving new generated names in their source-context mappings. Only Forest and LevelInfo pointed to existing owners, so several `world_ownership.generated_owner` fields were None and the read-only world controller would report missing global targets.

Root corrected this through an explicit accepted source-name mapping plus same-class native-owner checks. A read-only compilation against actual 1,401 original Akagi records and the accepted Akina scene/name ledger now produces **12 ownership dispositions with zero missing owners**, 1,389 active Akagi records, and 571 explicitly proposed omitted-position translations. The latter remain an unverified engine-default contract, guarded by the separate native witness before driving acceptance.

## Terrain and forest integration

The valid source Akagi terrain definition matches the observed Akina variant in class, internalName, groundmodelName and persistent identity; its source-level diffuse texture path differs. The actual 516-byte DDS payloads are identical (`e25371ff5c356eba09046e1646e2449c22051c7f4f449db6b4cac4efe4dd795c`). This is evidence for the stated project-owned equivalent policy, not proof of original Akagi's native selection.

The root creates a distinct registered terrain derivative depending on the source binary and typed material, and passes its new path to the bounded terrain compiler. That compiler changes only the length-prefixed terrain material-name identity tail, remaps the metadata, gives the generated TerrainMaterial a unique persistent identity and preserves groundmodelName `ASPHALT`. It returns both source variants as provenance and registers only the explicit equivalent. The original Akina terrain/registry identities are not replaced.

Managed forest data is an allowed shared-file replacement: accepted Akina entries remain field-identical, new Akagi types append, all original partition payloads remain present. The caller emits typed forest definitions and uses the existing single Forest manager. No new competing source CK controller is executed.

## Verification improvement requested

The initial `p25_build.dependency_check` checked mesh/material edges from the asset report, active scene paths, forest shapes and the terrain binary. The asset compiler intentionally delegates TerrainMaterial processing; consequently the new terrain's diffuseMap was not included in that closure check. The actual DDS exists in the generated resources, but this leaf needs an explicit required edge to ensure a future missing payload cannot pass the declared closure gate. Root was asked to add generated TerrainMaterial texture/reference validation and to verify its internalName matches the derivative `.ter` lookup. The final candidate QA must check the implementation/result of that request.

The terrain-policy reason initially expressed the source-equivalence comparison as text. Source/package pins currently constrain the relevant originals, and the independent payload comparison above supports it. A direct equality assertion in the compiler would additionally make that policy decision reproducible instead of relying on its description.

## Explicit limitations

Global environment reuse is an authored technical policy, not preservation of every Akagi environment field. The new ownership report correctly labels source-versus-owner differences and retains original source records. Optional controller wet/weather/time/emission/editor/gameplay behavior remains disabled and unaccepted.

`core/terrain` first-block helper routing remains a known limitation. The new controller contains no such calls. Multi-terrain rendering, material attachment, collision and the 571 omitted-position native defaults require the separately authorized runtime gate. Static presence, the diagnostic logger and an origin witness cannot by themselves prove driving equivalence.
