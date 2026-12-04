# Independent P2.4R static QA

2026-11-13. Independent review of the newly prepared original-Akina reference scope. No game launch, asset staging, completed-profile change, canonical asset rebuild or source mutation was performed by this reviewer.

## Results

- **30/30 independent checks passed**, reproducible with `python reports/p24r_independent_qa/review.py`; detailed results are in `static_review.json`.
- **11/11 P2.4R automated tests passed** with `python -m unittest discover -s tests -p test_p24r*.py -v` (final reviewed run 0.185 seconds).
- The PowerShell parser accepted `tools/p24r_native_reference.ps1` without syntax errors.
- Invoking `tools/p24r_native_reference.ps1 -Phase Reference` without either switch was independently checked: it rejected immediately with `Renewed explicit approval and -Approved required; no action performed.` Profile existence stayed unchanged. No approved wrapper path was invoked.
- Final frozen-plan validation passed with `tools/p24r_native_reference.ps1 -Phase Bootstrap -ValidateOnly`; `validate_only.txt` preserves the output. Authorization is false, both start budgets are zero, and the fresh profile remains absent. The frozen logger SHA-256 is `dc3b55e424d9abb01b4428e93469a7f3e3e75c29ab0e862c9efbcc38b8391192`.
- Native Lua parsing/execution and effective terrain selection remain **Unknown**. No native Lua compiler result is claimed.

## Reviewed safety and evidence

The logger queries the object returned directly by `TerrainBlock:getMaterial(i)` and captures its texture and ground fields. The global TerrainMaterial inventory is supporting evidence only. Mission, original terrain resource, terrain count and one-shot guards prevent use as an unrelated general inspector. Getter/track/reflection failures remain Unknown. No material creation, field mutation, editor initialization or scene-save API is called.

Terrain and environment API-evidence files were independently compared with their current installed SHA-256 hashes. The original terrain payload and duplicate material dictionary match their source ZIP. The retained 0.40.4 source log really records a native ASPHALT collision, but does not establish the selected object or 0.40.5 behavior. Choosing the available texture as the winner is not justified by static evidence.

The native wrapper exits from `-ValidateOnly` before any profile/session creation. An authorized attempt consumes its budget before staging or starting. Reference preflight requires actual reviewed Bootstrap isolation/version/D3D12/exit/suppression evidence and empty mods. It snapshots protected state before staging and preserves per-attempt evidence; failure does not authorize another attempt. The profile and source/executable/logger paths are pinned. The reviewed new protected-state baseline and global version-INI exception now have explicit path checks; this hardening was suggested during independent review and covered by refusal tests.

Final additions were separately reviewed: the source SFXEmitter track fields are read through generic installed-supported `getField` calls without changing playback or registration. Evidence collection copies the isolated mod database and hash-named screenshots into the session evidence directory, verifies copy hashes, and does not alter the images or original content.

All 48 accepted P2.3 resource identities and 52 accepted source-to-canonical identity mappings remain preserved in the accepted P2.4 registry. Three resources have additional source aliases and one source has expanded decision metadata; neither changes canonical identity. No P2.4R registry migration was necessary or performed. The full-stage output remains explicitly blocked with no runtime ZIP released.

## Limits and next gate

No critical safety or interpretation issue remains in the reviewed static scope. A successful source-reference observation would establish direct native fields only; it would not by itself establish terrain contact, all source behavior, or a canonical full-stage pass. The complete Akina candidate stays blocked pending effective source terrain selection and a supported source-equivalent disposition. The wrapper's final evidence and raw logger output require coordinator review; the presence of log lines alone cannot pass the terrain result.

A concrete renewed approval is still required before either fresh-profile bootstrap or conditional original-map reference staging/start. This review does not grant that authorization.
