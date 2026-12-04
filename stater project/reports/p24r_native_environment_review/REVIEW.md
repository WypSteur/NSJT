# Independent P2.4R native environment interpretation

2026-11-13. This review reads the frozen original-Akina reference observation and prior source/installed-code evidence. It does not launch the game, change profiles, change the compiler, or alter original archives.

## What the native observation establishes

All three original CloudLayer objects were found. Their static and editor field metadata contain neither `cubemap0` nor `cloneOrigin`. Their dynamic-name inventories contain `clouds1.cloneOrigin`, `testclouds1.cloneOrigin`, and `testclouds1.cubemap0`. This is direct evidence of dynamic storage classification on these specific native objects. The logger's `getField(field, 0)` returns empty strings for those fields. That indexed getter result does **not** establish that dynamic values were erased, that a non-indexed/different getter would return empty, or that no native/foreign consumer ever consults them.

The source records and their exact literal values remain available. The bounded installed-Lua search found no consumers of the identifiers; the project-owned controller has no cloud-material mutation and does not execute the original controller. Native C++ consumer semantics and actual cloud visual equivalence remain Unknown. The original reference session loaded all three clouds with these source declarations; this does not prove cloud appearance.

The native track-set enumeration returned 3,307 entries and zero exact `event:>Ambient>3D Shared>Airplanes` matches. `SFXEmitter_1` exists, but its indexed `track` read is blank and `useTrackDescriptionOnly` reads `0`, unlike the source serialized `true`. These observations do not prove the event is missing from all native systems, audible playback, effective emitter binding, or faithful preservation of this optional ambience in the original reference itself. Do not repair or substitute the event to conceal this discrepancy.

## Supported dry-freeroam policy

| Contract | Scoped disposition | Limits / failure trigger |
|---|---|---|
|`testclouds1.cubemap0`|Retain exact source literal `cubemap_ckmorning` as source-scoped CloudLayer dynamic metadata. Do not fabricate a Cubemap and do not treat the string alone as a proven typed native asset reference.|Native effect and visual equivalence Unknown. First full-stage test must inspect clouds and log diagnostics. A relevant native dependency/render failure reopens the gate.|
|CloudLayer `cloneOrigin`|Retain source-scoped dynamic provenance and its exact original literals; do not invent `clouds`, delete the field, or assert inheritance. Literal retention is the least invasive preservation policy. Existing scene-object provenance remapping must be explicitly distinguished if retained instead.|Dynamic storage does not prove universal inertness. Do not apply this classification globally to unrelated classes/fields or reinterpret `__parent` the same way.|
|Airplanes emitter|Keep the original emitter record and exact event declaration. Record optional local ambience/binding/playback Unknown. No replacement event, registration, or playback API is needed for this gate.|Not a demonstrated mandatory geometry, collision, forest, or terrain dependency. Audio and complete source-behavior acceptance remain incomplete. Stop on actual blocking runtime errors.|
|Satellite authoring URI|Keep source satellite geometry, disabled flags (`hidden=true`, `isRenderEnabled=false`, `collisionType=None`), source URI provenance, valid cooked textures, and material definitions. The project controller disables source bigmap mutation.|Unavailable authoring raster and full bigmap behavior remain explicit limitations. Never invent the image. Reopen if the first canonical full-stage native import fails or unexpectedly activates this consumer.|

These are retained-source policies, not substitutions or evidence that every source subsystem works. They allow the distinct **dry-freeroam technical candidate** category once mandatory terrain and geometry dependency closure are otherwise established. They do not support **full source-behavior acceptance**.

## Implementation review constraints

Any compiler policy should match exact source archive/member/line/name/class/field/value plus pinned native observation provenance. It should retain the field and ledger its classification; a blanket ignored-reference list would weaken verification. Negative cases should reject wrong class, wrong value, unobserved source record, or new mandatory dependency. Source objects, scenery, forest and terrain must remain present.

`python reports/p24r_native_environment_review/review.py` records independent checks and evidence hashes in `checks.json`. This verifies interpretation constraints against frozen evidence, not rendering or physical behavior.
