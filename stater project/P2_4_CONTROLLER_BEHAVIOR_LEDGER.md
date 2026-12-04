# P2.4 authored-world controller contract

2026-11-13. One project-owned `mainLevel.lua`; the source CK controller is retained outside runtime discovery and is not executed as another level system.

`manifests/controller.json` contains the complete source contract:25 functions with line ranges, six exported callbacks, nine dry/wet cache records, three emission records, source features and packaged gameplay leads. Every source scene/material name used by the adapter has an explicit generated identity. Missing adapters block compilation acceptance.

| Contract | Generated disposition | Status |
|---|---|---|
|Initial dry materials, ground types and geometry|Source serialized fields/omissions retained; no global material scan or mutation|Verified statically; native behavior Unknown|
|Both spawns, AI nodes/widths, parking positions|Canonical scene/info/sites adapters, identity stage placement|Verified statically; actual native spawn/AI testing pending|
|Sky, time, gravity, fog, sound, wind and source local effects|One source-derived authored-world owner plus preserved local scene records|Fields preserved; native fidelity Unknown|
|Mission lifecycle|Project read-only mission callbacks log explicit object/material lookups|Implemented; not yet run natively|
|Weather, precipitation/audio presets and wet ground changes|Disabled named operations; source values and exact wet cache retained|Not equivalent; needs scoped implementation and native evidence|
|Day/night, emission and delayed startup|Disabled operation; source3 emission records retained including source delay that zeros them after10seconds|Not equivalent; no silent zeroing of material emission|
|Bigmap/exported-group visibility swapping|Source groups/geometry retained at original flags; automatic swapping not executed|Optional source behavior blocked; satellite dependency remains explicit|
|Editor UI, saving, postprocess/editor generators|Original code/data retained as provenance; no source/global file writes|Not implemented in runtime controller|
|Advertised races/checkpoints/traffic|Source claims and all packaged leads retained; no checkpoint API invented|Unknown; absence of packaged checkpoint objects is not proof of absent functionality|
|License-plate/UI/editor ancillary metadata|Exact metadata retained outside runtime activation; available media canonically stored|Optional integration not implemented|

Only installed read-only APIs already used by inspected native Lua are emitted: `scenetree.findObject`, `getClassName`, `getField`, `jsonEncode`, `log` and mission callbacks. Their file/line provenance is in the manifest. Source paths, global scans, unchecked dry/wet mutation, second level controllers and unsupported material-registration APIs are not ported by guesswork.

The scoped context and disabled-operation interface form the reusable world-controller boundary for later Akagi integration. This conservative initial implementation does not claim complete source behavior preservation. Ordinary freeroam geometry preparation can proceed while optional behavior remains explicitly blocked; all required resource blockers still stop complete-stage release.
